import pathlib
p = pathlib.Path('history.html')
h = p.read_text(encoding='utf-8')
# 1 - teams_count غلط -> teams_learned الصح
h = h.replace('s.teams_count', "(s.teams_learned ?? s.teams_count ?? '؟')")
# 2 - avg_goals_for و avg_corners مش موجودين -> fallback لـ attack و غير معروف
h = h.replace('v.avg_goals_for', "(v.avg_goals_for ?? v.attack ?? 'غير معروف')")
h = h.replace('v.avg_corners', "(v.avg_corners ?? 'غير معروف')")
# 3 - الركنيات: None كان بيتحول لـ 0 بسبب ||0
old = "'+(h.home_corners||0)+' - '+(h.away_corners||0)"
new = "'+(h.home_corners==null||h.away_corners==null?'غير معروف':h.home_corners+' - '+h.away_corners)"
if old in h:
    h = h.replace(old, new)
    print('FIXED corners')
else:
    print('corners pattern NOT FOUND - check manually')
p.write_text(h, encoding='utf-8')
print('FIXED V3 DONE')
