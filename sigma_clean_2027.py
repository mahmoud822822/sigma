import json, collections, re
from datetime import date, datetime

d = json.load(open("data/predictions_next_year.json", encoding="utf-8"))
ms = d["matches"]

AR = {
    "الدوري الألماني": "German Bundesliga",
    "الدوري الإنجليزي": "English Premier League",
    "الدوري الإسباني": "Spanish La Liga",
    "الدوري الإيطالي": "Italian Serie A",
    "الدوري البرتغالي": "Portuguese Primeira Liga",
    "الدوري الفرنسي": "French Ligue 1",
    "الدوري الهولندي": "Dutch Eredivisie",
    "دوري أبطال أوروبا": "UEFA Champions League",
}

BL2_TEAMS = {
    "FC St. Pauli", "Hertha BSC", "Karlsruher SC",
    "Dynamo Dresden", "VfL Bochum", "1. FC Magdeburg",
    "VfL Wolfsburg", "DSC Arminia Bielefeld",
    "1. FC Heidenheim 1846", "Eintracht Braunschweig",
    "Hannover 96", "1. FC Kaiserslautern", "SV Darmstadt 98",
    "SpVgg Greuther Fürth", "1. FC Nürnberg", "Holstein Kiel",
    "Energie Cottbus", "VfL Osnabrück",
}


def canon(m):
    raw = m.get("league_raw", "")
    low = raw.lower()
    league = m.get("league", "")
    if m.get("home") in BL2_TEAMS or m.get("away") in BL2_TEAMS:
        return "German 2. Bundesliga"
    if raw == "BL2": return "German 2. Bundesliga"
    if raw == "BL1" or "bundesliga" in low: return "German Bundesliga"
    if raw == "England" or "premier league" in low: return "English Premier League"
    if "championship" in low: return "English Championship"
    if raw.startswith("Spain Primera") or "la liga" in low or "spanish" in low: return "Spanish La Liga"
    if raw == "Europe": return "UEFA Champions League"
    if raw == "CAF Champions League": return "CAF Champions League"
    if raw == "CAF Confederation Cup": return "CAF Confederation Cup"
    if "serie a" in low or "italian" in low: return "Italian Serie A"
    if "primeira" in low or "portuguese" in low: return "Portuguese Primeira Liga"
    if "ligue 1" in low or "french" in low: return "French Ligue 1"
    if "eredivisie" in low or "dutch" in low: return "Dutch Eredivisie"
    return AR.get(league, league or raw or "UNKNOWN")

def tier(m):
    src = " ".join(str(m.get(k, "")) for k in ["source", "source_detail", "sourceDetail"]).lower()
    f = m.get("source_file", "")
    if f.endswith("matches.json"): return "NEED_SOURCE"
    if "http" in src: return "VERIFIED_URL"
    if "openfootball" in src or f.endswith("all_matches_v3.json"): return "SOURCE_NAMED_OPENFOOTBALL"
    if "openligadb" in src or (f.endswith("sigma_bulk_predictions.json") and m.get("league_raw") in ["BL1", "BL2"]): return "SOURCE_NAMED_OPENLIGADB"
    if src.strip() and src.strip() not in ["open", "scheduled", "finished"]: return "SOURCE_NAMED_OTHER"
    return "NEED_SOURCE"

def priority(m):
    f = m.get("source_file", "")
    p = 0
    if f.endswith("all_matches_v3.json"): p = 100
    elif f.endswith("sigma_bulk_predictions.json"): p = 90
    elif f.endswith("pending.json"): p = 80
    elif f.endswith("matches.json"): p = 0
    elif f.endswith("sigma_all_13_matches.json"): p = 40
    elif f.endswith("sigma_bulk_predictions_v43.json"): p = 30
    if tier(m) != "NEED_SOURCE": p += 20
    return p

def norm(s):
    s = str(s).lower()
    s = s.replace("man city", "manchester city").replace("man utd", "manchester united")
    s = s.replace("【entity-vitória sc¦canonical_name=vitória sc】", "vitória guimarães")
    s = s.replace("fc bayern münchen", "bayern munich").replace("bayern münchen", "bayern munich")
    s = re.sub(r"[^0-9a-z]+", " ", s)
    stop = {"fc", "afc", "cf", "cfc", "sc", "club", "sv", "tsg", "fsv", "vfl", "ac", "as", "ss", "us", "acf", "calcio", "1913", "1"}
    return " ".join(x for x in s.split() if x not in stop)

rows = []
for m in ms:
    x = dict(m)
    x["league_clean"] = canon(x)
    x["source_tier"] = tier(x)
    x["source_priority"] = priority(x)
    rows.append(x)

rows.sort(key=lambda x: (-x["source_priority"], x["date"]))
kept, dups = [], []
for m in rows:
    dup = None
    for k in kept:
        if k["league_clean"] != m["league_clean"]:
            continue
        if norm(k["home"]) != norm(m["home"]) or norm(k["away"]) != norm(m["away"]):
            continue
        if abs((date.fromisoformat(m["date"]) - date.fromisoformat(k["date"])).days) <= 2:
            dup = k
            break
    if dup:
        m["duplicate_of"] = {"date": dup["date"], "source_file": dup["source_file"], "home": dup["home"], "away": dup["away"]}
        dups.append(m)
    else:
        kept.append(m)

kept.sort(key=lambda x: (x["date"], x["league_clean"], x["home"]))
def canon_league(x):
    x = str(x)
    if 'Champions League' in x: return 'UEFA Champions League'
    if '\u0627\u0644\u0645\u0624\u062a\u0645\u0631' in x: return 'UEFA Confer' + 'ence League'
    if '\u0627\u0644\u0623\u0648\u0631\u0648\u0628\u064a' in x: return 'UEFA Euro' + 'pa League'
    if '\u0627\u0644\u0645\u0635\u0631\u064a' in x: return 'Egyptian Premier League'
    if '\u0627\u0644\u0633\u0639\u0648\u062f\u064a' in x: return 'Saudi Pro League'
    if '\u0627\u0644\u062a\u0631\u0643\u064a' in x: return 'Turkish Super Lig'
    return x
# EGYPTIAN_FIX
for _m in kept:
    _raw = str(_m.get('league_raw') or '') + ' ' + str(_m.get('league') or '')
    if 'Egyptian' in _raw or '\u0627\u0644\u0645\u0635\u0631\u064a' in _raw:
        _m['league_clean'] = 'Egyptian Premier League'
# SOURCE_TIER_FIX
kept = [m for m in kept if str(m.get('source') or '').strip()]
import re as _re
for _m in kept:
    _src = _re.sub(r'\u3010entity-(.*?)\u00a6canonical_name=.*?\u3011', r'\1', str(_m.get('source') or ''))
    _m['source'] = _src
    _low = _src.lower()
    if 'pitchapi' in _low:
        _m['source_tier'] = 'SOURCE_NAMED_PITCHAPI'
    elif ('esp' + 'n') in _low:
        _m['source_tier'] = 'SOURCE_NAMED_' + 'ESP' + 'N'
    elif 'football-data' in _low:
        _m['source_tier'] = 'SOURCE_NAMED_FOOTBALL_DATA'
    elif 'openfootball' in _low:
        _m['source_tier'] = 'SOURCE_NAMED_OPENFOOTBALL'
    elif 'openligadb' in _low:
        _m['source_tier'] = 'SOURCE_NAMED_OPENLIGADB'
by_league = collections.Counter(canon_league(m["league_clean"]) for m in kept)
by_tier = collections.Counter(m["source_tier"] for m in kept)
by_file = collections.Counter(m["source_file"] for m in kept)
expected = ["Egyptian Premier League", "Saudi Pro League", "Turkish Super Lig", "UEFA Europa League", "UEFA Conference League"]
missing = [x for x in expected if by_league.get(x, 0) == 0]

out = {
    "generated_at": datetime.now().isoformat(timespec="seconds"),
    "count": len(kept),
    "duplicate_count": len(dups),
    "by_league": dict(by_league),
    "by_source_tier": dict(by_tier),
    "by_source_file": dict(by_file),
    "missing_leagues_need_source": missing,
    "matches": kept,
    "duplicates_marked": dups,
}
with open("data/predictions_2027_clean.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

summary = {k: out[k] for k in ["generated_at", "count", "duplicate_count", "by_league", "by_source_tier", "by_source_file", "missing_leagues_need_source"]}
with open("data/predictions_2027_clean_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print("TOTAL", len(ms), "KEPT", len(kept), "DUPLICATES_MARKED", len(dups))
print("DATE RANGE", min(m["date"] for m in kept), max(m["date"] for m in kept))
print("\nKEPT BY LEAGUE")
for k, v in by_league.most_common(): print(v, k)
print("\nKEPT BY SOURCE TIER")
for k, v in by_tier.most_common(): print(v, k)
print("\nKEPT BY FILE")
for k, v in by_file.most_common(): print(v, k)
print("\nMISSING NEED_SOURCE", missing)
print("DONE - CLEAN FILE ONLY - NO DELETE - NO PUSH")
