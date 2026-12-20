import json,pathlib
p=pathlib.Path('data/matches.json')
d=json.loads(p.read_text())
m=d if isinstance(d,list) else d.get('matches',[])
for x in m:
 if x.get('team1')=='【entity-Villarreal CF¦canonical_name=Villarreal CF】' and x.get('team2')=='Sabah FK':
  x['league']='【entity-UEFA Conference League¦canonical_name=UEFA Conference League】'
 if x.get('team1')=='Viking FK' and x.get('team2')=='【entity-Feyenoord Rotterdam¦canonical_name=Feyenoord Rotterdam】':
  x['league']='【entity-UEFA Conference League¦canonical_name=UEFA Conference League】'
p.write_text(json.dumps(m,ensure_ascii=False,indent=2))
print(len(m))
from collections import Counter
print(Counter([y.get('league') for y in m]))
