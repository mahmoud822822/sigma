import os, json, pathlib, time, urllib.request, urllib.parse

KEY = os.environ.get('API_FOOTBALL_KEY','').strip()
if not KEY:
    print('NO KEY - اعمل read -s API_FOOTBALL_KEY الاول')
    raise SystemExit(1)

# id في API-Football v3: 233 مصري، 307 سعودي، 128 أرجنتيني، 253 【entity-MLS¦canonical_name=MLS】، 13 ليبرتادوريس، 3 يوروبا، 848 كونفرنس
LEAGUES = [
    (233, 'Egyptian Premier League', [2025]),
    (307, 'Saudi Pro League', [2025]),
    (128, 'Argentine Primera Division', [2025, 2026]),
    (253, '【entity-MLS¦canonical_name=MLS】', [2026]),
    (13, '【entity-Copa Libertadores¦canonical_name=Copa Libertadores】', [2026]),
    (3, '【entity-UEFA Europa League¦canonical_name=UEFA Europa League】', [2025]),
    (848, '【entity-UEFA Conference League¦canonical_name=UEFA Conference League】', [2025]),
]

MP = pathlib.Path('data/matches.json')
data = json.loads(MP.read_text(encoding='utf-8')) if MP.exists() else {}
matches = data.get('matches', data if isinstance(data, list) else [])
print('BEFORE', len(matches))
seen = set((m.get('team1'), m.get('team2'), str(m.get('date',''))[:10]) for m in matches)

added = 0
for lid, lname, seasons in LEAGUES:
    for season in seasons:
        # القادم بس في ديسمبر 2026
        qs = urllib.parse.urlencode({'league': lid, 'season': season, 'from': '2026-12-05', 'to': '2026-12-31', 'status': 'NS'})
        url = f"https://v3.football.api-sports.io/fixtures?{qs}"
        req = urllib.request.Request(url, headers={'x-apisports-key': KEY})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read().decode('utf-8'))
        except Exception as e:
            print('FAIL', lname, season, e)
            time.sleep(2)
            continue
        n = 0
        for f in j.get('response', []):
            fx = f.get('fixture', {})
            lg = f.get('league', {})
            tm = f.get('teams', {})
            date = str(fx.get('date',''))[:10]
            t1 = tm.get('home',{}).get('name','')
            t2 = tm.get('away',{}).get('name','')
            key = (t1, t2, date)
            if key in seen:
                continue
            seen.add(key)
            matches.append({
                'date': date,
                'time': str(fx.get('date',''))[11:16],
                'league': lname,
                'team1': t1,
                'team2': t2,
                'status': 'upcoming',
                'home_goals': None,
                'away_goals': None,
                'home_corners': None,
                'away_corners': None,
                'prediction': {},
                'source': f'api-football {lid} {season}',
            })
            n += 1; added += 1
        print('OK', lname, season, 'added', n, 'total', len(matches))
        time.sleep(2)  # المجاني 100 طلب في اليوم، منضغطش

if isinstance(data, dict):
    data['matches'] = matches
else:
    data = matches
MP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE ADDED', added, 'TOTAL', len(matches))
