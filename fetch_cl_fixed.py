import os, urllib.request, json, pathlib
tok=os.environ.get('FOOTBALL_DATA_TOKEN','')
print('TOKEN_LEN', len(tok))
for comp in ['CL','BSA']:
    url=f'https://api.football-data.org/v4/competitions/{comp}/matches?dateFrom=2026-12-01&dateTo=2026-12-31'
    req=urllib.request.Request(url, headers={'X-Auth-Token':tok, 'User-Agent':'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d=json.loads(r.read().decode('utf-8'))
        ms=d.get('matches',[])
        print(f'OK {comp}: {len(ms)}')
        for m in ms[:5]:
            print(m.get('utcDate'), m.get('homeTeam',{}).get('name'), 'vs', m.get('awayTeam',{}).get('name'))
        pathlib.Path(f'data/{comp.lower()}_december.json').write_text(json.dumps(ms, ensure_ascii=False, indent=2), encoding='utf-8')
    except Exception as e:
        print(f'NEED_SOURCE {comp}: {e}')
