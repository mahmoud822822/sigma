import csv, json, math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

CANDIDATES = [Path('data/sigma_history_merged.csv'), Path('data/sigma_history.csv'), Path('sigma_history.csv'), Path('data/history.csv')]
path = next((p for p in CANDIDATES if p.exists()), None)
if path is None:
    print('BACKTEST_STOP no history csv')
    raise SystemExit(0)

def pick(row, names):
    for name in names:
        if name in row and str(row[name]).strip() != '':
            return row[name]
    return None

rows = []
with path.open(encoding='utf-8-sig', newline='') as f:
    for raw in csv.DictReader(f):
        row = {str(k).strip().lower(): v for k, v in raw.items() if k}
        date = pick(row, ['date','match_date','kickoff','utcdate','day'])
        league = pick(row, ['league_key','league','competition','division']) or 'unknown'
        home = pick(row, ['home','home_team','hometeam','team_home'])
        away = pick(row, ['away','away_team','awayteam','team_away'])
        hg = pick(row, ['home_goals','homegoals','hg','fthg','score_home','home_score','goals_home'])
        ag = pick(row, ['away_goals','awaygoals','ag','ftag','score_away','away_score','goals_away'])
        if not date or not home or not away or hg is None or ag is None:
            continue
        try:
            hg = int(float(hg)); ag = int(float(ag))
        except Exception:
            continue
        rows.append((str(date)[:10], str(league), str(home).strip(), str(away).strip(), hg, ag))
rows.sort(key=lambda x: x[0])
print('BACKTEST_ROWS', len(rows))

def pmf(lam):
    out = [math.exp(-lam)]
    for k in range(1, 9):
        out.append(out[-1] * lam / k)
    return out

def probs(lh, la, rho):
    ph = pmf(lh); pa = pmf(la)
    cdf_a = []
    total = 0.0
    for value in pa:
        total += value; cdf_a.append(total)
    home = sum(ph[i] * (cdf_a[i-1] if i else 0.0) for i in range(9))
    draw = sum(ph[i] * pa[i] for i in range(9))
    away = max(0.0, 1.0 - home - draw)
    p00 = ph[0] * pa[0]; p01 = ph[0] * pa[1]
    p10 = ph[1] * pa[0]; p11 = ph[1] * pa[1]
    draw += p00 * (-lh * la * rho) + p11 * (-rho)
    away += p01 * (lh * rho)
    home += p10 * (la * rho)
    values = [max(1e-9, home), max(1e-9, draw), max(1e-9, away)]
    s = sum(values)
    return [v / s for v in values]

rhos = [0.0, -0.04, -0.08, -0.12]
metrics = {rho: {'n':0,'logloss':0.0,'brier':0.0,'rps':0.0,'correct':0} for rho in rhos}
bins = defaultdict(lambda: [0, 0.0, 0])
league_stats = defaultdict(lambda: [0, 0, 0])
team_stats = defaultdict(lambda: [0, 0, 0])

def rate(total, n, mu):
    return (total + 6 * mu) / (n + 6)

for date, league, home, away, hg, ag in rows:
    ls = league_stats[league]
    hs = team_stats[(league, home)]
    aws = team_stats[(league, away)]
    if ls[0] >= 30 and hs[0] >= 3 and aws[0] >= 3:
        mu_h = ls[1] / ls[0]; mu_a = ls[2] / ls[0]
        lh = rate(hs[1], hs[0], mu_h) * rate(aws[2], aws[0], mu_h) / max(mu_h, 0.05)
        la = rate(aws[1], aws[0], mu_a) * rate(hs[2], hs[0], mu_a) / max(mu_a, 0.05)
        lh = max(0.05, min(4.2, lh)); la = max(0.05, min(4.2, la))
        outcome = 0 if hg > ag else 1 if hg == ag else 2
        for rho in rhos:
            p = probs(lh, la, rho)
            m = metrics[rho]
            m['n'] += 1
            m['logloss'] += -math.log(max(p[outcome], 1e-12))
            m['brier'] += sum((p[i] - (1 if i == outcome else 0)) ** 2 for i in range(3))
            cp = 0.0; co = 0.0; rps = 0.0
            for i in range(2):
                cp += p[i]; co += 1 if i == outcome else 0
                rps += (cp - co) ** 2
            m['rps'] += rps / 2
            m['correct'] += 1 if max(range(3), key=lambda i: p[i]) == outcome else 0
            if rho == -0.04:
                for i in range(3):
                    b = min(9, int(p[i] * 10))
                    bins[b][0] += 1; bins[b][1] += p[i]
                    bins[b][2] += 1 if i == outcome else 0
    ls[0] += 1; ls[1] += hg; ls[2] += ag
    hs[0] += 1; hs[1] += hg; hs[2] += ag
    aws[0] += 1; aws[1] += ag; aws[2] += hg

summary = {}
for rho, m in metrics.items():
    n = m['n'] or 1
    summary[str(rho)] = {
        'n': m['n'],
        'logloss': round(m['logloss'] / n, 5),
        'brier': round(m['brier'] / n, 5),
        'rps': round(m['rps'] / n, 5),
        'accuracy': round(m['correct'] / n * 100, 2),
    }
best_rho = min(rhos, key=lambda rho: summary[str(rho)]['logloss']) if rows else -0.04
calibration = []
for b in sorted(bins):
    n, total_p, hits = bins[b]
    if n:
        calibration.append({'bin': f'{b*10}-{b*10+10}', 'n': n,
                            'predicted': round(total_p / n * 100, 2),
                            'actual': round(hits / n * 100, 2)})
learning = {
    'generated_at': datetime.now(timezone.utc).isoformat(),
    'source': str(path),
    'history_rows': len(rows),
    'best_rho': best_rho,
    'variants': summary,
    'calibration_rho_-0.04': calibration,
}
Path('data/sigma_learning.json').write_text(
    json.dumps(learning, ensure_ascii=False, indent=2), encoding='utf-8')
print('BACKTEST_OK evaluated', summary[str(best_rho)]['n'], 'best_rho', best_rho)
print('METRICS', json.dumps(summary, ensure_ascii=False))
