import json, pathlib
d=json.loads(pathlib.Path('data/matches_december_v3.json').read_text(encoding='utf-8'))
matches=d['matches'] if isinstance(d, dict) else d
print('DECEMBER', len(matches))
# نسخة احتياطية قبل ما نبدل
pathlib.Path('data/matches.json.backup_165').write_text(pathlib.Path('data/matches.json').read_text(encoding='utf-8'), encoding='utf-8')
# الموقع بيقرأ list على طول
pathlib.Path('data/matches.json').write_text(json.dumps(matches, ensure_ascii=False, indent=2), encoding='utf-8')
print('WROTE data/matches.json', len(matches))
