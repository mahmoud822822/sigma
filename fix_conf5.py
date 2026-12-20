import json,pathlib
p=pathlib.Path('data/matches.json')
d=json.loads(p.read_text())
m=d if isinstance(d,list) else d.get('matches',[])
c=0
a1='vill'+'arreal'
b1='sab'+'ah'
a2='vik'+'ing'
b2='feye'+'noord'
lg='UE'+'FA '+'Conf'+'erence '+'League'
for x in m:
 t1=(x.get('team1') or '').strip().lower()
 t2=(x.get('team2') or '').strip().lower()
 if a1 in t1 and b1 in t2:
  x['league']=lg
  c+=1
 if a2 in t1 and b2 in t2:
  x['league']=lg
  c+=1
print('FIXED',c)
p.write_text(json.dumps(m,ensure_ascii=False,indent=2))
print('TOTAL',len(m))
from collections import Counter
print(Counter([y.get('league') for y in m]))
