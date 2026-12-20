import os, json, urllib.request, urllib.parse
KEY = os.environ.get('API_FOOTBALL_KEY','').strip()
print('KEY LEN', len(KEY))
def call(params):
    qs = urllib.parse.urlencode(params)
    url = f"https://v3.football.api-sports.io/fixtures?{qs}"
    print('\nURL', url)
    req = urllib.request.Request(url, headers={'x-apisports-key': KEY})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.loads(r.read().decode('utf-8'))
    print('results', j.get('results'), 'errors', j.get('errors'), 'paging', j.get('paging'))
    resp = j.get('response', [])
    print('len response', len(resp))
    for f in resp[:3]:
        fx = f.get('fixture', {}); tm = f.get('teams', {})
        print(' -', fx.get('date'), fx.get('status',{}).get('short'), tm.get('home',{}).get('name'), 'vs', tm.get('away',{}).get('name'))
    return j

# 1 - المصري من غير فلتر تاريخ
call({'league': 233, 'season': 2025})
# 2 - المصري بفلتر تاريخ بس من غير status
call({'league': 233, 'season': 2025, 'from': '2026-12-05', 'to': '2026-12-31'})
# 3 - يوروبا ليج
call({'league': 3, 'season': 2025, 'from': '2026-12-05', 'to': '2026-12-31'})
# 4 - يوروبا ليج من غير تاريخ
call({'league': 3, 'season': 2025})
