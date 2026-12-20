import json,pathlib
p=pathlib.Path('data/matches.json')
d=json.loads(p.read_text())
m=d if isinstance(d,list) else d.get('matches',[])
c=0
for x in m:
 t1=(x.get('team1') or '').strip().lower()
 t2=(x.get('team2') or '').strip().lower()
 if '【entity-villarreal¦canonical_name=Villarreal】' in t1 and 'sabah' in t2:
  x['league']=' 【entity-UEFA Conference League¦canonical_name=UEFA Conference League】'
  c+=1
 if '【entity-viking¦canonical_name=Viking】' in t1 and '【entity-feyenoord¦canonical_name=Feyenoord】' in t2:
  x['league']=' 【entity-UEFA Conference League¦canonical_name=UEFA Conference League】'
  c+=1
print('FIXED',c)
p.write_text(json.dumps(m,ensure_ascii=False,indent=2))
print('TOTAL',len(m))
from collections import Counter
print(Counter([y.get('league') for y in m]))
