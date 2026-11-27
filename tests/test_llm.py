"""LLM 클라이언트: 모델 자동 대체(404), 재시도(429), 쿼터 예산, JSON 추출."""
import json

import pytest

from agent import llm as L


class Resp:
    def __init__(self, status, data=None):
        self.status_code, self._data, self.text = status, data or {}, json.dumps(data or {})

    def json(self):
        return self._data


def ok(text):
    return Resp(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


class FakeHTTP:
    def __init__(self, models, script):
        self.models, self.script, self.posts = models, list(script), []

    def get(self, url, **kw):
        return Resp(200, {"models": [{"name": f"models/{m}", "supportedGenerationMethods": ["generateContent"]} for m in self.models]})

    def post(self, url, **kw):
        self.posts.append(url.split("/models/")[1].split(":")[0])
        return self.script.pop(0)


@pytest.fixture(autouse=True)
def fast(monkeypatch, tmp_path):
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    monkeypatch.setattr(L, "QUOTA_FILE", tmp_path / "quota.json")


def test_falls_back_when_model_removed():
    # 목록에는 있지만 호출하면 404인 모델(단종 직후)을 건너뛰고 다음 모델로 간다
    http = FakeHTTP(["gemini-3.8-flash", "gemini-3.6-flash"], [Resp(404), ok('{"a":1}')])
    g = L.Gemini(api_key="x", session=http)
    assert g.generate("strong", "s", "u") == {"a": 1}
    assert http.posts == ["gemini-3.8-flash", "gemini-3.6-flash"]


def test_skips_unlisted_model():
    http = FakeHTTP(["gemini-3.6-flash"], [ok('{"a":1}')])
    g = L.Gemini(api_key="x", session=http)
    g.generate("strong", "s", "u")
    assert http.posts == ["gemini-3.6-flash"]


def test_pattern_fallback_when_all_names_gone():
    http = FakeHTTP(["gemini-9-flash-lite", "gemma-9-it"], [ok("```json\n{\"b\":2}\n```")])
    g = L.Gemini(api_key="x", session=http)
    assert g.model_for("light") == "gemini-9-flash-lite"
    assert g.model_for("judge") == "gemma-9-it"
    assert g.generate("light", "s", "u") == {"b": 2}


def test_retries_on_429_then_succeeds():
    http = FakeHTTP(["gemini-3.5-flash-lite"], [Resp(429), Resp(503), ok('{"c":3}')])
    g = L.Gemini(api_key="x", session=http)
    assert g.generate("light", "s", "u") == {"c": 3}


def test_daily_budget_stops_calls():
    http = FakeHTTP(["gemini-3.5-flash-lite"], [ok("{}")] * 200)
    g = L.Gemini(api_key="x", session=http)
    g.cfg = {**g.cfg, "daily_limit": {**g.cfg["daily_limit"], "light": 2}}
    g.generate("light", "s", "u")
    g.generate("light", "s", "u")
    with pytest.raises(L.QuotaExhausted):
        g.generate("light", "s", "u")


def test_extract_json_with_chatter():
    assert L.extract_json('결과입니다: {"x": [1,2]} 끝') == {"x": [1, 2]}
