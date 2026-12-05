import json, math, pathlib
def pois(lam,k):
    if lam<=0:
        return 1.0 if k==0 else 0.0
    return math.exp(-lam)*(lam**k)/math.factorial(k)
p = pathlib.Path('data/matches.json')
d = json.loads(p.read_text(encoding='utf-8'))
lst = d if isinstance(d, list) else d.get('matches', d.get('upcoming', d.get('data', [])))
fixed=0
for m in lst:
    pred = m.get('prediction', {}) or {}
    # جرب كل المفاتيح المحتملة للأهداف المتوقعة
    hg = pred.get('home_goals', pred.get('exp_home', pred.get('home_expected', pred.get('xg_home'))))
    ag = pred.get('away_goals', pred.get('exp_away', pred.get('away_expected', pred.get('xg_away'))))
    if hg is None or ag is None:
        # لو مفيش xg في التوقع، خدها من التوقع العام أو من المتوسط
        hg = pred.get('home_xg', 1.52)
        ag = pred.get('away_xg', 1.20)
        # لو لسه مفيش، تخطى وخليك على المتوسط
        if hg is None: hg = 1.52
        if ag is None: ag = 1.20
    try:
        hg=float(hg); ag=float(ag)
    except:
        continue
    draw = sum(pois(hg,k)*pois(ag,k) for k in range(0,11))
    home = sum(pois(hg,i)*pois(ag,j) for i in range(0,11) for j in range(0,11) if i>j)
    away = sum(pois(hg,i)*pois(ag,j) for i in range(0,11) for j in range(0,11) if i<j)
    btts = (1-pois(hg,0))*(1-pois(ag,0))
    # حدث كل المفاتيح المحتملة
    for k,v in [('draw',round(draw*100,1)), ('draw_prob',round(draw*100,1)), ('btts',round(btts*100,1)), ('btts_prob',round(btts*100,1)), ('home',round(home*100,1)), ('away',round(away*100,1)), ('home_win',round(home*100,1)), ('away_win',round(away*100,1))]:
        pred[k]=v
    m['prediction']=pred
    fixed+=1
if isinstance(d, list):
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
else:
    # حافظ على شكل الملف الأصلي
    if 'matches' in d: d['matches']=lst
    elif 'upcoming' in d: d['upcoming']=lst
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
print('FIXED POISSON', fixed)
# تحقق من أول ماتش
print('SAMPLE', lst[0].get('prediction') if lst else 'EMPTY')
