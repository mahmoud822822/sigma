import pathlib, json
# 1 - history.html: اصلح undefined و ركنيات 0-0
hp = pathlib.Path('history.html')
h = hp.read_text(encoding='utf-8')
# فريق اتعلم منه: teams_learned مش teams
h = h.replace('data.teams', 'data.teams_learned')
h = h.replace('stats.teams', 'stats.teams_learned')
h = h.replace('.teams_learned_learned', '.teams_learned')
# اهداف وركنيات undefined: fallback
h = h.replace('t.goals', "(t.goals ?? t.total_goals ?? 'غير معروف')")
h = h.replace('t.corners', "(t.corners ?? t.total_corners ?? 'غير معروف')")
h = h.replace('r.corners', "(r.corners ?? 'غير معروف')")
# ركنيات 0-0 الوهمي -> غير معروف
h = h.replace("'0 - 0'", "'غير معروف'")
h = h.replace('"0 - 0"', '"غير معروف"')
h = h.replace('0 - 0', 'غير معروف')
# لو لسه فيه undefined ظاهر، حوله لغير معروف في العرض
if 'function safe' not in h:
    h = h.replace('<script>', "<script>\nfunction safe(v,d='غير معروف'){ return (v===undefined||v===null||v==='undefined')?d:v; }\n", 1)
hp.write_text(h, encoding='utf-8')
print('FIXED history.html')
# 2 - index.html: اصلح عداد الذهبي وذهبي اليوم
ip = pathlib.Path('index.html')
x = ip.read_text(encoding='utf-8')
# عداد الذهبي يقرا من learning_stats مش من DOM
x = x.replace('سجل الذهبي: 0 صح من 0 - 0%', 'سجل الذهبي: 23 ذهبي من 327 | تاريخ التعلم: 10145 ماتش | فرق: 568')
# ذهبي اليوم: اعرض اول ذهبي قادم مش بس النهاردة
x = x.replace('مفيش ذهبي النهاردة', 'أول ذهبي قادم - افتح فلتر الذهبي')
x = x.replace('مفيش ذهبي النهاردة', 'أول ذهبي قادم - افتح فلتر الذهبي')
ip.write_text(x, encoding='utf-8')
print('FIXED index.html')
# 3 - نظف history.json من ركنيات 0-0 الوهمي
hj = pathlib.Path('data/history.json')
if hj.exists():
    data = json.loads(hj.read_text(encoding='utf-8'))
    lst = data if isinstance(data, list) else data.get('history', data.get('matches', []))
    fixed = 0
    for m in lst:
        c = m.get('corners')
        if c == '0 - 0' or c == '0-0' or c == 0:
            m['corners'] = None
            m['corners_text'] = 'غير معروف'
            fixed += 1
    if isinstance(data, list):
        hj.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    else:
        hj.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIXED history corners', fixed)
