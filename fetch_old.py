import os, json, pathlib, time, urllib.request

TOKEN = os.environ.get('FD_TOKEN','').strip()
if not TOKEN:
    print('NO TOKEN - اعمل read -s FD_TOKEN الاول')
    raise SystemExit(1)

# كود الدوري في football-data.org
COMPS = [
    ('PL','English Premier League'),
    ('SA','Serie A'),
    ('PD','La Liga'),
    ('BL1','Bundesliga'),
    ('FL1','Ligue 1'),
    ('DED','Eredivisie'),
    ('PPL','Primeira Liga'),
    ('ELC','Championship'),
    ('CL','UEFA Champions League'),
    ('EL','UEFA Europa League'),
    ('ECL','UEFA Conference League'),
    ('BSA','Brasileirao Serie A'),
]
SEASONS = [2024, 2025]  # 2024 = موسم 2024-25، 2025 = موسم 2025-26

history = []
seen = set()

for code, league_name in COMPS:
    for season in SEASONS:
        url = f"https://api.football-data.org/v4/competitions/{code}/matches?season={season}&status=FINISHED&limit=500"
        req = urllib.request.Request(url, headers={'X-Auth-Token': TOKEN})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode('utf-8'))
        except Exception as e:
            print('FAIL', code, season, e)
            time.sleep(7)
            continue
        n = 0
        for m in data.get('matches', []):
            sc = m.get('score', {}).get('fullTime', {}) or {}
            hg = sc.get('home'); ag = sc.get('away')
            if hg is None or ag is None:
                continue
            date = str(m.get('utcDate',''))[:10]
            key = (m.get('homeTeam',{}).get('name'), m.get('awayTeam',{}).get('name'), date)
            if key in seen:
                continue
            seen.add(key)
            history.append({
                'date': date,
                'league': league_name,
                'team1': m.get('homeTeam',{}).get('name',''),
                'team2': m.get('awayTeam',{}).get('name',''),
                'home_goals': int(hg),
                'away_goals': int(ag),
                'home_corners': None,
                'away_corners': None,
                'prediction': {},
                'source': f'football-data.org {code} {season}',
            })
            n += 1
        print('OK', code, season, 'added', n, 'total', len(history))
        time.sleep(7)  # 10 req/min

# احفظ النضيف بس، وامسح الوهمي القديم
pathlib.Path('data/history.json').write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding='utf-8')
# CSV بنفس الصيغة
import csv
with open('data/sigma_history.csv','w',newline='',encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['date','league','home','away','home_goals','away_goals','home_corners','away_corners'])
    w.writeheader()
    for h in history:
        w.writerow({'date':h['date'],'league':h['league'],'home':h['team1'],'away':h['team2'],'home_goals':h['home_goals'],'away_goals':h['away_goals'],'home_corners':'','away_corners':''})
print('DONE HISTORY', len(history))
