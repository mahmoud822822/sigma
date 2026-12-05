import json, pathlib, datetime
today = '2026-12-05'
mp = pathlib.Path('data/matches.json')
hp = pathlib.Path('data/history.json')
md = json.loads(mp.read_text(encoding='utf-8'))
mlist = md if isinstance(md, list) else md.get('matches', md.get('upcoming', []))
hd = json.loads(hp.read_text(encoding='utf-8'))
hlist = hd if isinstance(hd, list) else hd.get('history', hd.get('matches', []))
keep=[]
moved=0
for m in mlist:
    d = str(m.get('date',''))[:10]
    if d and d < today:
        # متنقلش بنتيجة وهمية، سجلها كـ خلصت ومحتاجة نتيجة حقيقية
        nm = dict(m)
        nm['status'] = 'FINISHED_NEED_SCORE'
        nm['home_goals'] = None
        nm['away_goals'] = None
        nm['prediction'] = {}
        nm['source'] = (m.get('source','') + ' | moved past 02-12 no score').strip()
        # امنع التكرار
        key = (nm.get('team1'), nm.get('team2'), d)
        if key not in [(x.get('team1'), x.get('team2'), str(x.get('date',''))[:10]) for x in hlist]:
            hlist.append(nm)
            moved+=1
    else:
        keep.append(m)
print('MOVED', moved, 'KEEP UPCOMING', len(keep))
# حفظ القادمة من غير اللي فات
if isinstance(md, list):
    mp.write_text(json.dumps(keep, ensure_ascii=False, indent=2), encoding='utf-8')
else:
    if 'matches' in md: md['matches']=keep
    elif 'upcoming' in md: md['upcoming']=keep
    mp.write_text(json.dumps(md, ensure_ascii=False, indent=2), encoding='utf-8')
# حفظ التاريخ
if isinstance(hd, list):
    hp.write_text(json.dumps(hlist, ensure_ascii=False, indent=2), encoding='utf-8')
else:
    if 'history' in hd: hd['history']=hlist
    elif 'matches' in hd: hd['matches']=hlist
    hp.write_text(json.dumps(hd, ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE')
