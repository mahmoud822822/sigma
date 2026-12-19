import json
from collections import Counter
from datetime import date
from pathlib import Path

def extract(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ['matches','fixtures','results','items','data']:
            if isinstance(data.get(key), list):
                return data[key]
    return []

today = date.today().isoformat()
report = {'today': today, 'files': {}, 'issues': []}
for name in ['data/fixtures_updates.json','data/results_updates.json']:
    p = Path(name)
    if not p.exists():
        report['files'][name] = {'exists': False, 'count': 0}
        continue
    try:
        items = extract(json.loads(p.read_text(encoding='utf-8')))
    except Exception as e:
        report['files'][name] = {'exists': True, 'count': 0, 'error': str(e)[:160]}
        continue
    keys = []
    for item in items:
        if not isinstance(item, dict):
            continue
        league = str(item.get('league_key') or item.get('league') or '')
        day = str(item.get('date') or item.get('kickoff') or '')[:10]
        home = str(item.get('home') or item.get('home_team') or '')
        away = str(item.get('away') or item.get('away_team') or '')
        status = str(item.get('status') or item.get('state') or '').lower()
        keys.append((league, day, home.lower(), away.lower()))
        if not league or not day or not home or not away:
            report['issues'].append({'file': name, 'type': 'missing_fields', 'item': str(item)[:160]})
        if home and home.lower() == away.lower():
            report['issues'].append({'file': name, 'type': 'same_team', 'match': f'{day} {home} vs {away}'})
        finished = status in {'finished','ft','completed','full_time','ended'}
        if finished and day > today:
            report['issues'].append({'file': name, 'type': 'finished_future', 'match': f'{day} {home} vs {away}'})
        if name.endswith('fixtures_updates.json') and day and day < today and not finished:
            report['issues'].append({'file': name, 'type': 'stale_fixture', 'match': f'{day} {home} vs {away}'})
    duplicates = [str(k) for k, c in Counter(keys).items() if c > 1]
    report['files'][name] = {'exists': True, 'count': len(items), 'duplicates': len(duplicates)}
    for dup in duplicates[:50]:
        report['issues'].append({'file': name, 'type': 'duplicate', 'match': dup})
report['issue_count'] = len(report['issues'])
Path('data/quality_report.json').write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('VALIDATE_OK issues', report['issue_count'])
print('QUALITY', json.dumps(report['files'], ensure_ascii=False))
