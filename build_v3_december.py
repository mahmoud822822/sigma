import json, collections, pathlib
all_m=json.loads(pathlib.Path('data/all_matches_v3.json').read_text(encoding='utf-8'))
ratings=json.loads(pathlib.Path('data/team_ratings.json').read_text(encoding='utf-8'))
# ديسمبر 2026 بس
dec=[m for m in all_m if m.get('date','').startswith('2026-12-')]
print('DECEMBER', len(dec))
print(collections.Counter([x['league'] for x in dec]))
# متوسط أهداف الدوري من الفورمة الحقيقية - لو فريق ملهوش فورمة، نرجع متوسط دوري و ABSTAIN للجولد
# نحفظ ملف ديسمبر + فورمة للواجهة
out={'matches':dec, 'ratings':ratings, 'note':'Team-specific Poisson from real form before Dec. If team has <3 matches form, use league average and GOLD=ABSTAIN'}
pathlib.Path('data/matches_december_v3.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('WROTE data/matches_december_v3.json')
# مثال: توتنهام vs فولهام بفورمة حقيقية
for t in ['Tottenham Hotspur FC','【entity-Fulham FC¦canonical_name=Fulham FC】','【entity-Liverpool FC¦canonical_name=Liverpool FC】','【entity-Sunderland AFC¦canonical_name=Sunderland AFC】']:
    print(t, ratings.get(t, 'NO_FORM'))
