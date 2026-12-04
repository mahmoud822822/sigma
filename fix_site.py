import json, pathlib, datetime
src = pathlib.Path("data/matches.json")
d = json.loads(src.read_text(encoding="utf-8"))
out = []
leagues = set()
today = datetime.date.today().isoformat()
for m in d.get("matches", []):
    t1 = m.get("team1") or m.get("home") or ""
    t2 = m.get("team2") or m.get("away") or ""
    lg = m.get("league") or ""
    leagues.add(lg)
    out.append({
        "date": m.get("date"), "time": m.get("time"), "kickoff": m.get("time"),
        "team1": t1, "team2": t2,
        "home": t1, "away": t2,
        "home_team": t1, "away_team": t2,
        "league": lg, "league_name": lg,
        "competition": lg,
        "elo_home": 1500, "elo_away": 1500,
        "elo_h": 1500, "elo_a": 1500,
        "key": f"{m.get('date')}_{t1}_vs_{t2}",
        "dc_prob": 0, "dc_prob_capped": 0, "conf": 0,
        "golden": False, "over25": 0, "btts": 0, "consensus": "3/3",
        "status": "upcoming", "source": "OpenFootball"
    })
upcoming = [x for x in out if str(x.get("date","")) >= today]
site = {
    "updated_at": d.get("updated_at"),
    "source": "OpenFootball football.json",
    "count": len(out),
    "stats": {"upcoming": len(upcoming), "total": len(out), "finished": len(out)-len(upcoming), "accuracy": 0, "golden": 0, "safe": 0},
    "matches": out,
    "recent_results": [],
    "top_leagues": sorted(list(leagues)),
    "weights": {}
}
pathlib.Path("data/sigma_site.json").write_text(json.dumps(site, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"sigma_site done: total {len(out)} upcoming {len(upcoming)} today {today}")
