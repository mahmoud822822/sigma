import json, urllib.request, pathlib, datetime
OUT = pathlib.Path("data/matches.json")
OUT.parent.mkdir(parents=True, exist_ok=True)
SOURCES = [
    "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json",
    "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/de.1.json",
    "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/es.1.json",
    "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/it.1.json",
    "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/fr.1.json",
]
def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Sigma/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))
all_matches = []
errors = []
for url in SOURCES:
    try:
        data = fetch(url)
        for m in data.get("matches", []):
            all_matches.append({"date": m.get("date"), "time": m.get("time"), "team1": m.get("team1"), "team2": m.get("team2"), "league": data.get("name", ""), "source": "OpenFootball"})
    except Exception as e:
        errors.append(f"{url}: {e}")
dec = [m for m in all_matches if m["date"] and m["date"].startswith("2026-12")]
out = {"updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "source": "OpenFootball football.json", "count": len(dec), "matches": sorted(dec, key=lambda x: (x["date"] or "", x["time"] or "")), "errors": errors}
if len(dec) == 0 and OUT.exists():
    print("No new December data - keeping old file")
else:
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(dec)} December matches to {OUT}")

# --- Bridge: اكتب نفس الداتا بصيغ home/away عشان index.html القديم يفهمها ---
import pathlib as _pl, json as _js
try:
    _d = _js.loads(_pl.Path("data/matches.json").read_text(encoding="utf-8"))
    _out = []
    for _m in _d.get("matches", []):
        _t1 = _m.get("team1",""); _t2 = _m.get("team2","")
        _out.append({"date": _m.get("date"), "time": _m.get("time"), "team1": _t1, "team2": _t2, "home": _t1, "away": _t2, "home_team": _t1, "away_team": _t2, "league": _m.get("league",""), "competition": _m.get("league",""), "source": "OpenFootball", "status": "upcoming"})
    for _p in ["data/sigma_matches.json", "data/all_matches.json", "matches.json"]:
        _pl.Path(_p).write_text(_js.dumps({"updated_at": _d.get("updated_at"), "count": len(_out), "matches": _out}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Bridge auto: {len(_out)}")
except Exception as _e:
    print("Bridge skip:", _e)

# --- Auto: اكتب sigma_site.json اللي index.html بيقراه ---
import pathlib as _pl2, json as _js2
try:
    _d2 = _js2.loads(_pl2.Path("data/matches.json").read_text(encoding="utf-8"))
    _out2 = []
    _lgs = set()
    for _m in _d2.get("matches", []):
        _t1 = _m.get("team1",""); _t2 = _m.get("team2",""); _lg = _m.get("league","")
        _lgs.add(_lg)
        _out2.append({"date": _m.get("date"), "time": _m.get("time"), "team1": _t1, "team2": _t2, "home": _t1, "away": _t2, "home_team": _t1, "away_team": _t2, "league": _lg, "league_name": _lg, "competition": _lg, "elo_home": 1500, "elo_away": 1500, "elo_h": 1500, "elo_a": 1500, "status": "upcoming", "source": "OpenFootball"})
    _pl2.Path("data/sigma_site.json").write_text(_js2.dumps({"updated_at": _d2.get("updated_at"), "source": "OpenFootball", "count": len(_out2), "matches": _out2, "recent_results": [], "top_leagues": sorted(list(_lgs)), "weights": {}}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"sigma_site auto: {len(_out2)}")
except Exception as _e2:
    print("sigma_site skip:", _e2)

# --- ensure stats ---
import subprocess as _sp
try:
    _sp.run(["python3", "fix_site.py"], check=False)
except Exception as _e:
    print("fix_site skip:", _e)
