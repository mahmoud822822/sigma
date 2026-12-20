import json, urllib.request, collections, pathlib
LEAGUES = {'en.1':'English Premier League','en.2':'English Championship','es.1':'Spanish La Liga','it.1':'Italian Serie A','de.1':'German Bundesliga','fr.1':'French Ligue 1','nl.1':'Dutch Eredivisie','pt.1':'Portuguese Primeira Liga'}
ratings={}
for code, name in LEAGUES.items():
    url=f'https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/{code}.json'
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=25) as r:
            data=json.loads(r.read().decode('utf-8'))
        ms=data.get('matches', data if isinstance(data, list) else [])
        c=0
        for m in ms:
            sc=m.get('score')
            if not sc: continue
            ft=sc.get('ft') or sc.get('fullTime') or []
            if len(ft)!=2: continue
            t1=(m.get('team1') or '').strip(); t2=(m.get('team2') or '').strip()
            for t,gf,ga in [(t1,ft[0],ft[1]), (t2,ft[1],ft[0])]:
                d=ratings.setdefault(t, {'gf':0,'ga':0,'n':0})
                d['gf']+=gf; d['ga']+=ga; d['n']+=1
            c+=1
        print(f'OK {code} {name}: scored {c} / {len(ms)}')
    except Exception as e:
        print(f'NEED_SOURCE {code} {name}: {e}')
pathlib.Path('data/team_ratings_2025.json').write_text(json.dumps(ratings, ensure_ascii=False, indent=2), encoding='utf-8')
print('TEAMS', len(ratings))
for t in ['Tottenham Hotspur FC','Fulham FC','Liverpool FC','Sunderland AFC','Arsenal FC','Manchester City FC']:
    print(t, ratings.get(t, 'NO_FORM'))
