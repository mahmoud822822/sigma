import json, urllib.request, pathlib
LEAGUES = {'en.1':'English Premier League','en.2':'English Championship','es.1':'Spanish La Liga','it.1':'Italian Serie A','de.1':'German Bundesliga','fr.1':'French Ligue 1','nl.1':'Dutch Eredivisie','pt.1':'Portuguese Primeira Liga'}
ratings={}
for code, name in LEAGUES.items():
    url=f'https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/{code}.json'
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=25) as r:
            data=json.loads(r.read().decode('utf-8'))
        # الإصلاح هنا: لو list خده على طول، لو dict خد matches جواه
        if isinstance(data, list):
            ms=data
        elif isinstance(data, dict):
            ms=data.get('matches', [])
        else:
            ms=[]
        c=0
        for m in ms:
            if not isinstance(m, dict): continue
            sc=m.get('score')
            ft=None
            if isinstance(sc, dict):
                ft=sc.get('ft') or sc.get('fullTime') or sc.get('full_time')
            elif isinstance(sc, (list, tuple)) and len(sc)==2:
                ft=list(sc)
            elif isinstance(sc, str) and '-' in sc:
                try: ft=[int(x) for x in sc.split('-')]
                except: ft=None
            if not ft or len(ft)!=2: continue
            t1=(m.get('team1') or '').strip(); t2=(m.get('team2') or '').strip()
            if not t1 or not t2: continue
            for t,gf,ga in [(t1,ft[0],ft[1]), (t2,ft[1],ft[0])]:
                d=ratings.setdefault(t, {'gf':0,'ga':0,'n':0})
                d['gf']+=int(gf); d['ga']+=int(ga); d['n']+=1
            c+=1
        print(f'OK {code} {name}: scored {c} / {len(ms)}')
    except Exception as e:
        print(f'NEED_SOURCE {code} {name}: {e}')
pathlib.Path('data/team_ratings_2025.json').write_text(json.dumps(ratings, ensure_ascii=False, indent=2), encoding='utf-8')
print('TEAMS', len(ratings))
for t in ['Tottenham Hotspur FC','Fulham FC','Liverpool FC','Sunderland AFC','Arsenal FC','Manchester City FC']:
    print(t, ratings.get(t, 'NO_FORM'))
