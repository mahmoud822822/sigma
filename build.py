import csv, json
from pathlib import Path

def read(path):
    if not Path(path).exists():
        return []
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def clean(s):
    return ' '.join(str(s or '').strip().lower().split())

out = {}
order = ['data/sigma_real_verified.csv','data/sigma_super_backtest.csv','data/sigma_next_month.csv']
for path in order:
    for r in read(path):
        date = (r.get('date') or '').strip()
        league = (r.get('league') or '').strip()
        home = (r.get('home') or '').strip()
        away = (r.get('away') or '').strip()
        if not date or not home or not away:
            continue
        key = f"{date}|{clean(league)}|{clean(home)}|{clean(away)}"
        if key in out:
            continue
        hg = (r.get('hg') or '').strip()
        ag = (r.get('ag') or '').strip()
        is_finished = hg != '' and ag != ''
        out[key] = {
            'date': date, 'league': league, 'home': home, 'away': away,
            'hg': int(hg) if is_finished else None,
            'ag': int(ag) if is_finished else None,
            'status': 'finished' if is_finished else 'upcoming',
            'source': Path(path).name
        }

matches = list(out.values())
print(f"matches={len(matches)}")
if len(matches) == 0:
    raise SystemExit("STOP: matches=0 - مش هكتب ملف فاضي")
Path('data').mkdir(exist_ok=True)
with open('data/matches.json','w',encoding='utf-8') as f:
    json.dump({'matches': matches, 'total': len(matches)}, f, ensure_ascii=False)
