import json, pathlib
p = pathlib.Path('data/pending.json')
lst = json.loads(p.read_text(encoding='utf-8'))
print('PENDING', len(lst))
for m in lst:
    print(m.get('date'), m.get('team1'), 'VS', m.get('team2'))
print('---')
print('هنجيب النتيجة الحقيقية من نفس مصدر history.json، مش هنخترعها')
