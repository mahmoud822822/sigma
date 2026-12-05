import json, pathlib
h1 = pathlib.Path('data/history.json')
old = json.loads(h1.read_text(encoding='utf-8')) if h1.exists() else []
if isinstance(old, dict): old = old.get('history', old.get('matches', []))
new = json.loads(pathlib.Path('data/history_api_football.json').read_text(encoding='utf-8'))
print('OLD', len(old), 'NEW', len(new))
seen = set((x.get('team1'), x.get('team2'), str(x.get('date',''))[:10]) for x in old)
added = 0
for x in new:
    k = (x.get('team1'), x.get('team2'), str(x.get('date',''))[:10])
    if k not in seen:
        seen.add(k); old.append(x); added += 1
print('ADDED', added, 'TOTAL', len(old))
h1.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding='utf-8')
