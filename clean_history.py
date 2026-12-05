import json, pathlib, re
HJ = pathlib.Path('data/history.json')
H = json.loads(HJ.read_text(encoding='utf-8')) if HJ.exists() else []
print('BEFORE', len(H))
clean = []
seen = set()
for h in H:
    key = (h.get('team1'), h.get('team2'), h.get('date'))
    if key in seen:
        continue
    seen.add(key)
    d = str(h.get('date',''))
    # احذف التاريخ المتلخبط زي 2026-11-22-2026
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', d):
        continue
    # احذف أي ماتش في المستقبل ومتسجل كقديم
    if d > '2026-12-05':
        continue
    hg = h.get('home_goals', 0) or 0
    ag = h.get('away_goals', 0) or 0
    hc = h.get('home_corners', 0) or 0
    ac = h.get('away_corners', 0) or 0
    # ده هو الوهمي: 0-0 أهداف و 0-0 ركنيات
    if hg==0 and ag==0 and hc==0 and ac==0:
        continue
    # احذف فرق المنتخبات الوهمية لو جت من نفس المصدر الوهمي
    if h.get('league','') in ['ncaa-division-i-women']:
        continue
    clean.append(h)
HJ.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding='utf-8')
print('AFTER', len(clean))
print('REMOVED', len(H)-len(clean))
