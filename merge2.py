import json,pathlib
base=json.loads(pathlib.Path('data/matches.json').read_text())
bl=base if isinstance(base,list) else base.get('matches',[])
print('BASE',len(bl))
seen={(m.get('team1','').lower(),m.get('team2','').lower(),m.get('date','')[:10]) for m in bl}
for f,lg,code in [('data/cl_december.json','UEFA Champions League','CL'),('data/bsa_december.json','Brazilian Serie A','BSA')]:
 raw=json.loads(pathlib.Path(f).read_text())
 ms=raw if isinstance(raw,list) else raw.get('matches',[])
 for m in ms:
  c=m.get('competition',{})
  if c and c.get('code')!=code: continue
  h=m.get('homeTeam',{}).get('name','')
  a=m.get('awayTeam',{}).get('name','')
  d=(m.get('utcDate') or '')[:10]
  k=(h.lower(),a.lower(),d)
  if k in seen: continue
  seen.add(k)
  bl.append({'team1':h,'team2':a,'date':d,'league':lg,'source':'football-data.org'})
print('TOTAL',len(bl))
pathlib.Path('data/matches.json').write_text(json.dumps(bl,ensure_ascii=False,indent=2))
