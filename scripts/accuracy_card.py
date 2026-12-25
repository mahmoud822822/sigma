import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(".")
DATA = ROOT / "data"

DEFAULT_MARKETS = [
    ("winner", "الفائز"),
    ("goals_combined", "أكثر/أقل أهداف"),
    ("over_1_5", "فوق 1.5"),
    ("over_2_5", "فوق 2.5"),
    ("under_2_5", "تحت 2.5"),
    ("under_3_5", "تحت 3.5"),
    ("btts_yes", "كلا الفريقين يسجلا (BTTS)"),
    ("btts_no", "BTTS لا"),
    ("double_chance", "فرصة مزدوجة"),
    ("corners", "ركنيات"),
    ("cards", "كروت"),
    ("handicap", "هانديكاب"),
    ("team_goals", "أهداف فريق"),
    ("odd_even", "فردي / زوجي"),
]

ALIASES = {
    "winner": ["winner", "1x2", "match winner", "الفائز"],
    "goals_combined": ["goals_combined", "goals", "أكثر/أقل أهداف"],
    "over_1_5": ["over_1_5", "over 1.5", "فوق 1.5"],
    "over_2_5": ["over_2_5", "over 2.5", "فوق 2.5"],
    "under_2_5": ["under_2_5", "under 2.5", "تحت 2.5"],
    "under_3_5": ["under_3_5", "under 3.5", "تحت 3.5"],
    "btts_yes": ["btts_yes", "btts yes", "both teams to score yes", "كلا الفريقين يسجل نعم"],
    "btts_no": ["btts_no", "btts no", "both teams to score no", "كلا الفريقين يسجل لا"],
    "double_chance": ["double_chance", "double chance", "فرصة مزدوجة"],
    "corners": ["corners", "corner", "ركنيات"],
    "cards": ["cards", "card", "كروت"],
    "handicap": ["handicap", "هانديكاب"],
    "team_goals": ["team_goals", "team goals", "أهداف فريق"],
    "odd_even": ["odd_even", "odd/even", "odd even", "فردي", "زوجي"],
}

def normalize_market(value):
    text = str(value or "").strip().lower()
    if text in ALIASES:
        return text
    for key, words in ALIASES.items():
        if any(word.lower() in text for word in words):
            return key
    if "btts" in text:
        return "btts_yes"
    return None

def number(value):
    try:
        return float(str(value).replace("%", "").strip())
    except Exception:
        return None

found = {}

def add_market(market, correct, total, accuracy, source):
    key = normalize_market(market)
    if not key:
        return
    correct_n = number(correct)
    total_n = number(total)
    acc_n = number(accuracy)
    if acc_n is not None and acc_n <= 1:
        acc_n *= 100
    if total_n and correct_n is not None:
        acc_n = correct_n * 100 / total_n
    if acc_n is None and not total_n:
        return
    item = {
        "market": key,
        "label": dict(DEFAULT_MARKETS)[key],
        "correct": int(correct_n) if correct_n is not None else None,
        "total": int(total_n) if total_n else 0,
        "accuracy": round(acc_n, 1) if acc_n is not None else None,
        "source": source,
        "sample_status": "no_sample" if not total_n else ("small_sample" if total_n < 30 else "old_archive_overlapping"),
    }
    old = found.get(key)
    if not old or item["total"] > old["total"]:
        found[key] = item

def walk(obj, source, parent_key=""):
    if isinstance(obj, dict):
        keys = {str(k).lower(): k for k in obj.keys()}
        market = None
        for name in ["market", "type", "name", "label", "family", "key"]:
            if name in keys:
                market = obj[keys[name]]
                break
        if market is None:
            market = parent_key
        correct = next((obj[keys[k]] for k in ["correct", "won", "wins", "hit", "hits"] if k in keys), None)
        total = next((obj[keys[k]] for k in ["total", "sample", "count", "settled", "n"] if k in keys), None)
        accuracy = next((obj[keys[k]] for k in ["accuracy", "acc", "pct", "percent", "rate"] if k in keys), None)
        if market and (accuracy is not None or total is not None):
            add_market(market, correct, total, accuracy, source)
        for k, v in obj.items():
            walk(v, source, str(k))
    elif isinstance(obj, list):
        for item in obj:
            walk(item, source, parent_key)

skip = {"ai_context.json", "health.json", "sigma_agents.json", "model_lab.json", "value.json", "accuracy_card.json"}
for path in DATA.glob("*.json"):
    if path.name in skip or "prediction" in path.name:
        continue
    try:
        walk(json.loads(path.read_text(errors="ignore")), path.name)
    except Exception:
        pass

for path in DATA.glob("*.csv"):
    try:
        rows = list(csv.DictReader(path.open(errors="ignore")))
    except Exception:
        continue
    if not rows:
        continue
    cols = {str(c).lower(): c for c in rows[0].keys()}
    market_col = next((cols[k] for k in ["market", "type", "family", "prediction_type"] if k in cols), None)
    correct_col = next((cols[k] for k in ["correct", "is_correct", "hit", "won", "result_correct"] if k in cols), None)
    if not market_col or not correct_col:
        continue
    grouped = {}
    for row in rows:
        key = normalize_market(row.get(market_col))
        if not key:
            continue
        value = str(row.get(correct_col) or "").strip().lower()
        if value in {"1", "true", "yes", "correct", "win", "won", "hit"}:
            grouped.setdefault(key, [0, 0])
            grouped[key][0] += 1
            grouped[key][1] += 1
        elif value in {"0", "false", "no", "wrong", "loss", "lost", "miss"}:
            grouped.setdefault(key, [0, 0])
            grouped[key][1] += 1
    for key, (correct, total) in grouped.items():
        add_market(key, correct, total, None, path.name)

# BUILD262_SIGMA_ACCURACY_SOURCE
archive_main = {}
legacy_winner = {}
sigma_accuracy_path = DATA / "sigma_accuracy.json"
if sigma_accuracy_path.exists():
    try:
        sigma_accuracy = json.loads(sigma_accuracy_path.read_text(errors="ignore"))
        archive = sigma_accuracy.get("archive") or {}
        archive_main = archive.get("main") or {}
        legacy_winner = sigma_accuracy.get("legacy_prediction_log") or {}
        kind_map = {
            "goals": "goals_combined",
            "btts": "btts_yes",
            "win": "winner",
            "dc": "double_chance",
            "corners": "corners",
            "cards": "cards",
            "handicap": "handicap",
            "team_goals": "team_goals",
            "parity": "odd_even",
        }
        for kind, key in kind_map.items():
            item = (archive.get("by_kind") or {}).get(kind) or {}
            hits = number(item.get("hits", item.get("correct")))
            total = number(item.get("n", item.get("total")))
            accuracy = number(item.get("accuracy"))
            if total:
                if hits is not None:
                    accuracy = hits * 100 / total
                found[key] = {
                    "market": key,
                    "label": dict(DEFAULT_MARKETS)[key],
                    "correct": int(hits) if hits is not None else None,
                    "total": int(total),
                    "accuracy": round(accuracy, 1) if accuracy is not None else None,
                    "source": "أرشيف قديم (9 ماتشات — عينة متراكبة)",
                    "sample_status": "small_sample" if total < 30 else "overlapping_old_archive",
                }
        print("SIGMA_ACCURACY_SOURCE_OK", {"main": archive_main, "legacy_winner": legacy_winner})
    except Exception as e:
        print("SIGMA_ACCURACY_SOURCE_FAIL", repr(e))


health = {}
try:
    health = json.loads((DATA / "health.json").read_text(errors="ignore"))
except Exception:
    pass

markets = []
for key, label in DEFAULT_MARKETS:
    markets.append(found.get(key, {
        "market": key,
        "label": label,
        "correct": None,
        "total": 0,
        "accuracy": None,
        "source": None,
        "sample_status": "no_sample",
    }))

legacy_correct = sum(m["correct"] or 0 for m in markets)
legacy_total = sum(m["total"] or 0 for m in markets)
output = {
    "build": "BUILD262",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "owner": "🧠 Mahmoud Emad",
    "archive_main": archive_main,
    "legacy_winner": legacy_winner,
    "locked_settled": health.get("locked_settled", 0),
    "value_status": health.get("value_status", "no_odds"),
    "legacy_market_correct": legacy_correct,
    "legacy_market_sample": legacy_total,
    "legacy_market_accuracy": round(legacy_correct * 100 / legacy_total, 1) if legacy_total else None,
    "markets": markets,
    "truth": "Legacy market accuracy is separate from locked ledger settlement. Markets without samples have no accuracy.",
}
(DATA / "accuracy_card.json").write_text(json.dumps(output, ensure_ascii=False, indent=2))
print("ACCURACY_CARD_OK", {
    "locked_settled": output["locked_settled"],
    "legacy_correct": legacy_correct,
    "legacy_sample": legacy_total,
    "markets_with_sample": sum(1 for m in markets if m["total"]),
    "markets": [(m["market"], m["correct"], m["total"], m["accuracy"]) for m in markets],
})
