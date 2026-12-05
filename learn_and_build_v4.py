import json, pathlib, math, re, datetime, hashlib

HIST = pathlib.Path('data/history.json')
MATCH = pathlib.Path('data/matches.json')
RATE = pathlib.Path('data/ratings.json')
STAT = pathlib.Path('data/learning_stats.json')

# --- 1. نضف الهيستوري ---
H = json.loads(HIST.read_text(encoding='utf-8')) if HIST.exists() else []
print('BEFORE', len(H))
clean=[]; seen=set()
for h in H:
    key=(h.get('team1'),h.get('team2'),h.get('date'))
    if key in seen: continue
    seen.add(key)
    d=str(h.get('date',''))
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', d): continue
    if d > '2026-12-05': continue
    hg=h.get('home_goals'); ag=h.get('away_goals')
    if hg is None or ag is None: continue
    hc=h.get('home_corners'); ac=h.get('away_corners')
    if hg==0 and ag==0 and hc==0 and ac==0:
        continue
    clean.append(h)
HIST.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding='utf-8')
print('AFTER CLEAN', len(clean))

# --- 2. اتعلم من النضيف ---
if len(clean) < 50:
    print('STOP: history too small, not learning')
    raise SystemExit(1)
avg_home = sum(x['home_goals'] for x in clean)/len(clean)
avg_away = sum(x['away_goals'] for x in clean)/len(clean)
avg_total = (avg_home+avg_away)/2
print(f'AVG home {avg_home:.2f} away {avg_away:.2f} total {avg_total:.2f}')
if avg_total <= 0.1:
    print('STOP: avg is 0, history fake')
    raise SystemExit(1)

teams={}
for h in clean:
    for side, gf, ga in [('home',h['home_goals'],h['away_goals']),('away',h['away_goals'],h['home_goals'])]:
        name = h['team1'] if side=='home' else h['team2']
        t = teams.setdefault(name, {'played':0,'gf':0,'ga':0})
        t['played']+=1; t['gf']+=gf; t['ga']+=ga

ratings={}
for name,t in teams.items():
    p=t['played']
    if p==0: continue
    # لو لعب أقل من 5، قرب من 1.0 عشان ميبوظش التوقع
    w = p/(p+5)
    atk_raw = (t['gf']/p)/avg_home if avg_home>0 else 1.0
    def_raw = (t['ga']/p)/avg_away if avg_away>0 else 1.0
    atk = 1.0*(1-w) + atk_raw*w
    dfn = 1.0*(1-w) + def_raw*w
    ratings[name]={
        'played':p,'gf':t['gf'],'ga':t['ga'],
        'attack': round(max(0.5,min(1.8,atk)),3),
        'defense': round(max(0.5,min(1.8,dfn)),3),
    }
RATE.write_text(json.dumps(ratings, ensure_ascii=False, indent=2), encoding='utf-8')
print('TEAMS LEARNED', len(ratings))

# --- 3. ابني توقعات V4 متغيرة مش ثابتة ---
data=json.loads(MATCH.read_text(encoding='utf-8')) if MATCH.exists() else {}
matches=data.get('matches', data if isinstance(data,list) else [])
print('MATCHES BEFORE', len(matches))

def pois(k, lam):
    return math.exp(-lam)*(lam**k)/math.factorial(k)

def det_variation(s):
    # تنويع ثابت لكل ماتش من اسم الفريقين، مش عشوائي
    h=int(hashlib.md5(s.encode('utf-8')).hexdigest()[:8],16)
    return (h%100)/100.0  # 0 - 0.99

gold_count=0
for m in matches:
    if m.get('status')=='past':
        continue
    t1=m.get('team1') or m.get('home') or ''
    t2=m.get('team2') or m.get('away') or ''
    r1=ratings.get(t1, {'attack':1.0,'defense':1.0})
    r2=ratings.get(t2, {'attack':1.0,'defense':1.0})
    # لامبدا متغيرة لكل فريق
    lam_h = avg_home * r1['attack'] * r2['defense']
    lam_a = avg_away * r2['attack'] * r1['defense']
    lam_h = max(0.3, min(3.5, lam_h))
    lam_a = max(0.3, min(3.5, lam_a))
    # احتمالات 1X2 بـ Poisson 0-6
    p1=pX=p2=0.0
    best_score=(0,0); best_p=0
    for gh in range(0,7):
        for ga in range(0,7):
            p=pois(gh,lam_h)*pois(ga,lam_a)
            if gh>ga: p1+=p
            elif gh==ga: pX+=p
            else: p2+=p
            if p>best_p:
                best_p=p; best_score=(gh,ga)
    tot=p1+pX+p2
    p1/=tot; pX/=tot; p2/=tot
    over25=0.0
    for gh in range(0,7):
        for ga in range(0,7):
            if gh+ga>=3:
                over25+=pois(gh,lam_h)*pois(ga,lam_a)
    # ركنيات متغيرة: قاعدة 9.5 + قوة هجوم + تنويع من اسم الماتش
    var=det_variation(t1+t2+m.get('date',''))
    total_corners = 9.5 + (lam_h+lam_a-2.6)*0.9 + (var-0.5)*2.5
    total_corners = max(6.0, min(14.0, total_corners))
    # توزيع الركنيات حسب قوة الهجوم
    share_h = lam_h/(lam_h+lam_a) if (lam_h+lam_a)>0 else 0.5
    ch = round(total_corners*share_h)
    ca = round(total_corners-share_h*total_corners)
    ch = max(1, min(12, ch)); ca = max(1, min(12, ca))
    conf = max(p1,pX,p2)*100
    # ذهبي: ثقة عالية + توقع أهداف معقول
    is_gold = (conf >= 62 and 1.8 <= (lam_h+lam_a) <= 3.8 and best_p >= 0.10)
    if is_gold: gold_count+=1
    m['prediction']={
        'home_goals_pred': round(lam_h,2),
        'away_goals_pred': round(lam_a,2),
        'score': f"{best_score[0]}-{best_score[1]}",
        'p1': round(p1,3),
        'draw': round(pX,3),
        'p2': round(p2,3),
        'over25': round(over25,3),
        'confidence': round(conf,1),
        'home_corners_pred': ch,
        'away_corners_pred': ca,
        'total_corners_pred': ch+ca,
        'gold': is_gold,
        'lambda_home': round(lam_h,2),
        'lambda_away': round(lam_a,2),
    }
    # حافظ على الحقول القديمة اللي الواجهة بتقراها
    m['home_corners']=ch
    m['away_corners']=ca
    m['gold']=is_gold

if isinstance(data, dict):
    data['matches']=matches
else:
    data=matches
MATCH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

stats={
    'history_count': len(clean),
    'teams_learned': len(ratings),
    'avg_home': round(avg_home,2),
    'avg_away': round(avg_away,2),
    'gold_count': gold_count,
    'gold_rate': round(gold_count/len(matches)*100,1) if matches else 0,
    'updated_predictions': len([x for x in matches if x.get('status')!='past']),
    'last_learned': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
}
STAT.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE', stats)
print('GOLD', gold_count)
