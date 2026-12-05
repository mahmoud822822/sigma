import os, json, urllib.request, urllib.parse, pathlib, time
KEY = os.environ.get('API_FOOTBALL_KEY','').strip()
LEAGUES = [(233,'Egyptian Premier League'), (307,'Saudi Pro League'), (128,'Argentine Primera Division'), (3,'UEFA Europa League'), (848,'UEFA Conference League')]
OUT = pathlib.Path('data/history_api_football.json')
all_h = []
if OUT.exists():
    try:
        all_h = json.loads(OUT.read_text(encoding='utf-8'))
    except:
        all_h = []
print('BEFORE', len(all_h))
seen = set((h.get('team1'), h.get('team2'), str(h.get('date',''))[:10]) for h in all_h)
for lid, lname in LEAGUES:
    for season in [2023, 2024]:
        qs = urllib.parse.urlencode({'league': lid, 'season': season})
        url = f"https://v3.football.api-sports.io/fixtures?{qs}"
        req = urllib.request.Request(url, headers={'x-apisports-key': KEY})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                j = json.loads(r.read().decode('utf-8'))
        except Exception as e:
            print('FAIL', lname, season, e)
            time.sleep(2)
            continue
        n = 0
        for f in j.get('response', []):
            fx = f.get('fixture', {}); tm = f.get('teams', {}); gl = f.get('goals', {})
            date = str(fx.get('date',''))[:10]
            t1 = tm.get('home',{}).get('name',''); t2 = tm.get('away',{}).get('name','')
            hg = gl.get('home'); ag = gl.get('away')
            if hg is None or ag is None: continue
            key = (t1, t2, date)
            if key in seen: continue
            seen.add(key)
            all_h.append({'date': date, 'league': lname, 'team1': t1, 'team2': t2, 'home_goals': hg, 'away_goals': ag, 'source': f'api-football {lid} {season}'})
            n += 1
        print('OK', lname, season, 'saved', n, 'total', len(all_h))
        time.sleep(2)
OUT.write_text(json.dumps(all_h, ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE TOTAL', len(all_h))
