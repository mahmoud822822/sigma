import urllib.request, json
for repo in ['europe','asia','africa']:
    url=f'https://api.github.com/repos/openfootball/{repo}/contents/2026-27'
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            items=json.loads(r.read().decode('utf-8'))
        print(f'--- {repo} ---')
        for it in items[:60]:
            print(it.get('name'))
    except Exception as e:
        print(f'NEED_SOURCE {repo}: {e}')
