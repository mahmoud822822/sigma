import urllib.request, json
for repo, path in [
  ('champions-league',''),
  ('champions-league','2026-27'),
  ('europe','2026-27'),
  ('world','2026-27'),
]:
    url=f'https://api.github.com/repos/openfootball/{repo}/contents/{path}' if path else f'https://api.github.com/repos/openfootball/{repo}/contents'
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            items=json.loads(r.read().decode('utf-8'))
        print(f'--- {repo}/{path} ---')
        for it in items[:80]:
            print(it.get('name'))
    except Exception as e:
        print(f'NEED_SOURCE {repo}/{path}: {e}')
