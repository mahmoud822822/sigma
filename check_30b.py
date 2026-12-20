import json
d=json.load(open('check_30.json'))
m=d.get('matches',[])
from collections import Counter
print('total=', len(m))
print('by_date=', dict(sorted(Counter([x.get('date') for x in m]).items())[-8:]))
print('dec2=', len([x for x in m if x.get('date')=='2026-12-02']))
print('dec3=', len([x for x in m if x.get('date')=='2026-12-03']))
print('after_dec3=', len([x for x in m if (x.get('date') or '')>'2026-12-03']))
print('finished=', len([x for x in m if x.get('status')=='finished']))
print('upcoming=', len([x for x in m if x.get('status')=='upcoming']))
print('none_status=', len([x for x in m if x.get('status') is None]))
