import json,pathlib
p=pathlib.Path('data/matches.json')
d=json.loads(p.read_text())
bl=d if isinstance(d,list) else d.get('matches',[])
seen={(m.get('team1','').lower(),m.get('team2','').lower(),m.get('date','')[:10]) for m in bl}
print('BASE',len(bl))
mp={'el':'UEFA Europa League','ecl':'UEFA Conference League','cli':'Copa Libertadores'}
for code,lg in mp.items():
 f=pathlib.Path(f'data/{code}_december.json')
 if not f.exists(): continue
 raw=json.loads(f.read_text())
 ms=raw if isinstance(raw,list) else raw.get('matches',[])
 add=0
 for m in ms:
  c=m.get('competition',{})
  if c and c.get('code') and c.get('code').upper()!=code.upper(): continue
  h=m.get('homeTeam',{}).get('name','')
  a=m.get('awayTeam',{}).get('name','')
  dt=(m.get('utcDate') or '')[:10]
  k=(h.lower(),a.lower(),dt)
  if not h or not a or not dt or k in seen: continue
  seen.add(k)
  bl.append({'team1':h,'team2':a,'date':dt,'league':lg,'source':'football-data.org'})
  add+=1
 print(code,'ADDED',add)
print('TOTAL',len(bl))
p.write_text(json.dumps(bl,ensure_ascii=False,indent=2))
