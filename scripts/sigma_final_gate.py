import collections, datetime, json, os, re, unicodedata
try:
    from zoneinfo import ZoneInfo
    CAIRO = ZoneInfo('Africa/Cairo')
except Exception:
    CAIRO = datetime.timezone(datetime.timedelta(hours=2))
today_dt = datetime.datetime.now(CAIRO).date()
today = today_dt.isoformat()
yesterday = (today_dt - datetime.timedelta(days=1)).isoformat()
path = 'data/cards_simple.json'
d = json.load(open(path, encoding='utf-8'))
if isinstance(d, list):
    cards, key = d, None
else:
    key = max((k for k, v in d.items() if isinstance(v, list)), key=lambda k: len(d[k]))
    cards = d[key]
before = len(cards)
mapped = 0
for r in cards:
    lk = str(r.get('league_key') or '')
    if 'سعود' in lk or 'روشن' in lk:
        if lk != 'Saudi Pro League':
            r['league_key'] = 'Saudi Pro League'; mapped += 1
kept, dropped = [], []
for r in cards:
    (dropped if str(r.get('date'))[:10] < today else kept).append(r)
def norm(x):
    x = unicodedata.normalize('NFKD', str(x or '').replace('ı','i')).encode('ascii','ignore').decode().lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', x)).strip()
seen, final, dup = set(), [], 0
for r in kept:
    k = (str(r.get('date'))[:10], norm(r.get('home')), norm(r.get('away')))
    if k in seen:
        dup += 1; continue
    seen.add(k); final.append(r)
if key is None:
    out = final
else:
    d[key] = final; out = d
with open(path, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print('GATE today_cairo', today, 'before', before, 'after', len(final),
      'mapped_saudi', mapped, 'dropped_old', len(dropped), 'dropped_dup', dup)
for r in dropped:
    print('GATE_DROPPED_OLD', r.get('date'), r.get('league_key'), r.get('home'), 'vs', r.get('away'))
print('GATE leagues', dict(collections.Counter(str(r.get('league_key')) for r in final).most_common()))
html_path = 'sigma_cards.html'
if os.path.exists(html_path):
    html = open(html_path, encoding='utf-8').read()
    marker = None
    for cand in ['const CARDS = ', 'const CARDS=', 'let CARDS = ', 'var CARDS = ']:
        if cand in html:
            marker = cand; break
    if marker is None:
        print('GATE_HTML_MARKER_MISSING')
        raise SystemExit(6)
    bracket = html.find('[', html.index(marker))
    old_embedded, end = json.JSONDecoder().raw_decode(html, bracket)
    dumped = json.dumps(final, ensure_ascii=False).replace('</', '<\\/')
    new_html = html[:bracket] + dumped + html[end:]
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(new_html)
    print('GATE_HTML embedded_before', len(old_embedded), 'embedded_after', len(final),
          'yesterday_count', new_html.count(yesterday), 'corners_count', new_html.count('corners'))
