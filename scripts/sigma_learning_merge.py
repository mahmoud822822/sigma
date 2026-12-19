import csv, json
from pathlib import Path
ALIAS = {'home':['team1','home_team','team_home','home_name'],'away':['team2','away_team','team_away','away_name'],'date':['match_date','day','utc_date'],'home_goals':['hg','home_score','score_home','goals_home'],'away_goals':['ag','away_score','score_away','goals_away'],'league':['competition','league_key','league_name']}
def pick(r, field):
    keys = [field] + ALIAS.get(field, []) + [k for k, v in ALIAS.items() if field in v]
    for k in keys:
        if isinstance(r, dict) and r.get(k) not in (None, ''):
            return r.get(k)
    return ''
def json_rows(path):
    p = Path(path)
    if not p.exists():
        return []
    try:
        x = json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return []
    if isinstance(x, list):
        return [r for r in x if isinstance(r, dict)]
    if isinstance(x, dict):
        out = []
        for v in x.values():
            if isinstance(v, list):
                out += [r for r in v if isinstance(r, dict)]
        return out
    return []
csv_path = Path('data/sigma_history.csv')
fields = []
rows = []
if csv_path.exists():
    with csv_path.open(encoding='utf-8', newline='') as f:
        r = csv.DictReader(f)
        fields = r.fieldnames or []
        rows = list(r)
if not fields:
    fields = ['date','league','home','away','home_goals','away_goals']
merged = {}
for r in rows:
    key = (str(pick(r,'date')), str(pick(r,'home')).lower(), str(pick(r,'away')).lower(), str(pick(r,'home_goals')), str(pick(r,'away_goals')))
    merged[key] = {k: r.get(k, '') for k in fields}
json_count = 0
for path in ['data/history.json', 'data/history_api_football.json']:
    for r in json_rows(path):
        if not pick(r,'home') or not pick(r,'away') or pick(r,'home_goals') == '' or pick(r,'away_goals') == '':
            continue
        json_count += 1
        key = (str(pick(r,'date')), str(pick(r,'home')).lower(), str(pick(r,'away')).lower(), str(pick(r,'home_goals')), str(pick(r,'away_goals')))
        if key not in merged:
            merged[key] = {k: pick(r, k) for k in fields}
out = sorted(merged.values(), key=lambda r: (str(pick(r,'date')), str(pick(r,'home')), str(pick(r,'away'))))
with Path('data/sigma_history_merged.csv').open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(out)
print('MERGE_OK csv', len(rows), 'json_valid', json_count, 'merged', len(out), 'fields', fields)
