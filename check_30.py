import json
d=json.load(open('check_30.json'))
m=d.get('matches',[])
print('pushed_matches=', len(m))
print('pushed_dates=', sorted(set([x.get('date') for x in m]))[:10])
print('pushed_status=', sorted(set([str(x.get('status')) for x in m]))[:10])
