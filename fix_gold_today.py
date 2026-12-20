import json
d=json.load(open('data/matches.json'))
m=d if isinstance(d,list) else d.get('matches',[])
fixed=0
for x in m:
    pred=x.get('prediction',{})
    gold_in=pred.get('gold')
    if x.get('gold')!=gold_in:
        x['gold']=gold_in
        fixed+=1
    # الكورنرز مش حقيقية - رجعها غير معروف
    pred['corners_text']='غير معروف'
    x['home_corners']='NEED_SOURCE'
    x['away_corners']='NEED_SOURCE'
    x['prediction']=pred
json.dump(d, open('data/matches.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
today=[x for x in m if x.get('date')=='2026-12-12' and x.get('gold')==True]
print('FIXED:', fixed)
print('TODAY GOLD AFTER FIX:', len(today))
for x in today:
    print(x.get('team1'),'vs',x.get('team2'),'|',x.get('prediction',{}).get('score'),'| conf:',x.get('prediction',{}).get('confidence'))
