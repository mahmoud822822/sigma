#!/usr/bin/env python3
import collections, csv, datetime, glob, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sigma_standings as ss

CARDS = 'data/cards_simple.json'
ARCHIVE = 'data/prediction_archive_v2.json'
ACCURACY = 'data/sigma_accuracy.json'
STANDINGS = 'data/standings.json'
RESULTS = 'data/results_updates.json'
EXTRA = 'data/sigma_extra_stats_history.json'
STATS_CSV = 'data/sigma_stats_history.csv'


def match_rows(obj):
    if isinstance(obj, dict):
        vals = [v for v in obj.values() if isinstance(v, dict)]
        if vals and all('date' in v and ('home' in v or 'team1' in v) for v in vals[:20]):
            return vals
    return ss.rows_of(obj)

def as_num(v):
    try:
        f = float(v)
    except Exception:
        return None
    return int(f) if f.is_integer() else f
LEGACY = 'data/sigma_prediction_log.json'

def load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default
def first(row, names):
    for n in names:
        if row.get(n) is not None:
            return row.get(n)
    return None
def spec_for(choice, home, away):
    kind = choice.get('kind')
    label = str(choice.get('label') or '')
    nums = re.findall(r'[+-]?\d+(?:\.\d+)?', label)
    side = 'home' if home and home in label else 'away' if away and away in label else None
    over = ('أكثر' in label) or ('فوق' in label)
    under = ('أقل' in label) or ('تحت' in label)
    if kind in ('win', 'dc', 'clean_sheet') and side:
        return {'market': kind, 'side': side}
    if kind == 'handicap' and side and nums:
        return {'market': kind, 'side': side, 'line': float(nums[-1])}
    if kind in ('goals', 'corners', 'cards') and nums and (over or under):
        return {'market': kind, 'line': float(nums[-1]),
                'direction': 'over' if over else 'under'}
    if kind == 'team_goals' and side:
        threshold = 2 if 'هدفين' in label else 1 if 'هدف' in label else None
        if threshold:
            return {'market': kind, 'side': side, 'threshold': threshold}
    if kind == 'btts':
        yes = not any(w in label for w in ('لا ', 'ليس', 'واحد', 'عدم'))
        return {'market': kind, 'yes': yes}
    if kind == 'parity':
        if 'زوجي' in label:
            return {'market': kind, 'even': True}
        if 'فردي' in label:
            return {'market': kind, 'even': False}
    return None
def settle(spec, hg, ag, hc, ac, hy, ay):
    if not spec or hg is None or ag is None:
        return None
    market, side = spec['market'], spec.get('side')
    sg = hg if side == 'home' else ag
    og = ag if side == 'home' else hg
    if market == 'win':
        return sg > og
    if market == 'dc':
        return sg >= og
    if market == 'clean_sheet':
        return og == 0
    if market == 'handicap':
        value = (sg - og) + spec['line']
        return 'void' if value == 0 else value > 0
    if market == 'team_goals':
        return sg >= spec['threshold']
    if market == 'btts':
        return (hg > 0 and ag > 0) == spec['yes']
    if market == 'parity':
        return ((hg + ag) % 2 == 0) == spec['even']
    total = {'goals': hg + ag,
             'corners': None if hc is None or ac is None else hc + ac,
             'cards': None if hy is None or ay is None else hy + ay}.get(market)
    if total is None:
        return None
    return total > spec['line'] if spec['direction'] == 'over' else total < spec['line']
def wilson(hits, n):
    if not n:
        return [None, None]
    z, p = 1.96, hits / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0, centre - half), 4), round(min(1, centre + half), 4)]
def bucket_add(store, key, hit, prob=None):
    b = store.setdefault(str(key), {'n': 0, 'hits': 0, 'void': 0, 'prob_sum': 0.0})
    if hit == 'void':
        b['void'] += 1
    elif hit is not None:
        b['n'] += 1
        b['hits'] += 1 if hit else 0
        if prob is not None:
            b['prob_sum'] += prob
def finish_buckets(store):
    out = {}
    for k, b in sorted(store.items()):
        n, hits = b['n'], b['hits']
        out[k] = {'n': n, 'hits': hits, 'void': b['void'],
                  'rate': round(hits / n, 4) if n else None,
                  'wilson95': wilson(hits, n),
                  'avg_prob': round(b['prob_sum'] / n, 4) if n else None, 'brier': round(b['brier_sum'] / b.get('brier_n', n), 4) if b.get('brier_n', n) and 'brier_sum' in b else None}
    return out


def collect_legacy(obj, out):
    if isinstance(obj, dict):
        if {'hit', 'p1', 'conf'} <= set(obj):
            out.append(obj)
        else:
            for v in obj.values():
                collect_legacy(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_legacy(v, out)
def find_legacy():
    for path in sorted(glob.glob('data/*.json') + glob.glob('data_backup_*/sigma_prediction_log.json') + glob.glob('sigma_prediction_log.json')):
        if os.path.basename(path) in ('prediction_archive_v2.json',
                                      'sigma_accuracy.json',
                                      'cards_simple.json'):
            continue
        rows = []
        collect_legacy(load(path, []), rows)
        if rows and isinstance(rows[0], dict) and \
                {'hit', 'p1', 'conf'} <= set(rows[0]):
            print('BUILD79_LEGACY_PATH', path, 'rows', len(rows))
            return rows
    print('BUILD79_LEGACY_PATH NOT_FOUND')
    return []
def _stats_name_funcs():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'sigma_stats_choices.py')
    lines = open(path, encoding='utf-8').read().splitlines()
    cut = next(i for i, line in enumerate(lines)
               if line.startswith('def parse_date'))
    ns = {}
    exec('\n'.join(lines[:cut]), ns)
    return ns['canon'], ns['norm']

def _token_subset(a, b):
    ta, tb = set(a.split()), set(b.split())
    return bool(ta and tb and (ta <= tb or tb <= ta))

def load_stats_csv():
    canon, _norm = _stats_name_funcs()
    exact, by_day = {}, collections.defaultdict(list)
    try:
        rows = list(csv.DictReader(
            open(STATS_CSV, encoding='utf-8', newline='')))
    except Exception:
        return canon, exact, by_day
    for row in rows:
        home, away = row.get('home'), row.get('away')
        if not row.get('date') or not home or not away:
            continue
        item = {
            'home_corners': as_num(first(row, ('home_corners', 'hc', 'HC', 'corners_home'))),
            'away_corners': as_num(first(row, ('away_corners', 'ac', 'AC', 'corners_away'))),
            'home_yellow': as_num(first(row, ('home_yellow', 'hy', 'HY', 'yellow_home'))),
            'away_yellow': as_num(first(row, ('away_yellow', 'ay', 'AY', 'yellow_away'))),
            '_home_canon': canon(home),
            '_away_canon': canon(away),
        }
        league = row.get('league_key') or row.get('league')
        key = '|'.join([str(row.get('date')), str(league),
                        item['_home_canon'], item['_away_canon']])
        exact[key] = item
        by_day[(str(row.get('date')), str(league))].append(item)
    return canon, exact, by_day

def stats_csv_lookup(canon, exact, by_day, snap):
    league = snap.get('league_key')
    home_c, away_c = canon(snap.get('home')), canon(snap.get('away'))
    key = '|'.join([str(snap.get('date')), str(league), home_c, away_c])
    if key in exact:
        return exact[key], 'football_data_csv'
    cands = [r for r in by_day.get((str(snap.get('date')), str(league)), [])
             if _token_subset(home_c, r['_home_canon'])
             and _token_subset(away_c, r['_away_canon'])]
    if len(cands) == 1:
        return cands[0], 'football_data_csv_subset'
    return None, None

def main():
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        model = subprocess.check_output(
            ['git', 'rev-parse', '--short', 'HEAD'], text=True).strip()
    except Exception:
        model = 'unknown'
    cards = ss.rows_of(load(CARDS, []))
    standings = load(STANDINGS, {}).get('leagues') or {}
    archive = load(ARCHIVE, {'version': 2, 'snapshots': []})
    snapshots = {}
    for s in archive.get('snapshots') or []:
        fk = '|'.join([str(s.get('date')), str(s.get('league_key')),
                       ss.canon(s.get('home')), ss.canon(s.get('away'))])
        old = snapshots.get(fk)
        if old is None or str(s.get('captured_at') or '') < str(old.get('captured_at') or ''):
            s = dict(s)
            s['key'] = fk
            snapshots[fk] = s
    new_count = 0
    for r in cards:
        league = ss.canonical_league(r.get('league_key') or r.get('league')) \
            or r.get('league_key') or r.get('league')
        home, away = r.get('home'), r.get('away')
        key = '|'.join([str(r.get('date')), str(league),
                        ss.canon(home), ss.canon(away)])
        if key in snapshots:
            old_snap = snapshots[key]
            if not old_snap.get('main_label'):
                old_snap['main_label'] = r.get('bet')
                old_snap['main_prob'] = r.get('prob')
                old_snap['main_kind'] = r.get('kind')
            continue
        rows = standings.get(league, {}).get('teams', [])
        def standing(team):
            m = ss.match_team(team, rows) if rows else None
            return ({'rank': m['rank'], 'wins': m['wins'],
                     'played': m['played'], 'points': m['points']}
                    if m else None)
        choices = []
        for c in r.get('choices') or []:
            choices.append({
                'kind': c.get('kind'), 'label': c.get('label'),
                'prob': c.get('prob', c.get('p')),
                'ai_score': c.get('ai_score'),
                'spec': spec_for(c, home, away),
            })
        snapshots[key] = {
            'key': key, 'captured_at': now, 'model': model,
            'date': r.get('date'), 'time': r.get('time'),
            'league_key': league, 'home': home, 'away': away,
            'source': r.get('source'), 'status': r.get('status'),
            'cls': r.get('cls'), 'risk': r.get('risk'),
            'main_label': r.get('bet'), 'main_prob': r.get('prob'), 'main_kind': r.get('kind'),
            'safest_label': r.get('safest_label'), 'safest_prob': r.get('safest_prob'), 'safest_kind': r.get('safest_kind'),
            'opportunity_label': r.get('opportunity_label'), 'opportunity_prob': r.get('opportunity_prob'), 'opportunity_kind': r.get('opportunity_kind'),
            'opportunity_ai_score': r.get('opportunity_ai_score'), 'selection_version': r.get('selection_version'),
            'home_standing': standing(home),
            'away_standing': standing(away),
            'choices': choices, 'settlement': None,
        }
        new_count += 1
    fixture_groups = {}
    for snap in snapshots.values():
        fk = '|'.join([str(snap.get('date')), str(snap.get('league_key')),
                       ss.canon(snap.get('home')), ss.canon(snap.get('away'))])
        fixture_groups.setdefault(fk, []).append(snap)
    if len(fixture_groups) < len(snapshots):
        deduped = {}
        for group in fixture_groups.values():
            labelled = [s for s in group if s.get('main_label')] or group
            chosen = min(labelled,
                         key=lambda s: str(s.get('captured_at') or '9999'))
            deduped[chosen['key']] = chosen
        print('SIGMA_ARCHIVE_DEDUPE dropped', len(snapshots) - len(deduped))
        snapshots = deduped
    for snap in snapshots.values():
        if not snap.get('selection_version') and not snap.get('settlement'):
            old_choices = snap.get('choices') or []
            if old_choices:
                safest = max(old_choices, key=lambda c: float(c.get('prob') or 0))
                opportunity = max(old_choices, key=lambda c: (float(c.get('ai_score') or 0), float(c.get('prob') or 0)))
                snap['safest_label'] = safest.get('label')
                snap['safest_prob'] = safest.get('prob')
                snap['safest_kind'] = safest.get('kind')
                snap['opportunity_label'] = opportunity.get('label')
                snap['opportunity_prob'] = opportunity.get('prob')
                snap['opportunity_kind'] = opportunity.get('kind')
                snap['opportunity_ai_score'] = opportunity.get('ai_score')
                snap['selection_version'] = 'pre_roles_v1'
    results = {}
    for r in match_rows(load(RESULTS, [])):
        home = r.get('home') or r.get('team1')
        away = r.get('away') or r.get('team2')
        if not r.get('date') or not home or not away:
            continue
        k = '|'.join([str(r.get('date')), ss.canon(home), ss.canon(away)])
        results[k] = r
    extra = {}
    for r in match_rows(load(EXTRA, [])):
        home = r.get('home') or r.get('team1')
        away = r.get('away') or r.get('team2')
        if not r.get('date') or not home or not away:
            continue
        k = '|'.join([str(r.get('date')), ss.canon(home), ss.canon(away)])
        extra[k] = r
    stats_canon, stats_exact, stats_by_day = load_stats_csv()
    settled_matches = 0
    by_kind, by_league, by_bucket, by_kind_bucket = {}, {}, {}, {}
    main_bucket = {}
    role_by_kind, role_by_league, role_by_prob_bucket = {}, {}, {}
    role_by_selection_version, role_by_model = {}, {}
    unknown_specs = []
    for s in snapshots.values():
        for c in s['choices']:
            if not c.get('spec'):
                unknown_specs.append((c.get('kind'), c.get('label')))
        k = '|'.join([str(s['date']), ss.canon(s['home']), ss.canon(s['away'])])
        r, e = results.get(k), extra.get(k)
        stats_source = 'extra' if e else None
        if not e:
            e, stats_source = stats_csv_lookup(
                stats_canon, stats_exact, stats_by_day, s)
        hg = as_num(first(r or {}, ('home_goals', 'hg', 'home_score'))) if r else None
        ag = as_num(first(r or {}, ('away_goals', 'ag', 'away_score'))) if r else None
        if r and hg is not None and ag is not None and r.get('verified') is not False and r.get('source'):
            hc = as_num(first(e or {}, ('home_corners', 'hc')))
            ac = as_num(first(e or {}, ('away_corners', 'ac')))
            hy = as_num(first(e or {}, ('home_yellow', 'hy')))
            ay = as_num(first(e or {}, ('away_yellow', 'ay')))
            hits = [settle(c.get('spec'), hg, ag, hc, ac, hy, ay)
                    for c in s['choices']]
            s['settlement'] = {
                'settled_at': now,
                'result': {'home_goals': hg, 'away_goals': ag,
                           'home_corners': hc, 'away_corners': ac,
                           'home_yellow': hy, 'away_yellow': ay},
                'hits': hits, 'stats_source': stats_source,
            }
            settled_matches += 1
            for c, hit in zip(s['choices'], hits):
                prob = c.get('prob')
                prob = prob / 100 if isinstance(prob, (int, float)) and prob > 1 else prob
                bucket = min(90, int(prob * 100 // 10 * 10)) if isinstance(prob, (int, float)) else 'na'
                for _store, _key in ((by_kind, c.get('kind')), (by_league, s['league_key']), (by_bucket, bucket), (by_kind_bucket, '%s|%s' % (c.get('kind'), bucket))):
                    bucket_add(_store, _key, hit, prob)
                    if hit in (True, False) and isinstance(prob, (int, float)):
                        _bb = _store.get(_key) or _store.get(str(_key))
                        if isinstance(_bb, dict):
                            _bb['brier_sum'] = _bb.get('brier_sum', 0.0) + (prob - (1 if hit else 0)) ** 2
                            _bb['brier_n'] = _bb.get('brier_n', 0) + 1
                if s.get('main_label') and c.get('label') == s['main_label']:
                    bucket_add(main_bucket, 'main', hit, prob)
                    if hit in (True, False) and isinstance(prob, (int, float)):
                        _bb = main_bucket.get('main')
                        if isinstance(_bb, dict):
                            _bb['brier_sum'] = _bb.get('brier_sum', 0.0) + (prob - (1 if hit else 0)) ** 2
                            _bb['brier_n'] = _bb.get('brier_n', 0) + 1
                _choices = s.get('choices') or []
                _base = [x for x in _choices if x.get('kind') not in ('corners', 'cards')]
                if _choices:
                    _main_label = s.get('main_label') if s.get('selection_version') == 'roles_v1' else None
                    if not _main_label:
                        _main_label = max(_base or _choices, key=lambda x: (float(x.get('ai_score') or 0), float(x.get('prob') or 0))).get('label')
                    _safest_label = s.get('safest_label') or max(_choices, key=lambda x: float(x.get('prob') or 0)).get('label')
                    _opp_label = s.get('opportunity_label') or max(_choices, key=lambda x: (float(x.get('ai_score') or 0), float(x.get('prob') or 0))).get('label')
                    _roles = [('main_roles_v1', _main_label), ('safest', _safest_label), ('opportunity', _opp_label)]
                    if _opp_label != _main_label:
                        _roles += [('opportunity_diff', _opp_label), ('main_on_opportunity_diff', _main_label)]
                    if _safest_label != _main_label:
                        _roles += [('safest_diff', _safest_label), ('main_on_safest_diff', _main_label)]
                    for _name, _label in _roles:
                        if _label and c.get('label') == _label:
                            bucket_add(main_bucket, _name, hit, prob)
                            for _store, _key in (
                                    (role_by_kind, '%s|%s' % (_name, c.get('kind'))),
                                    (role_by_league, '%s|%s' % (_name, s.get('league_key'))),
                                    (role_by_prob_bucket, '%s|%s' % (_name, bucket)),
                                    (role_by_selection_version, '%s|%s' % (_name, s.get('selection_version'))),
                                    (role_by_model, '%s|%s' % (_name, s.get('model')))):
                                bucket_add(_store, _key, hit, prob)
                                if hit in (True, False) and isinstance(prob, (int, float)):
                                    _bb = _store.get(_key)
                                    if isinstance(_bb, dict):
                                        _bb['brier_sum'] = _bb.get('brier_sum', 0.0) + (prob - (1 if hit else 0)) ** 2
                                        _bb['brier_n'] = _bb.get('brier_n', 0) + 1
                            if hit in (True, False) and isinstance(prob, (int, float)):
                                _b = main_bucket.get(_name)
                                if isinstance(_b, dict):
                                    _b['brier_sum'] = _b.get('brier_sum', 0.0) + (prob - (1 if hit else 0)) ** 2
                                    _b['brier_n'] = _b.get('brier_n', 0) + 1
    legacy_rows = find_legacy()
    legacy = {'n': len(legacy_rows)}
    if legacy_rows:
        hits = [r for r in legacy_rows if r.get('hit') is True]
        legacy['hits'] = len(hits)
        legacy['rate'] = round(len(hits) / len(legacy_rows), 4)
        _settled_legacy_rows = [r for r in legacy_rows if r.get('hit') in (True, False)]
        for field in ('league', 'grade', 'quality', 'golden'):
            store = {}
            for r in _settled_legacy_rows:
                _prob = float(r.get('conf')) / 100 if isinstance(r.get('conf'), (int, float)) else None
                bucket_add(store, r.get(field), r.get('hit') is True, _prob)
                if _prob is not None:
                    _bb = store.get(r.get(field)) or store.get(str(r.get(field)))
                    if isinstance(_bb, dict):
                        _bb['brier_sum'] = _bb.get('brier_sum', 0.0) + (_prob - (1 if r.get('hit') else 0)) ** 2
                        _bb['brier_n'] = _bb.get('brier_n', 0) + 1
            legacy['by_' + field] = finish_buckets(store)
        conf_store, brier, brier_n = {}, 0.0, 0
        for r in legacy_rows:
            conf = r.get('conf')
            if isinstance(conf, (int, float)):
                c = conf / 100 if conf > 1 else conf
                bucket_add(conf_store, min(90, int(c * 100 // 10 * 10)),
                           r.get('hit') is True, c)
            m = re.search(r'(\d+)\s*[-:]\s*(\d+)', str(r.get('result') or ''))
            if m and all(isinstance(r.get(x), (int, float)) for x in ('p1', 'pX', 'p2')):
                hg, ag = int(m.group(1)), int(m.group(2))
                y = [1, 0, 0] if hg > ag else [0, 1, 0] if hg == ag else [0, 0, 1]
                ps = [r[x] / 100 if r[x] > 1 else r[x] for x in ('p1', 'pX', 'p2')]
                brier += sum((p - t) ** 2 for p, t in zip(ps, y))
                brier_n += 1
        legacy['by_conf_bucket'] = finish_buckets(conf_store)
        legacy['brier_1x2'] = round(brier / brier_n, 4) if brier_n else None
        legacy['brier_n'] = brier_n
    if not legacy.get('n'):
        old_legacy = (load(ACCURACY, {}).get('legacy_prediction_log') or {})
        if old_legacy.get('n'):
            legacy = old_legacy
    settled_by_match = {}
    for r in legacy_rows:
        if r.get('hit') in (True, False):
            settled_by_match[(r.get('date'), r.get('home'), r.get('away'))] = r
    settled_legacy = list(settled_by_match.values())
    if settled_legacy:
        def legacy_p_pick(r):
            p = r.get('p1') if str(r.get('pick')) == '1' else r.get('p2')
            return p / 100 if isinstance(p, (int, float)) and p > 1 else p
        pairs = [(legacy_p_pick(r), 1 if r['hit'] else 0)
                 for r in settled_legacy if legacy_p_pick(r) is not None]
        legacy.update({
            'scope': 'legacy_1x2_pick_only',
            'n_total': len(legacy_rows),
            'n': len(settled_legacy),
            'n_settled': len(settled_legacy),
            'n_unsettled': len(legacy_rows) - len(settled_legacy),
            'hits': sum(1 for r in settled_legacy if r['hit']),
            'rate': round(sum(1 for r in settled_legacy if r['hit']) / len(settled_legacy), 4),
            'date_min': min(r.get('date') for r in settled_legacy),
            'date_max': max(r.get('date') for r in settled_legacy),
            'avg_p_pick': round(sum(p for p, y in pairs) / len(pairs), 4),
            'brier_pick': round(sum((p - y) ** 2 for p, y in pairs) / len(pairs), 4),
            'logloss_pick': round(-sum(y * math.log(max(p, 1e-9)) +
                                       (1 - y) * math.log(max(1 - p, 1e-9))
                                       for p, y in pairs) / len(pairs), 4),
        })
        for field, name in (('grade', 'by_grade'), ('pick', 'by_pick')):
            store = {}
            for r in settled_legacy:
                bucket_add(store, r.get(field), r['hit'], (r.get('conf') or 0) / 100)
            legacy[name] = finish_buckets(store)
        conf_store = {}
        for r in settled_legacy:
            bucket_add(conf_store, int((r.get('conf') or 0) // 10 * 10),
                       r['hit'], (r.get('conf') or 0) / 100)
        legacy['by_conf_bucket'] = finish_buckets(conf_store)
        legacy['calibration_error_conf_bucket'] = round(
            sum(v['n'] * abs(v['avg_prob'] - v['rate'])
                for v in legacy['by_conf_bucket'].values()) / len(settled_legacy), 4)
    archive_out = {'version': 2, 'updated_at': now,
                   'snapshots': sorted(snapshots.values(),
                                       key=lambda s: (str(s['date']), s['key']))}
    with open(ARCHIVE, 'w', encoding='utf-8') as f:
        json.dump(archive_out, f, ensure_ascii=False, separators=(',', ':'))
    accuracy = {
        'generated_at': now, 'model': model,
        'archive': {
            'snapshots': len(snapshots), 'new': new_count,
            'settled_matches': settled_matches,
            'unknown_specs': len(unknown_specs),
            'by_kind': finish_buckets(by_kind),
            'by_league': finish_buckets(by_league),
            'by_prob_bucket': finish_buckets(by_bucket),
            'by_kind_prob_bucket': finish_buckets(by_kind_bucket),
            'main': finish_buckets(main_bucket),
            'roles_by_kind': finish_buckets(role_by_kind),
            'roles_by_league': finish_buckets(role_by_league),
            'roles_by_prob_bucket': finish_buckets(role_by_prob_bucket),
            'roles_by_selection_version': finish_buckets(role_by_selection_version),
            'roles_by_model': finish_buckets(role_by_model),
            'confidence_policy': {'source': 'archive_by_kind_prob_bucket', 'min_evidence_n': 30, 'prior_strength': 30, 'fallback': 'model_probability'},
        },
        'legacy_prediction_log': legacy,
    }
    with open(ACCURACY, 'w', encoding='utf-8') as f:
        json.dump(accuracy, f, ensure_ascii=False, indent=1)
    print('BUILD78_SNAPSHOTS', len(snapshots), 'new', new_count,
          'settled_matches', settled_matches)
    print('BUILD78_UNKNOWN_SPECS', len(unknown_specs), unknown_specs[:10])
    print('BUILD78_ARCHIVE_BY_KIND', json.dumps(accuracy['archive']['by_kind'], ensure_ascii=False))
    print('BUILD78_LEGACY', legacy.get('n'), legacy.get('hits'), legacy.get('rate'),
          'brier', legacy.get('brier_1x2'), legacy.get('brier_n'))
    print('BUILD78_LEGACY_BY_GRADE', json.dumps(legacy.get('by_grade'), ensure_ascii=False))
    print('BUILD78_LEGACY_BY_CONF', json.dumps(legacy.get('by_conf_bucket'), ensure_ascii=False))
    print('BUILD78_DONE')
    return 0
if __name__ == '__main__':
    sys.exit(main())
