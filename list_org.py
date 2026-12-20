import urllib.request, json
url='https://api.github.com/orgs/openfootball/repos?per_page=100'
req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=20) as r:
    items=json.loads(r.read().decode('utf-8'))
print('REPOS', len(items))
for it in items:
    print(it.get('name'), '-', it.get('description','')[:80])
