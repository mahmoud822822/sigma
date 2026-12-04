import json, pathlib
src = pathlib.Path("data/matches.json")
d = json.loads(src.read_text(encoding="utf-8"))
out = []
for m in d.get("matches", []):
    t1 = m.get("team1") or m.get("home") or m.get("home_team") or ""
    t2 = m.get("team2") or m.get("away") or m.get("away_team") or ""
    out.append({
        "date": m.get("date"), "time": m.get("time"),
        "team1": t1, "team2": t2,
        "home": t1, "away": t2,
        "home_team": t1, "away_team": t2,
        "league": m.get("league",""), "competition": m.get("league",""),
        "source": "OpenFootball",
        "status": "upcoming"
    })
# اكتب بنفس الداتا بـ 4 أسماء عشان أي fetch قديم يلاقيها
for p in ["data/matches.json", "data/sigma_matches.json", "data/all_matches.json", "matches.json"]:
    pathlib.Path(p).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(p).write_text(json.dumps({"updated_at": d.get("updated_at"), "count": len(out), "matches": out}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Bridge done: {len(out)} matches -> 4 files")
