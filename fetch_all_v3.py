import json, urllib.request, collections, pathlib
# كل الدوريات اللي هنحاول نجيبها - لو واحد فشل، بنسيبه NEED_SOURCE مش بنخترعه
LEAGUES = {
 'en.1': 'English Premier League', 'en.2': 'English Championship',
 'es.1': 'Spanish La Liga', 'es.2': 'Spanish Segunda',
 'it.1': 'Italian Serie A', 'it.2': 'Italian Serie B',
 'de.1': 'German Bundesliga', 'de.2': 'German 2. Bundesliga',
 'fr.1': 'French Ligue 1', 'fr.2': 'French Ligue 2',
 'nl.1': 'Dutch Eredivisie', 'pt.1': 'Portuguese Primeira Liga',
 'cl': 'UEFA Champions League', 'el': 'UEFA Europa League',
 'sa.1': 'Saudi Pro League', 'eg.1': 'Egyptian Premier League',
 'br.1': 'Brazilian Serie A', 'ar.1': 'Argentine Primera',
 'us.1': 'MLS USA',
}
all_matches=[]
ratings=collections.defaultdict(lambda: {'gf':0,'ga':0,'n':0})
for code, name in LEAGUES.items():
    url=f'https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/{code}.json'
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            data=json.loads(r.read().decode('utf-8'))
        ms=data.get('matches', data if isinstance(data, list) else [])
        print(f'OK {code} {name}: {len(ms)}')
        for m in ms:
            t1=(m.get('team1') or '').strip(); t2=(m.get('team2') or '').strip()
            # نتايج حقيقية بس - لو مفيش سكور، بنحطها قادمة من غير فورمة
            sc=m.get('score')
            if sc and isinstance(sc, dict):
                ft=sc.get('ft') or sc.get('fullTime') or []
                if len(ft)==2:
                    ratings[t1]['gf']+=ft[0]; ratings[t1]['ga']+=ft[1]; ratings[t1]['n']+=1
                    ratings[t2]['gf']+=ft[1]; ratings[t2]['ga']+=ft[0]; ratings[t2]['n']+=1
            all_matches.append({'date':m.get('date',''), 'time':m.get('time',''), 'team1':t1, 'team2':t2, 'league':name, 'source':'OpenFootball'})
    except Exception as e:
        print(f'NEED_SOURCE {code} {name}: {e}')
        continue
pathlib.Path('data/all_matches_v3.json').write_text(json.dumps(all_matches, ensure_ascii=False, indent=2), encoding='utf-8')
pathlib.Path('data/team_ratings.json').write_text(json.dumps(dict(ratings), ensure_ascii=False, indent=2), encoding='utf-8')
print('TOTAL', len(all_matches), 'TEAMS_WITH_FORM', len(ratings))
print('LEAGUES_FOUND', collections.Counter([x['league'] for x in all_matches]))
