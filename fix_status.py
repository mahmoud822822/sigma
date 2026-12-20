import json
d=json.load(open('data/sigma_site.json'))
m=d.get('matches',[])
today='2026-12-04'
fixed=0
for x in m:
    if x.get('status') is None:
        x['status']='finished' if (x.get('date') or '') < today else 'upcoming'
        fixed+=1
print('total=', len(m))
print('fixed_none=', fixed)
print('finished_now=', len([x for x in m if x.get('status')=='finished']))
print('upcoming_now=', len([x for x in m if x.get('status')=='upcoming']))
print('dec2_3_finished=', len([x for x in m if x.get('date') in ('2026-12-02','2026-12-03') and x.get('status')=='finished']))
json.dump(d, open('data/sigma_site_fixed.json','w'), ensure_ascii=False)
print('saved_to=data/sigma_site_fixed.json')
