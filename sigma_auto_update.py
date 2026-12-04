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
