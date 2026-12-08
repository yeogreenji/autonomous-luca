"""data/latest.json → site/index.html (데이터를 페이지 안에 넣어 어디서나 열리게 한다)."""
import json
from pathlib import Path

ROOT = Path(__file__).parent
data = json.loads((ROOT / "data" / "latest.json").read_text())
hist = [json.loads(l) for l in (ROOT / "data" / "history.jsonl").read_text().splitlines() if l.strip()]
keep = ("id", "title", "organ", "url", "homepage", "dday", "period", "source", "cat", "field", "target", "flags", "reasons",
        "ai_welcome", "n_prizes", "est_entries", "chance", "score", "first_prize", "total_prize", "prize_usd", "registrations", "views")
items = [{k: x.get(k) for k in keep if x.get(k) not in (None, "", [])} for x in data["items"]]
payload = json.dumps({"updated": data["updated"], "stats": data["stats"], "items": items, "history": hist[-30:]}, ensure_ascii=False)
tpl = (ROOT / "template.html").read_text()
import os
out = Path(os.environ.get("RADAR_OUT", ROOT / "site"))
out.mkdir(parents=True, exist_ok=True)
(out / "index.html").write_text(tpl.replace("/*__DATA__*/null", payload.replace("</", "<\\/")))
print("site/index.html", len(items))
