"""Gemini API 클라이언트: 무료 한도 방어(쿼터 예산, 호출 간격, 지수 백오프, 모델 자동 대체)."""
from __future__ import annotations

import json
import os
import random
import re
import time
from datetime import datetime, timedelta, timezone

import requests

from . import config

API = "https://generativelanguage.googleapis.com/v1beta"
QUOTA_FILE = config.STATE / "quota.json"
PACIFIC = timezone(timedelta(hours=-8))  # Gemini 일일 한도는 태평양 시간 자정 기준(서머타임 오차 1시간 허용)


class QuotaExhausted(Exception):
    """오늘 이 등급의 예산을 다 썼다. 사이클을 건너뛰라는 신호."""


class LLMError(Exception):
    pass


def _today() -> str:
    return datetime.now(PACIFIC).strftime("%Y-%m-%d")


def _load_quota() -> dict:
    if QUOTA_FILE.exists():
        q = json.loads(QUOTA_FILE.read_text(encoding="utf-8"))
        if q.get("date") == _today():
            return q
    return {"date": _today(), "used": {}}


def _save_quota(q: dict) -> None:
    QUOTA_FILE.write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def extract_json(text: str):
    """모델 응답에서 JSON을 꺼낸다. 코드펜스나 앞뒤 설명이 붙어도 처리."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start, end = text.find(open_c), text.rfind(close_c)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise LLMError("JSON 파싱 실패")


class Gemini:
    def __init__(self, api_key: str | None = None, session: requests.Session | None = None):
        self.key = api_key or os.environ.get("GEMINI_API_KEY", "")
        if not self.key:
            raise LLMError("GEMINI_API_KEY 환경변수가 없습니다")
        self.cfg = config.load()["quota"]
        self.models_cfg = config.load()["models"]
        self.http = session or requests.Session()
        self._last_call = 0.0
        self._available: list[str] | None = None
        self._resolved: dict[str, str] = {}

    # ---- 모델 선택 -------------------------------------------------------
    def _list_models(self) -> list[str]:
        if self._available is None:
            names: list[str] = []
            url, token = f"{API}/models", None
            for _ in range(10):
                params = {"pageSize": 200}
                if token:
                    params["pageToken"] = token
                r = self.http.get(url, params=params, headers={"x-goog-api-key": self.key}, timeout=30)
                if r.status_code != 200:
                    break
                data = r.json()
                for m in data.get("models", []):
                    if "generateContent" in m.get("supportedGenerationMethods", []):
                        names.append(m["name"].removeprefix("models/"))
                token = data.get("nextPageToken")
                if not token:
                    break
            self._available = names
        return self._available

    def model_for(self, tier: str) -> str:
        if tier in self._resolved:
            return self._resolved[tier]
        avail = self._list_models()
        prefs = self.models_cfg[tier]
        choice = next((p for p in prefs if not avail or p in avail), None)
        if choice is None:
            # 설정된 이름이 모두 사라졌으면 같은 계열 중 최신으로 대체
            patterns = {
                "light": lambda n: "flash-lite" in n,
                "strong": lambda n: "flash" in n and "lite" not in n and "image" not in n and "tts" not in n,
                "judge": lambda n: n.startswith("gemma"),
            }
            cands = sorted((n for n in avail if patterns[tier](n)), reverse=True)
            if not cands:
                raise LLMError(f"{tier} 등급에 쓸 모델이 없습니다")
            choice = cands[0]
        self._resolved[tier] = choice
        return choice

    def _drop_model(self, tier: str, model: str) -> None:
        self.models_cfg = {**self.models_cfg, tier: [m for m in self.models_cfg[tier] if m != model]}
        if self._available and model in self._available:
            self._available.remove(model)
        self._resolved.pop(tier, None)

    # ---- 호출 ------------------------------------------------------------
    def _budget(self, tier: str) -> None:
        q = _load_quota()
        limit = self.cfg["daily_limit"][tier]
        if q["used"].get(tier, 0) >= limit:
            raise QuotaExhausted(f"{tier} 오늘 예산 {limit}회 소진")
        q["used"][tier] = q["used"].get(tier, 0) + 1
        _save_quota(q)

    def _pace(self) -> None:
        wait = self.cfg["min_interval_seconds"] - (time.time() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.time()

    def generate(self, tier: str, system: str, user: str, want_json: bool = True, temperature: float = 0.7):
        attempts = 0
        while True:
            model = self.model_for(tier)
            self._budget(tier)
            self._pace()
            is_gemma = model.startswith("gemma")
            body: dict = {
                "contents": [{"role": "user", "parts": [{"text": (system + "\n\n" + user) if is_gemma else user}]}],
                "generationConfig": {"temperature": temperature, "maxOutputTokens": 16384},
            }
            if not is_gemma:
                body["systemInstruction"] = {"parts": [{"text": system}]}
                if want_json:
                    body["generationConfig"]["responseMimeType"] = "application/json"
            try:
                r = self.http.post(
                    f"{API}/models/{model}:generateContent",
                    headers={"x-goog-api-key": self.key, "Content-Type": "application/json"},
                    json=body,
                    timeout=180,
                )
            except requests.RequestException as e:
                r = None
                err = str(e)
            if r is not None and r.status_code == 200:
                text = _text_of(r.json())
                if not text:
                    raise LLMError("빈 응답(안전 필터 또는 토큰 초과)")
                return extract_json(text) if want_json else text
            status = r.status_code if r is not None else 0
            if status == 404:
                self._drop_model(tier, model)
                continue
            if status in (0, 429, 500, 502, 503, 504) and attempts < self.cfg["max_retries"]:
                attempts += 1
                time.sleep(min(300, (2**attempts) * 10 + random.uniform(0, 5)))
                continue
            detail = r.text[:300] if r is not None else err
            raise LLMError(f"{model} 호출 실패 {status}: {detail}")


def _text_of(resp: dict) -> str:
    try:
        parts = resp["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))
    except (KeyError, IndexError):
        return ""
