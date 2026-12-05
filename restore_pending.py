import json, pathlib, subprocess
# جيب النسخة اللي قبل النقل من جيت
old = subprocess.check_output(['git','show','71595df:data/matches.json']).decode('utf-8')
d = json.loads(old)
lst = d if isinstance(d, list) else d.get('matches', d.get('upcoming', []))
pending=[]
for m in lst:
    dt=str(m.get('date',''))[:10]
    if dt and dt < '2026-12-05':
        nm=dict(m)
        nm['status']='FINISHED_NEED_SCORE'
        nm['home_goals']=None
        nm['away_goals']=None
        nm['prediction']={}
        pending.append(nm)
print('PENDING',len(pending))
pathlib.Path('data/pending.json').write_text(json.dumps(pending,ensure_ascii=False,indent=2),encoding='utf-8')
for p in pending[:5]:
    print(p.get('date'),p.get('team1'),p.get('team2'))
