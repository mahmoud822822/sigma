#!/usr/bin/env python3
import datetime, hashlib, json, pathlib, re, sys, unicodedata
try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo('Africa/Cairo')
except Exception:
    TZ = datetime.timezone(datetime.timedelta(hours=2))

ROOT = pathlib.Path(__file__).resolve().parents[1]
NOW = datetime.datetime.now(TZ)
TODAY = NOW.date()
END = TODAY + datetime.timedelta(days=30)
ARCHIVE = ROOT / 'data/daily_archive.json'
ACTIVE = [
    ('predictions.json', 'matches'),
    ('matches.json', 'matches'),
    ('data/matches.json', None),
    ('data/all_matches.json', 'matches'),
    ('data/sigma_site.json', 'matches'),
    ('data/cards_simple.json', 'cards'),
    ('data/predictions_next_year.json', 'matches'),
]

def load(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))

def save(path, data):
    tmp = pathlib.Path(str(path) + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n',
                   encoding='utf-8')
    tmp.replace(path)

def norm(value):
    value = unicodedata.normalize('NFKD', str(value or ''))
    value = value.encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '', value)

def row_key(row):
    return (str(row.get('date'))[:10], norm(row.get('home')),
            norm(row.get('away')))

def row_hash(source, row):
    raw = source + '|' + json.dumps(row, ensure_ascii=False,
                                     sort_keys=True, default=str)
    return hashlib.sha1(raw.encode('utf-8')).hexdigest()

def clean():
    archive = load(ARCHIVE, {'files': {}}) or {'files': {}}
    files = archive.setdefault('files', {})
    known = {row.get('_archive_hash') for rows in files.values()
             for row in rows if isinstance(row, dict)}
    total_old = total_new = 0
    for rel, key in ACTIVE:
        path = ROOT / rel
        if not path.exists():
            print('ROLLOVER_MISSING', rel)
            continue
        data = load(path)
        rows = data if isinstance(data, list) else data.get(key) or []
        old = [r for r in rows if isinstance(r, dict)
               and str(r.get('date'))[:10] < TODAY.isoformat()
               and r.get('date')]
        keep = [r for r in rows if r not in old]
        added = 0
        bucket = files.setdefault(rel, [])
        for row in old:
            digest = row_hash(rel, row)
            if digest in known:
                continue
            saved = dict(row)
            saved['_source_file'] = rel
            saved['_archived_at'] = NOW.isoformat(timespec='seconds')
            saved['_archive_hash'] = digest
            bucket.append(saved)
            known.add(digest)
            added += 1
        if old:
            if isinstance(data, list):
                data = keep
            else:
                data[key] = keep
                data['cleaned_at'] = NOW.isoformat(timespec='seconds')
                data['today'] = TODAY.isoformat()
                if 'count' in data:
                    data['count'] = len(keep)
            save(path, data)
        total_old += len(old)
        total_new += added
        print('ROLLOVER_CLEAN', rel, 'before', len(rows),
              'archived', len(old), 'new_in_archive', added,
              'active', len(keep))
    archive['updated_at'] = NOW.isoformat(timespec='seconds')
    archive['today'] = TODAY.isoformat()
    archive['total_rows'] = sum(len(rows) for rows in files.values())
    save(ARCHIVE, archive)
    print('ROLLOVER_CLEAN_OK', 'today', TODAY, 'old', total_old,
          'new_in_archive', total_new,
          'archive_total', archive['total_rows'])

def num(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def dashboard():
    cards = load(ROOT / 'data/cards_simple.json')['cards']
    preds = load(ROOT / 'data/predictions_next_year.json')['matches']
    cards = [r for r in cards
             if TODAY.isoformat() <= str(r.get('date'))[:10] <= END.isoformat()]
    best_cards = {}
    for row in cards:
        score = (bool(row.get('home_badge') and row.get('away_badge')),
                 len(row.get('choices') or []), row.get('safest_prob') or 0)
        old = best_cards.get(row_key(row))
        if old is None or score > old[0]:
            best_cards[row_key(row)] = (score, row)
    pred_map = {}
    for row in preds:
        pred_map.setdefault(row_key(row), row)

    rows, bad = [], []
    ordered = sorted((v[1] for v in best_cards.values()),
                     key=lambda r: (r.get('date', ''), r.get('time', ''),
                                    r.get('league_key', ''), r.get('home', '')))
    for card in ordered:
        pred = pred_map.get(row_key(card))
        probs = (pred or {}).get('probabilities') or {}
        if not pred or not all(num(probs.get(k)) for k in
                               ('home', 'draw', 'away', 'over_2_5', 'btts')):
            bad.append((card.get('date'), card.get('home'), card.get('away')))
            continue
        corner = max([x for x in card.get('choices') or []
                      if x.get('kind') == 'corners' and num(x.get('prob'))],
                     key=lambda x: x['prob'], default={})
        lam = pred.get('lambda') or {}
        elo = pred.get('elo') or {}
        rows.append({
            'id': f"{card['date']}-{norm(card.get('home'))}-{norm(card.get('away'))}",
            'date': card['date'], 'time': card.get('time') or '',
            'league': card.get('league_key') or card.get('league'),
            'leagueAr': card.get('league'),
            'home': card.get('home'), 'away': card.get('away'),
            'homeAr': card.get('home'), 'awayAr': card.get('away'),
            'homeBadge': card.get('home_badge'),
            'awayBadge': card.get('away_badge'),
            'probs': [round(probs['home'], 1), round(probs['draw'], 1),
                      round(probs['away'], 1)],
            'over25': round(probs['over_2_5'], 1),
            'btts': round(probs['btts'], 1),
            'corners': corner.get('label') or '—',
            'cornersProb': round(corner['prob'], 1) if num(corner.get('prob')) else 0,
            'score': pred.get('prediction'),
            'confidence': pred.get('confidence'),
            'expectedGoals': [lam.get('home'), lam.get('away')],
            'elo': [elo.get('home'), elo.get('away')],
            'evidenceAr': (f"الأأمن: {card.get('safest_label')} "
                           f"({card.get('safest_prob')}%)"
                           if card.get('safest_label') else ''),
            'evidenceEn': (f"Elo {elo.get('home')} vs {elo.get('away')}; "
                           f"xG {lam.get('home')} vs {lam.get('away')}; "
                           f"Over 2.5 {round(probs['over_2_5'], 1)}%."),
            'status': card.get('status') or 'scheduled',
            'safest': {'label': card.get('safest_label'),
                       'prob': card.get('safest_prob'),
                       'kind': card.get('safest_kind')},
            'opportunity': {'label': card.get('opportunity_label'),
                            'prob': card.get('opportunity_prob'),
                            'kind': card.get('opportunity_kind')},
            'source': card.get('source'),
        })
    if bad:
        print('DASHBOARD_SKIP_NO_PROBS', len(bad), bad[:10], 'rows', len(rows))
    if not rows:
        print('DASHBOARD_BAD', len(bad), bad[:10], 'rows', len(rows))
        raise SystemExit(2)
    payload = {'generated_at': NOW.isoformat(timespec='seconds'),
               'today': TODAY.isoformat(), 'window_end': END.isoformat(),
               'count': len(rows), 'signature': '🧠 Mahmoud Emad',
               'matches': rows}
    save(ROOT / 'predictions.json', payload)
    print('DASHBOARD_OK', 'count', len(rows), 'window', TODAY, END,
          'min', rows[0]['date'], 'max', rows[-1]['date'],
          'badges', sum(bool(r['homeBadge'] and r['awayBadge']) for r in rows),
          'corners_prob', sum(r['cornersProb'] > 0 for r in rows))
    print('DASHBOARD_SAMPLE', rows[0]['date'], rows[0]['home'], 'x',
          rows[0]['away'], rows[0]['probs'], rows[0]['over25'],
          rows[0]['btts'], rows[0]['corners'], rows[0]['cornersProb'])

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if mode not in ('clean', 'dashboard', 'all'):
        print('usage: sigma_daily_rollover.py clean|dashboard|all')
        raise SystemExit(2)
    if mode in ('clean', 'all'):
        clean()
    if mode in ('dashboard', 'all'):
        dashboard()
