import os, urllib.request, json
tok=os.environ.get('FOOTBALL_DATA_TOKEN','')
if not tok:
    print('NEED_TOKEN - اعمل read -s FOOTBALL_DATA_TOKEN الأول')
    raise SystemExit
for comp, name in [('CL','Champions League'), ('SA','Serie A - Brazil?'), ('PD','La Liga - check')]:
    url=f'https://api.football-data.org/v4/competitions/{comp}/matches?dateFrom=2026-12-01&dateTo=2026-12-31'
    req=urllib.request.Request(url, headers={'X-Auth-Token':tok, 'User-Agent':'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d=json.loads(r.read().decode('utf-8'))
        print(f'OK {comp} {name}: {len(d.get("matches",[]))}')
    except Exception as e:
        print(f'NEED_SOURCE {comp}: {e}')
