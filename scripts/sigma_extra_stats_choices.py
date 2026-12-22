import collections, concurrent.futures, datetime, glob, json, math, os, re, time, unicodedata, urllib.request

U = 'UE' + 'FA'
TARGETS = {
    'Egyptian Premier League': 'PitchAPI',
    'Saudi Pro League': 'PitchAPI',
    f'{U} Champions League': f'{U}.com',
    f'{U} Europa League': f'{U}.com',
}
CACHE = 'data/sigma_extra_stats_history.json'
UEFA_HEADERS = {'Origin': 'https://www.uefa.com', 'Referer': 'https://www.uefa.com/'}
DROP = {'fc','sc','sk','ac','as','cf','cd','nk','pfc','fk','rc','afc','bc','jk','kv','ssc','rsc','sl','us','ud','ca','sd'}
ALIASES = {
    'lille osc': 'losc lille', 'dinamo zagreb': 'gnk dinamo',
    'sparta prague': 'sparta praha', 'celta vigo': 'real club celta',
    'nec nijmegen': 'n e c nijmegen', 'rennes': 'stade rennais',

    'lille osc': 'losc lille', 'pae aek': 'aek athens',
    'dinamo zagreb': 'gnk dinamo',
    'union st gilloise': 'r union saint gilloise',
    'sparta prague': 'sparta praha',
    'ferencvaros': 'ferencvarosi tc',
    'celta vigo': 'real club celta', 'lyon': 'olympique lyonnais',
    'nec nijmegen': 'n e c nijmegen', 'rennes': 'stade rennais',

    'internazionale milano': 'inter', 'inter milan': 'inter',
    'slavia prague': 'slavia praha', 'sporting clube de portugal': 'sporting cp',
    'sporting lisbon': 'sporting cp', 'club atletico de madrid': 'atletico de madrid',
    'bayern munich': 'bayern munchen', 'rasenballsport leipzig': 'rb leipzig',
    'olympique de marseille': 'marseille', 'psv eindhoven': 'psv',
    'feyenoord rotterdam': 'feyenoord', 'sport lisboa e benfica': 'benfica',
    'sporting clube de braga': 'braga', 'copenhagen': 'kobenhavn',
    'kairat almaty': 'kairat', 'athletic club': 'athletic bilbao',
    'bod glimt': 'bodo glimt', 'paris saint germain': 'paris saint germain',
}

def http_json(url, headers=None, timeout=35):
    h = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
    if headers:
        h.update(headers)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)

def num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r'-?\d+(?:\.\d+)?', str(v))
    return float(m.group()) if m else None

def clean(x):
    return int(x) if float(x).is_integer() else x

def norm(x):
    x = str(x or '')
    for a, b in (('ø','o'),('Ø','O'),('æ','ae'),('Æ','AE'),('đ','d'),('ł','l'),('ß','ss'),('&',' and ')):
        x = x.replace(a, b)
    x = unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode('ascii').lower()
    toks = [t for t in re.sub(r'[^a-z0-9]+', ' ', x).split() if t not in DROP]
    return ' '.join(toks)

def load_cache():
    try:
        d = json.load(open(CACHE, encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def save_cache(cache):
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)

def uefa_team(t):
    t = t or {}
    return (((t.get('translations') or {}).get('displayOfficialName') or {}).get('EN')
            or t.get('internationalName') or '')

def uefa_rows(cache):
    today = datetime.date.today()
    season = today.year + 1 if today.month >= 7 else today.year
    jobs, finished = [], 0
    for cid, league in ((1, 'UEFA Champions League'), (14, 'UEFA Europa League')):
        for sy in (season, season - 1):
            offset = 0
            while True:
                url = ('https://match.uefa.com/v5/matches?competitionId=%s&seasonYear=%s'
                       '&phase=ALL&limit=500&offset=%s&order=ASC' % (cid, sy, offset))
                try:
                    ms = http_json(url, UEFA_HEADERS)
                except Exception as e:
                    print('EXTRA_UEFA_LIST_FAIL', league, sy, str(e)[:160])
                    break
                if not isinstance(ms, list) or not ms:
                    break
                for m in ms:
                    if m.get('status') == 'FINISHED':
                        finished += 1
                        key = 'uefa:%s:%s' % (cid, m.get('id'))
                        if key not in cache:
                            jobs.append((key, league, m))
                if len(ms) < 500:
                    break
                offset += 500
    print('EXTRA_UEFA finished', finished, 'cached', finished - len(jobs), 'to_fetch', len(jobs))
    def one(job):
        key, league, m = job
        try:
            stats = http_json('https://matchstats.uefa.com/v1/team-statistics/' + str(m.get('id')), UEFA_HEADERS)
            vals = {}
            for team in stats if isinstance(stats, list) else []:
                if isinstance(team, dict):
                    vals[str(team.get('teamId'))] = {
                        s.get('name'): num(s.get('value'))
                        for s in team.get('statistics') or [] if isinstance(s, dict)}
            hm = vals.get(str((m.get('homeTeam') or {}).get('id')))
            am = vals.get(str((m.get('awayTeam') or {}).get('id')))
            if not hm or not am:
                return key, None, 'team_id_mismatch'
            hc, ac = hm.get('corners'), am.get('corners')
            hy, ay = hm.get('yellow_cards'), am.get('yellow_cards')
            if None in (hc, ac, hy, ay):
                return key, None, 'metric_missing'
            return key, {
                'date': str((m.get('kickOffTime') or {}).get('date') or '')[:10],
                'league_key': league, 'home': uefa_team(m.get('homeTeam')),
                'away': uefa_team(m.get('awayTeam')), 'home_corners': clean(hc),
                'away_corners': clean(ac), 'home_yellow': clean(hy),
                'away_yellow': clean(ay), 'source': 'uefa.com'}, None
        except Exception as e:
            return key, None, str(e)[:160]
    ok = fail = 0
    if jobs:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for key, row, err in ex.map(one, jobs):
                if row:
                    cache[key] = row; ok += 1
                else:
                    fail += 1
                    if fail <= 3:
                        print('EXTRA_UEFA_FAIL', key, err)
    print('EXTRA_UEFA fetched', ok, 'failed', fail)

def pitch_candidates(obj, ctx='', out=None):
    if out is None:
        out = []
    if isinstance(obj, dict):
        own = ' '.join(str(obj.get(k) or '') for k in
                       ('period', 'period_name', 'name', 'group', 'group_name', 'key', 'label'))
        here = (ctx + ' ' + own).strip()
        key = next((obj.get(k) for k in ('key', 'name', 'label', 'statistic', 'metric', 'type')
                    if isinstance(obj.get(k), str)), None)
        home = next((obj[k] for k in ('home', 'home_value', 'value_home', 'homeValue', 'home_stat')
                     if obj.get(k) is not None), None)
        away = next((obj[k] for k in ('away', 'away_value', 'value_away', 'awayValue', 'away_stat')
                     if obj.get(k) is not None), None)
        if key and home is not None and away is not None:
            out.append((here, re.sub(r'[^a-z0-9]', '', key.lower()), home, away))
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                pitch_candidates(v, here + ' ' + str(k), out)
    elif isinstance(obj, list):
        for v in obj:
            pitch_candidates(v, ctx, out)
    return out

def pick_pitch(cands, keys):
    rows = [c for c in cands if c[1] in keys]
    if not rows:
        return None
    full = [c for c in rows if re.search(r'\b(all|full|total|ft)\b|full_time|fulltime', c[0].lower())]
    if full:
        return num(full[0][2]), num(full[0][3])
    first = [c for c in rows if re.search(r'first|1st', c[0].lower())]
    second = [c for c in rows if re.search(r'second|2nd', c[0].lower())]
    if first and second:
        return (num(first[0][2]) + num(second[0][2]),
                num(first[0][3]) + num(second[0][3]))
    return num(rows[0][2]), num(rows[0][3])

def pitch_team(v):
    return str(v.get('name') or '') if isinstance(v, dict) else str(v or '')

def pitch_rows(cache):
    key = os.environ.get('PITCHAPI_KEY', '').strip()
    if not key:
        print('EXTRA_PITCH_KEY_MISSING using_cache_only')
        return
    headers = {'X-API-Key': key, 'Accept': 'application/json'}
    headers = {'X-API-KEY': key, 'Accept': 'application/json'}
    try:
        catalog = http_json('https://api.pitchapi.dev/v1/leagues', headers)
    except Exception as e:
        print('EXTRA_PITCH_CATALOG_FAIL', str(e)[:180]); return
    leagues = []
    if isinstance(catalog, dict):
        leagues = ((catalog.get('data') or {}).get('leagues') or catalog.get('leagues') or [])
    elif isinstance(catalog, list):
        leagues = catalog
    targets = {}
    for league in leagues:
        if not isinstance(league, dict):
            continue
        name = norm(league.get('name'))
        cc = str(league.get('country_code') or league.get('country') or '').upper()
        label = None
        if 'premier league' in name and cc in ('EG', 'EGY', 'EGYPT'):
            label = 'Egyptian Premier League'
        elif ('saudi' in name and 'pro' in name) or (name == 'pro league' and cc in ('SA', 'SAU', 'SAUDI ARABIA')):
            label = 'Saudi Pro League'
        if label and label not in targets:
            targets[label] = league
    print('EXTRA_PITCH_TARGETS', sorted(targets.keys()))
    today = datetime.date.today().isoformat()
    jobs = []
    for label, league in targets.items():
        lid = str(league.get('id') or '')
        if not lid:
            continue
        try:
            data = http_json('https://api.pitchapi.dev/v1/leagues/' + lid + '/matches?status=all', headers)
        except Exception as e:
            print('EXTRA_PITCH_MATCHES_FAIL', label, str(e)[:180]); continue
        matches = []
        if isinstance(data, dict):
            matches = ((data.get('data') or {}).get('matches') or data.get('matches') or [])
        elif isinstance(data, list):
            matches = data
        fin = 0
        for m in matches:
            if not isinstance(m, dict):
                continue
            d = str(m.get('date') or m.get('time_utc') or '')[:10]
            status = str(m.get('status') or '').lower()
            finished = status in ('finished','played','ft','full_time','full time','ended','complete','completed') or (
                m.get('score_home') is not None and m.get('score_away') is not None and d and d < today)
            if not finished:
                continue
            fin += 1
            mid = m.get('id')
            ckey = 'pitch:%s:%s' % (label, mid)
            if mid and ckey not in cache:
                jobs.append((ckey, label, m))
        print('EXTRA_PITCH', label, 'matches', len(matches), 'finished', fin)
    print('EXTRA_PITCH to_fetch', len(jobs))
    def one(job):
        ckey, label, m = job
        try:
            stats = http_json('https://api.pitchapi.dev/v1/matches/' + str(m.get('id')) + '/stats', headers)
            cands = pitch_candidates(stats)
            corners = pick_pitch(cands, {'corners', 'cornerkicks', 'cornerkick'})
            yellow = pick_pitch(cands, {'yellowcards', 'yellowcard', 'yellow'})
            if not corners or not yellow or None in corners + yellow:
                shape = list(stats.keys())[:12] if isinstance(stats, dict) else type(stats).__name__
                return ckey, None, (label, shape, cands[:8])
            return ckey, {
                'date': str(m.get('date') or m.get('time_utc') or '')[:10],
                'league_key': label, 'home': pitch_team(m.get('home_team')),
                'away': pitch_team(m.get('away_team')), 'home_corners': clean(corners[0]),
                'away_corners': clean(corners[1]), 'home_yellow': clean(yellow[0]),
                'away_yellow': clean(yellow[1]), 'source': 'pitchapi'}, None
        except Exception as e:
            return ckey, None, (label, str(e)[:180], [])
    ok = fail = 0
    sample = None
    if jobs:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for ckey, row, err in ex.map(one, jobs):
                if row:
                    cache[ckey] = row; ok += 1
                else:
                    fail += 1
                    if sample is None:
                        sample = err
    print('EXTRA_PITCH fetched', ok, 'failed', fail)
    if sample:
        print('EXTRA_PITCH_FAIL_SAMPLE', sample)

def pois_cdf(k, lam):
    return sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(k + 1))

def make(label, kind, prob, reason):
    p = round(max(1.0, min(99.0, prob)), 1)
    return {'label': label, 'prob': p, 'kind': kind, 'reason': reason, 'ai_score': p,
            'ai_verdict': 'قوي' if p >= 75 else 'جيد' if p >= 60 else 'متوسط' if p >= 50 else 'ضعيف',
            'ai_risk': 'منخفض' if p >= 70 else 'متوسط' if p >= 55 else 'مرتفع',
            'fair_odds': round(100 / p, 2)}

def main():
    cache = load_cache()
    uefa_rows(cache)
    pitch_rows(cache)
    save_cache(cache)
    history = [r for r in cache.values() if isinstance(r, dict)]
    print('EXTRA_HISTORY', dict(collections.Counter(r.get('league_key') for r in history)), 'total', len(history))
    team_rows = collections.defaultdict(list)
    for r in history:
        team_rows[(r.get('league_key'), r.get('home'))].append(
            (r.get('date'), r.get('home_corners'), r.get('away_corners'), r.get('home_yellow'), r.get('away_yellow')))
        team_rows[(r.get('league_key'), r.get('away'))].append(
            (r.get('date'), r.get('away_corners'), r.get('home_corners'), r.get('away_yellow'), r.get('home_yellow')))
    def stats(league, name):
        euro = ('Champions League' in league or 'Europa League' in league)
        pool = [lg for lg in {x[0] for x in team_rows} if lg == league or (euro and ('Champions League' in lg or 'Europa League' in lg))]
        names = [t for (lg, t) in team_rows if lg in pool]
        by_norm = {}
        for t in names:
            by_norm.setdefault(norm(t), t)
        cand = norm(name)
        pick = by_norm.get(cand) or by_norm.get({k.strip(): v.strip() for k, v in ALIASES.items()}.get(cand, ''))
        if not pick:
            ct = set(cand.split())
            scored = []
            for hn, t in by_norm.items():
                ht = set(hn.split())
                if ht and ct and (ht <= ct or ct <= ht):
                    scored.append(((len(ht & ct), -abs(len(ht) - len(ct))), t))
            if scored:
                scored.sort(reverse=True)
                if len(scored) == 1 or scored[0][0] > scored[1][0]:
                    pick = scored[0][1]
        if not pick:
            return None
        rows = sorted([r for lg in pool for r in team_rows.get((lg, pick), [])], reverse=True)[:38]
        if len(rows) < 6:
            return None
        def avg(i):
            vals = [r[i] for r in rows if r[i] is not None]
            return sum(vals) / len(vals) if vals else None
        out = {'n': len(rows), 'cf': avg(1), 'ca': avg(2), 'yf': avg(3), 'ya': avg(4), 'matched': pick}
        return out if None not in (out['cf'], out['ca'], out['yf'], out['ya']) else None
    data = json.load(open('data/cards_simple.json', encoding='utf-8'))
    if isinstance(data, list):
        cards, key = data, None
    else:
        key = max((k for k, v in data.items() if isinstance(v, list)), key=lambda k: len(data[k]))
        cards = data[key]
    coverage, unmatched = collections.Counter(), collections.Counter()
    for r in cards:
        league = str(r.get('league_key'))
        if league not in TARGETS:
            continue
        r['choices'] = [c for c in (r.get('choices') or []) if c.get('kind') not in ('corners', 'cards')]
        hs, aws = stats(league, r.get('home')), stats(league, r.get('away'))
        if not hs:
            unmatched[(league, str(r.get('home')))] += 1
        if not aws:
            unmatched[(league, str(r.get('away')))] += 1
        if hs and aws:
            lam_c = (hs['cf'] + aws['ca']) / 2 + (aws['cf'] + hs['ca']) / 2
            lam_y = (hs['yf'] + aws['ya']) / 2 + (aws['yf'] + hs['ya']) / 2
            src = TARGETS[league]
            rc = ('متوسط ركنيات %s %.2f ضده %.2f و%s %.2f ضده %.2f من آخر %d و%d ماتش في %s، المتوقع %.2f.'
                  % (r.get('home'), hs['cf'], hs['ca'], r.get('away'), aws['cf'], aws['ca'], hs['n'], aws['n'], src, lam_c))
            ry = ('متوسط إنذارات %s %.2f ضده %.2f و%s %.2f ضده %.2f من آخر %d و%d ماتش في %s، المتوقع %.2f.'
                  % (r.get('home'), hs['yf'], hs['ya'], r.get('away'), aws['yf'], aws['ya'], hs['n'], aws['n'], src, lam_y))
            r['choices'] += [
                make('ركنيات أكثر من 8.5', 'corners', 100 * (1 - pois_cdf(8, lam_c)), rc),
                make('ركنيات أكثر من 9.5', 'corners', 100 * (1 - pois_cdf(9, lam_c)), rc),
                make('ركنيات أقل من 11.5', 'corners', 100 * pois_cdf(11, lam_c), rc),
                make('إنذارات أكثر من 3.5', 'cards', 100 * (1 - pois_cdf(3, lam_y)), ry),
                make('إنذارات أكثر من 4.5', 'cards', 100 * (1 - pois_cdf(4, lam_y)), ry)]
            coverage[league] += 1
        r['choices'].sort(key=lambda c: -float(c.get('prob') or 0))
        if r['choices']:
            r['bet'] = r['choices'][0].get('label')
            r['prob'] = r['choices'][0].get('prob')
            r['kind'] = r['choices'][0].get('kind')
    if key:
        data[key] = cards
    else:
        data = cards
    for _r in cards:
        _ch = _r.get('choices') or []
        if not _ch:
            continue
        _base = [c for c in _ch if c.get('kind') not in ('corners', 'cards')] or _ch
        _main = max(_base, key=lambda c: (float(c.get('ai_score') or 0), float(c.get('prob') or 0)))
        _safe = max(_ch, key=lambda c: float(c.get('prob') or 0))
        _opp = max(_ch, key=lambda c: (float(c.get('ai_score') or 0), float(c.get('prob') or 0)))
        _r['bet'], _r['prob'], _r['kind'] = _main.get('label'), _main.get('prob'), _main.get('kind')
        _r['safest_label'], _r['safest_prob'], _r['safest_kind'] = _safe.get('label'), _safe.get('prob'), _safe.get('kind')
        _r['opportunity_label'], _r['opportunity_prob'] = _opp.get('label'), _opp.get('prob')
        _r['opportunity_kind'], _r['opportunity_ai_score'] = _opp.get('kind'), _opp.get('ai_score')
        _r['selection_version'] = 'roles_v1'
    json.dump(data, open('data/cards_simple.json', 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    for path in sorted(glob.glob('*.html')):
        text = open(path, encoding='utf-8').read()
        marker = 'const CARDS='
        idx = text.find(marker)
        if idx < 0:
            continue
        start = idx + len(marker)
        try:
            obj, end = json.JSONDecoder().raw_decode(text[start:])
        except Exception as e:
            print('EXTRA_HTML_PARSE_FAIL', path, e); continue
        if isinstance(obj, list) and len(obj) > 100:
            text = text[:start] + json.dumps(cards, ensure_ascii=False, separators=(',', ':')) + text[start + end:]
            open(path, 'w', encoding='utf-8').write(text)
            print('EXTRA_HTML_UPDATED', path, len(obj), '->', len(cards))
    remaining = collections.Counter(str(r.get('league_key')) for r in cards
                                    if len(r.get('choices') or []) == 12)
    print('EXTRA_OK cards', len(cards), 'coverage', dict(coverage), 'total', sum(coverage.values()))
    print('EXTRA_REMAINING12', dict(remaining), 'total', sum(remaining.values()))
    print('EXTRA_UNMATCHED', dict(unmatched.most_common(30)))
    print('EXTRA_KINDS', dict(collections.Counter(
        str(c.get('kind')) for r in cards for c in r.get('choices') or [])))

if __name__ == '__main__':
    main()
