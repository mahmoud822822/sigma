import json, pathlib, math, collections
hist_p = pathlib.Path('data/history.json')
match_p = pathlib.Path('data/matches.json')
agents_p = pathlib.Path('data/agents.json')
def load(p):
    d = json.loads(p.read_text(encoding='utf-8'))
    if isinstance(d, list): return d
    return d.get('history', d.get('matches', d.get('upcoming', [])))
hist = load(hist_p)
matches = load(match_p)
print('HIST', len(hist), 'MATCHES', len(matches))
def pois(lam,k):
    if lam<=0: return 1.0 if k==0 else 0.0
    return math.exp(-lam)*(lam**k)/math.factorial(k)
# 1 - وكيل الداتا: اتعلم من كل ماتش
teams = {}
for m in hist:
    hg = m.get('home_goals'); ag = m.get('away_goals')
    if hg is None or ag is None: continue
    t1 = m.get('team1'); t2 = m.get('team2'); d = str(m.get('date',''))[:10]
    for t, gf, ga, is_home in [(t1,hg,ag,True),(t2,ag,hg,False)]:
        s = teams.setdefault(t, {'played':0,'gf':0,'ga':0,'home_gf':0,'home_ga':0,'away_gf':0,'away_ga':0,'wins':0,'draws':0,'losses':0,'last5':[]})
        s['played']+=1; s['gf']+=gf; s['ga']+=ga
        if is_home: s['home_gf']+=gf; s['home_ga']+=ga
        else: s['away_gf']+=gf; s['away_ga']+=ga
        if gf>ga: s['wins']+=1; r='W'
        elif gf==ga: s['draws']+=1; r='D'
        else: s['losses']+=1; r='L'
        s['last5'].append((d,r))
# رتب آخر 5
for t,s in teams.items():
    s['last5'] = sorted(s['last5'])[-5:]
    s['last5_str'] = ''.join([r for _,r in s['last5']])
    s['attack'] = round(s['gf']/s['played'],3) if s['played'] else 0
    s['defense'] = round(s['ga']/s['played'],3) if s['played'] else 0
    s['home_attack'] = round(s['home_gf']/max(1,sum(1 for _ in s['last5'])),3)
    # متوسط عام للهجوم والدفاع
# 2 - وكيل الركنيات: اتعلم بس لو الرقم حقيقي
corners = {}
for m in hist:
    hc = m.get('home_corners'); ac = m.get('away_corners')
    for t,c in [(m.get('team1'),hc),(m.get('team2'),ac)]:
        if c is None: continue
        s = corners.setdefault(t, {'n':0,'total':0})
        s['n']+=1; s['total']+=c
for t,s in corners.items():
    s['avg'] = round(s['total']/s['n'],2) if s['n'] else None
print('TEAMS LEARNED', len(teams), 'CORNERS TEAMS', len(corners))
# 3 - وكيل الذهبي: اتعلم من اللي فات
gold_total=0; gold_win=0
for m in hist:
    pred = m.get('prediction_before', m.get('prediction',{})) or {}
    if pred.get('gold'):
        gold_total+=1
        # لو النتيجة الحقيقية طابقت توقع الذهبي، احسبها صح - ببساطة: لو الفريق اللي توقعناه كسب
        # هنا بنحسبها من home_goals و away_goals لو التوقع كان home_win
        hg=m.get('home_goals'); ag=m.get('away_goals')
        if hg is not None and ag is not None:
            if pred.get('home',0)>70 and hg>ag: gold_win+=1
            elif pred.get('away',0)>70 and ag>hg: gold_win+=1
gold_rate = round(gold_win/max(1,gold_total)*100,1) if gold_total else 0
print('GOLD LEARNED', gold_total, gold_win, gold_rate)
# 4 - وكيل التحليل: فكر تفكير عميق لكل ماتش قادم
avg_home = 1.52; avg_away = 1.20
updated=0
for m in matches:
    t1=m.get('team1'); t2=m.get('team2')
    s1=teams.get(t1, {'attack':avg_home,'defense':avg_away,'played':0,'last5_str':'???'})
    s2=teams.get(t2, {'attack':avg_away,'defense':avg_home,'played':0,'last5_str':'???'})
    # بواسون من تعلم الوكلاء
    lam_home = max(0.2, (s1['attack']/avg_home)*(s2['defense']/avg_away)*avg_home)
    lam_away = max(0.2, (s2['attack']/avg_away)*(s1['defense']/avg_home)*avg_away)
    lam_home=round(lam_home,2); lam_away=round(lam_away,2)
    draw=sum(pois(lam_home,k)*pois(lam_away,k) for k in range(0,11))
    home=sum(pois(lam_home,i)*pois(lam_away,j) for i in range(0,11) for j in range(0,11) if i>j)
    away=sum(pois(lam_home,i)*pois(lam_away,j) for i in range(0,11) for j in range(0,11) if i<j)
    btts=(1-pois(lam_home,0))*(1-pois(lam_away,0))
    over25=sum(pois(lam_home,i)*pois(lam_away,j) for i in range(0,11) for j in range(0,11) if i+j>2.5)
    # ركنيات: لو الوكيل اتعلمها، اعرضها، لو لأ، غير معروف
    c1=corners.get(t1,{}).get('avg'); c2=corners.get(t2,{}).get('avg')
    corners_text = f"{c1} - {c2}" if c1 is not None and c2 is not None else "غير معروف"
    # ذهبي: شرط صارم من وكيل الذهبي
    is_gold = (home>0.70 or away>0.70) and s1.get('played',0)>=5 and s2.get('played',0)>=5
    # تفكير عميق 7 خطوات
    steps=[
        f"1- فورمة: {t1} آخر 5 {s1.get('last5_str','???')} - {t2} آخر 5 {s2.get('last5_str','???')}",
        f"2- هجوم/دفاع: {t1} هجوم {s1.get('attack')} دفاع {s1.get('defense')} - {t2} هجوم {s2.get('attack')} دفاع {s2.get('defense')}",
        f"3- أرض: {t1} على أرضه أقوى بـ {lam_home} هدف متوقع، و {t2} بره بـ {lam_away}",
        f"4- بواسون: أرض {round(home*100,1)}% - تعادل {round(draw*100,1)}% - ضيف {round(away*100,1)}% - BTTS {round(btts*100,1)}% - Over 2.5 {round(over25*100,1)}%",
        f"5- ركنيات: {corners_text} - لو غير معروف، الوكيل مش بيخترع",
        f"6- إصابات/تشكيلات: NEED_SOURCE - لو مفيش مصدر حقيقي، الوكيل بيقول مش معروف",
        f"7- ذهبي: {'ذهبي' if is_gold else 'مش ذهبي'} - شروط الذهبي من وكيل الذهبي: 1X2 > 70% + فورمة + لعب 5+",
    ]
    conclusion = f"الاستنتاج: {t1} {round(home*100,1)}% / تعادل {round(draw*100,1)}% / {t2} {round(away*100,1)}% - الأقرب {'فوز '+t1 if home>away and home>draw else 'فوز '+t2 if away>home and away>draw else 'تعادل'}"
    pred = m.get('prediction',{}) or {}
    pred.update({'home':round(home*100,1),'draw':round(draw*100,1),'away':round(away*100,1),'btts':round(btts*100,1),'over_2_5':round(over25*100,1),'home_goals':lam_home,'away_goals':lam_away,'gold':is_gold,'corners_text':corners_text})
    m['prediction']=pred
    m['deep_thinking']=steps
    m['conclusion']=conclusion
    m['agents_votes']={'data':f"{s1.get('attack')}-{s2.get('attack')}",'poisson':f"{lam_home}-{lam_away}",'corners':corners_text,'gold':is_gold}
    updated+=1
print('UPDATED MATCHES WITH DEEP THINKING', updated)
# حفظ الوكلاء
agents = {
    'data_agent': {'teams': len(teams), 'learned_from': len(hist)},
    'poisson_agent': {'avg_home': avg_home, 'avg_away': avg_away},
    'corners_agent': {'teams_with_real_corners': len(corners), 'status': 'learn only real, else غير معروف'},
    'injuries_agent': {'status': 'NEED_SOURCE - no invented lineups'},
    'gold_agent': {'gold_total': gold_total, 'gold_win': gold_win, 'gold_rate': gold_rate},
    'analysis_agent': {'steps': 7, 'type': 'deep thinking per match'},
    'teams': teams,
}
agents_p.write_text(json.dumps(agents, ensure_ascii=False, indent=2), encoding='utf-8')
# حفظ الماتشات
md = json.loads(match_p.read_text(encoding='utf-8'))
if isinstance(md, list):
    match_p.write_text(json.dumps(matches, ensure_ascii=False, indent=2), encoding='utf-8')
else:
    if 'matches' in md: md['matches']=matches
    elif 'upcoming' in md: md['upcoming']=matches
    match_p.write_text(json.dumps(md, ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE - agents.json + matches.json updated')
