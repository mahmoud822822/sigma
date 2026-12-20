import json, math, pathlib
mp = pathlib.Path('data/matches.json')
rp = pathlib.Path('data/team_ratings_2025.json')
matches = json.loads(mp.read_text(encoding='utf-8'))
if isinstance(matches, dict): matches = matches.get('matches', [])
ratings = {}
if rp.exists():
 ratings = json.loads(rp.read_text(encoding='utf-8'))
 if isinstance(ratings, dict): ratings = ratings.get('teams', ratings)
# معدل كل دوري من الفورم الحقيقي
from collections import defaultdict
leagues = defaultdict(list)
for k, v in ratings.items():
 if isinstance(v, dict) and 'league' in v: leagues[v['league']].append(v)
league_avg = {}
for lg, lst in leagues.items():
 sc = sum(x.get('scored', 0)/max(1, x.get('games', 38)) for x in lst)/len(lst)
 cc = sum(x.get('conceded', 0)/max(1, x.get('games', 38)) for x in lst)/len(lst)
 league_avg[lg] = {'sc': sc, 'cc': cc, 'home': sc*1.15, 'away': cc*0.85}
def pois(k, lam):
 return math.exp(-lam) * (lam**k) / math.factorial(k)
def find_team(name):
 return ratings.get(name) or ratings.get(name.strip()) or None
out = []
for m in matches:
 h = m.get('team1') or m.get('home') or ''
 a = m.get('team2') or m.get('away') or ''
 lg = m.get('league') or ''
 rh = find_team(h); ra = find_team(a)
 if not rh or not ra or lg not in league_avg:
  m['prediction'] = {'status': 'ABSTAIN', 'reason': 'NEED_SOURCE'}
  out.append(m); continue
 la = league_avg[lg]
 ah = (rh.get('scored', 0)/max(1, rh.get('games', 38))) / max(0.1, la['sc'])
 dh = (rh.get('conceded', 0)/max(1, rh.get('games', 38))) / max(0.1, la['cc'])
 aa = (ra.get('scored', 0)/max(1, ra.get('games', 38))) / max(0.1, la['sc'])
 da = (ra.get('conceded', 0)/max(1, ra.get('games', 38))) / max(0.1, la['cc'])
 lh = max(0.2, min(3.5, la['home'] * ah * da * 1.15))
 lw = max(0.2, min(3.5, la['away'] * aa * dh))
 p_h = p_d = p_a = p_over = p_btts = 0.0
 for i in range(0, 7):
  for j in range(0, 7):
   p = pois(i, lh) * pois(j, lw)
   if i > j: p_h += p
   elif i == j: p_d += p
   else: p_a += p
   if i + j > 2.5: p_over += p
   if i > 0 and j > 0: p_btts += p
 tot = lh + lw
 corners_total = max(7.0, min(15.0, 8.5 + tot * 1.2 + (ah + aa - 2) * 0.8))
 ch = max(2.0, corners_total * ah / max(0.1, ah + aa))
 ca = max(2.0, corners_total - ch)
 m['prediction'] = {
  'status': 'OK', 'lambda_home': round(lh, 2), 'lambda_away': round(lw, 2),
  'pred_score': f"{round(lh)}-{round(lw)}",
  'p1': round(p_h, 3), 'px': round(p_d, 3), 'p2': round(p_a, 3),
  'over25': round(p_over, 3), 'btts': round(p_btts, 3),
  'corners_home': round(ch, 1), 'corners_away': round(ca, 1),
  'corners_total': round(corners_total, 1),
  'corners_range': [int(corners_total - 1.5), int(corners_total + 1.5)]
 }
 out.append(m)
mp.write_text(json.dumps({'matches': out}, ensure_ascii=False, indent=1), encoding='utf-8')
# اطبع عينة للتنوع
ls = [x['prediction'].get('lambda_home', 0) for x in out if x['prediction'].get('status') == 'OK']
cs = [x['prediction'].get('corners_total', 0) for x in out if x['prediction'].get('status') == 'OK']
print('OK', len(ls), 'ABSTAIN', len(out)-len(ls))
if ls: print('LAMBDA_MIN', min(ls), 'LAMBDA_MAX', max(ls))
if cs: print('CORNERS_MIN', min(cs), 'CORNERS_MAX', max(cs))
for x in out[:3]:
 print(x.get('team1'), 'vs', x.get('team2'), x.get('prediction'))
