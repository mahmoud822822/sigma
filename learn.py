import json, pathlib, math, csv, datetime
from collections import defaultdict

BASE = pathlib.Path('.')
MJ = BASE/'data/matches.json'
HJ = BASE/'data/history.json'
RJ = BASE/'data/ratings.json'
LJ = BASE/'data/learning_stats.json'
CSV = BASE/'data/sigma_history.csv'

def load_json(p, default):
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except:
        return default

def poisson(k, lam):
    if lam <= 0:
        return 1.0 if k==0 else 0.0
    return math.exp(-lam) * (lam**k) / math.factorial(k)

def parse_score(m):
    # يقبل score زي "2-1" او home_goals / away_goals
    if m.get('home_goals') is not None and m.get('away_goals') is not None:
        return int(m['home_goals']), int(m['away_goals'])
    s = str(m.get('score') or m.get('result') or '')
    if '-' in s:
        try:
            a,b = s.replace(' ','').split('-')
            return int(a), int(b)
        except:
            return None
    return None

# 1 - اجمع القديم من matches.json
data = load_json(MJ, {})
matches = data.get('matches', data) if isinstance(data, dict) else data
history = load_json(HJ, [])
seen = {(h.get('team1'),h.get('team2'),h.get('date')) for h in history}

for m in matches:
    sc = parse_score(m)
    if m.get('status')=='past' or sc:
        if sc is None:
            continue
        key = (m.get('team1'), m.get('team2'), m.get('date'))
        if key in seen:
            continue
        seen.add(key)
        history.append({
            'date': m.get('date',''),
            'league': m.get('league',''),
            'team1': m.get('team1',''),
            'team2': m.get('team2',''),
            'home_goals': sc[0],
            'away_goals': sc[1],
            'home_corners': m.get('home_corners', 0),
            'away_corners': m.get('away_corners', 0),
            'prediction': m.get('prediction', {}),
        })

# 2 - لو عندك ملف قديم CSV زوده هنا بنفس الصيغة: date,league,home,away,home_goals,away_goals,home_corners,away_corners
if CSV.exists():
    try:
        with open(CSV, encoding='utf-8') as f:
            r = csv.DictReader(f)
            for row in r:
                try:
                    key = (row.get('home'), row.get('away'), row.get('date'))
                    if key in seen:
                        continue
                    seen.add(key)
                    history.append({
                        'date': row.get('date',''),
                        'league': row.get('league',''),
                        'team1': row.get('home',''),
                        'team2': row.get('away',''),
                        'home_goals': int(float(row.get('home_goals') or 0)),
                        'away_goals': int(float(row.get('away_goals') or 0)),
                        'home_corners': int(float(row.get('home_corners') or 0)),
                        'away_corners': int(float(row.get('away_corners') or 0)),
                        'prediction': {},
                    })
                except:
                    continue
    except:
        pass

# 3 - احفظ التاريخ
HJ.parent.mkdir(parents=True, exist_ok=True)
HJ.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding='utf-8')

# 4 - اتعلم: احسب هجوم ودفاع كل فريق
# الماتشات الأخيرة وزنها أكبر: آخر 10 ماتشات وزن 1.5، الباقي وزن 1
teams = defaultdict(list)
for h in history:
    teams[h['team1']].append(h)
    teams[h['team2']].append(h)

# متوسط الدوري العام
total_hg = sum(h['home_goals'] for h in history) if history else 0
total_ag = sum(h['away_goals'] for h in history) if history else 0
n = len(history) if history else 1
avg_home = total_hg / n if n else 1.35
avg_away = total_ag / n if n else 1.15
avg_total = (avg_home + avg_away) / 2
if avg_total <= 0.1:
    print('STOP: avg is 0, history is fake, not learning')
    raise SystemExit(1)

ratings = {}
for team, hs in teams.items():
    # رتب من الأحدث للأقدم
    hs_sorted = sorted(hs, key=lambda x: x.get('date',''), reverse=True)[:15]
    gf = 0; ga = 0; wsum = 0; corners = 0; played = 0
    for i, h in enumerate(hs_sorted):
        w = 1.5 if i < 5 else 1.0
        if h['team1'] == team:
            gf += h['home_goals'] * w; ga += h['away_goals'] * w; corners += (h.get('home_corners') or 0) * w
        else:
            gf += h['away_goals'] * w; ga += h['home_goals'] * w; corners += (h.get('away_corners') or 0) * w
        wsum += w; played += 1
    if wsum == 0:
        continue
    avg_gf = gf / wsum; avg_ga = ga / wsum
    ratings[team] = {
        'played': played,
        'attack': round(avg_gf / avg_total if avg_total>0 else 1.0, 3),
        'defense': round(avg_ga / avg_total if avg_total>0 else 1.0, 3),
        'avg_goals_for': round(avg_gf, 2),
        'avg_goals_against': round(avg_ga, 2),
        'avg_corners': round(corners / wsum if wsum else 0, 1),
    }

RJ.write_text(json.dumps(ratings, ensure_ascii=False, indent=2), encoding='utf-8')

# 5 - حدث توقعات القادم باللي اتعلمته
updated = 0
for m in matches:
    if m.get('status') == 'past':
        continue
    h_team = ratings.get(m.get('team1')); a_team = ratings.get(m.get('team2'))
    if not h_team or not a_team:
        continue
    lam_h = h_team['attack'] * a_team['defense'] * avg_home
    lam_a = a_team['attack'] * h_team['defense'] * avg_away
    # قفل الحدود عشان متضربش
    lam_h = max(0.2, min(3.5, lam_h)); lam_a = max(0.2, min(3.5, lam_a))
    # احسب 1X2 من بواسون 0-5
    p1 = px = p2 = 0
    for i in range(6):
        for j in range(6):
            p = poisson(i, lam_h) * poisson(j, lam_a)
            if i > j: p1 += p
            elif i == j: px += p
            else: p2 += p
    tot = p1+px+p2
    if tot>0:
        p1/=tot; px/=tot; p2/=tot
    # Over 2.5 و BTTS
    over25 = 1 - (poisson(0,lam_h+lam_a)+poisson(1,lam_h+lam_a)+poisson(2,lam_h+lam_a))
    btts = (1-poisson(0,lam_h)) * (1-poisson(0,lam_a))
    # ركنيات من التعلم
    corn = round(h_team['avg_corners'] + a_team['avg_corners'], 1)
    if corn < 5: corn = 9.5
    corn = max(6.0, min(14.0, corn))
    pr = m.get('prediction') or {}
    pr.update({
        'lambda_home': round(lam_h, 2),
        'lambda_away': round(lam_a, 2),
        'p1': round(p1, 3), 'px': round(px, 3), 'p2': round(p2, 3),
        'over25': round(over25, 3), 'btts': round(btts, 3),
        'corners_total': corn, 'corners_range': [round(corn-1.5,1), round(corn+1.5,1)],
        'status': 'OK', 'learned_from': h_team['played'] + a_team['played'],
    })
    # Top score تقريبي
    best = max([(poisson(i,lam_h)*poisson(j,lam_a), f"{i}-{j}") for i in range(4) for j in range(4)])
    pr['pred_score'] = best[1]
    m['prediction'] = pr
    updated += 1

# احفظ matches المحدثة + نسخة احتياطية
if isinstance(data, dict):
    data['matches'] = matches
else:
    data = {'matches': matches}
MJ.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

# 6 - احصائيات التعلم
gold_total = 0; gold_win = 0
for h in history:
    pr = h.get('prediction') or {}
    if not pr:
        continue
    # لو كان فيه ذهبي قديم، شوف هل كسب؟
    is_gold = pr.get('p1',0)>0.65 or pr.get('p2',0)>0.65 or pr.get('over25',0)>0.70
    if is_gold:
        gold_total += 1
        # اعتبر الذهبي صح لو التوقع الأساسي تحقق تقريبا: فوز الأرض لو p1 عالي وكان home_goals > away_goals
        if pr.get('p1',0)>0.65 and h['home_goals']>h['away_goals']: gold_win+=1
        elif pr.get('p2',0)>0.65 and h['away_goals']>h['home_goals']: gold_win+=1
        elif pr.get('over25',0)>0.70 and (h['home_goals']+h['away_goals'])>2.5: gold_win+=1

stats = {
    'history_count': len(history),
    'teams_count': len(ratings),
    'avg_home': round(avg_home,2),
    'avg_away': round(avg_away,2),
    'updated_predictions': updated,
    'gold_total': gold_total,
    'gold_win': gold_win,
    'gold_rate': round(gold_win/gold_total*100,1) if gold_total else 0,
    'last_learned': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
}
LJ.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
print('HISTORY', len(history))
print('TEAMS', len(ratings))
print('UPDATED', updated)
print('GOLD_RATE', stats['gold_rate'], '%')
print('DONE')
