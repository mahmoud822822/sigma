import json, pathlib
mp = pathlib.Path("data/matches.json")
hp = pathlib.Path("data/history.json")
raw = json.loads(mp.read_text(encoding="utf-8"))
# unwrap dict -> list
if isinstance(raw, dict):
    matches = raw.get("matches") or raw.get("data") or raw.get("fixtures") or []
    # if dict is {id: match}
    if not matches and raw:
        matches = list(raw.values())
else:
    matches = raw
print(f"LOADED type={type(raw).__name__} count={len(matches)} first_type={type(matches[0]).__name__ if matches else 'empty'}")
results = {
    ("Chelsea", "Liverpool"): (3,0),
    ("Aston Villa", "Crystal Palace"): (3,3),
    ("Bournemouth", "Hull City"): (0,2),
    ("Leeds United", "Ipswich Town"): (2,1),
    ("Manchester United", "Coventry City"): (3,1),
    ("Brentford", "Manchester City"): (1,1),
    ("Nottingham Forest", "Brighton"): (0,0),
    ("Monza", "Como"): (2,0),
    ("Frosinone", "Inter"): (4,4),
    ("Napoli", "Lecce"): (0,1),
}
history = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else []
if isinstance(history, dict):
    history = history.get("matches") or history.get("data") or list(history.values())
kept = []
moved = 0
for item in matches:
    m = item
    # if item is string JSON, parse it
    if isinstance(m, str):
        try:
            m = json.loads(m)
        except:
            kept.append(item)
            continue
    if not isinstance(m, dict):
        kept.append(item)
        continue
    date = str(m.get("date") or m.get("datetime") or m.get("day") or "")[:10]
    home = str(m.get("home") or m.get("home_team") or m.get("homeTeam") or "")
    away = str(m.get("away") or m.get("away_team") or m.get("awayTeam") or "")
    if "【entity-Tottenham¦canonical_name=Tottenham Hotspur】" in home and "【entity-Arsenal¦canonical_name=Arsenal】" in away:
        m["date"] = "2026-12-06"
        kept.append(m)
        continue
    if date == "2026-12-05":
        found = None
        for (h,a),(hs,aws) in results.items():
            if h.lower() in home.lower() and a.lower() in away.lower():
                found = (hs,aws); break
        if found:
            m["home_score"] = found[0]
            m["away_score"] = found[1]
            m["status"] = "FINISHED"
            m["corners"] = "NEED_SOURCE"
        else:
            m["status"] = "FINISHED NEED_SOURCE"
        history.append(m)
        moved += 1
    else:
        kept.append(m)
# save in same shape as input: if input was dict with matches key, keep that shape
if isinstance(raw, dict) and "matches" in raw:
    raw["matches"] = kept
    mp.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
else:
    mp.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
hp.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"MOVED {moved} KEEP {len(kept)} HIST {len(history)}")
