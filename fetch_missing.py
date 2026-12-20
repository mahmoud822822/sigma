import urllib.request, json
tests=[
 ('cl','https://raw.githubusercontent.com/openfootball/europe/master/2026-27/cl.json'),
 ('el','https://raw.githubusercontent.com/openfootball/europe/master/2026-27/el.json'),
 ('sa','https://raw.githubusercontent.com/openfootball/asia/master/2026-27/sa.1.json'),
 ('eg','https://raw.githubusercontent.com/openfootball/africa/master/2026-27/eg.1.json'),
]
for code, url in tests:
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            d=json.loads(r.read().decode('utf-8'))
        ms=d if isinstance(d, list) else d.get('matches', [])
        print(f'OK {code}: {len(ms)}')
    except Exception as e:
        print(f'NEED_SOURCE {code}: {e}')
