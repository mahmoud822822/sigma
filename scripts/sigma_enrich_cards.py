#!/usr/bin/env python3
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sigma_standings as ss

def load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default
def main():
    data = load('data/cards_simple.json', [])
    if isinstance(data, list):
        cards, key = data, None
    else:
        key = max((k for k, v in data.items() if isinstance(v, list)),
                  key=lambda k: len(data[k]))
        cards = data[key]
    standings = load('data/standings.json', {}).get('leagues') or {}
    accuracy = load('data/sigma_accuracy.json', {})
    buckets = ((accuracy.get('archive') or {}).get('by_kind_prob_bucket') or {})
    home_badges = away_badges = 0
    missing = collections.Counter()
    sources = collections.Counter()
    for c in cards:
        league = ss.canonical_league(c.get('league_key') or c.get('league'))
        rows = standings.get(league, {}).get('teams', [])
        for side in ('home', 'away'):
            m = ss.match_team(c.get(side), rows) if rows else None
            c[side + '_rank'] = m['rank'] if m else None
            c[side + '_wins'] = m['wins'] if m else None
            c[side + '_played'] = m['played'] if m else None
            if m:
                if side == 'home':
                    home_badges += 1
                else:
                    away_badges += 1
            else:
                missing[league] += 1
        for ch in c.get('choices') or []:
            prob = ch.get('prob')
            bucket = min(90, int(prob // 10 * 10)) if isinstance(prob, (int, float)) else 'na'
            b = buckets.get('%s|%s' % (ch.get('kind'), bucket)) or {}
            n, hits, rate = b.get('n') or 0, b.get('hits') or 0, b.get('rate')
            ch['evidence_n'] = n
            ch['evidence_hits'] = hits
            ch['evidence_rate'] = rate
            if n >= 30 and rate is not None:
                ch['confidence'] = round(rate * 100, 1)
                ch['confidence_source'] = 'archive_calibrated'
                ch['evidence_label'] = 'دقة تاريخية %s%% (%s/%s)' % (round(rate * 100), hits, n)
            elif n > 0:
                ch['confidence'] = prob
                ch['confidence_source'] = 'model_probability'
                ch['evidence_label'] = 'دقة أولية %s/%s' % (hits, n)
            else:
                ch['confidence'] = prob
                ch['confidence_source'] = 'model_probability'
                ch['evidence_label'] = 'الدقة بتتجمع من النتائج الفعلية'
            sources[ch['confidence_source']] += 1
        main_choice = next((ch for ch in c.get('choices') or []
                            if ch.get('label') == c.get('bet')), None)
        if main_choice:
            c['confidence'] = main_choice.get('confidence')
            c['confidence_source'] = main_choice.get('confidence_source')
            c['evidence_label'] = main_choice.get('evidence_label')
            c['evidence_n'] = main_choice.get('evidence_n')
            c['evidence_rate'] = main_choice.get('evidence_rate')
        else:
            c['confidence'] = c.get('prob')
            c['confidence_source'] = 'model_probability'
            c['evidence_label'] = 'الدقة بتتجمع من النتائج الفعلية'
            c['evidence_n'] = 0
            c['evidence_rate'] = None
    for c in cards:
        for _prefix in ('safest', 'opportunity'):
            _choice = next((ch for ch in c.get('choices') or [] if ch.get('label') == c.get(_prefix + '_label')), None)
            if _choice:
                c[_prefix + '_confidence'] = _choice.get('confidence')
                c[_prefix + '_confidence_source'] = _choice.get('confidence_source')
                c[_prefix + '_evidence_n'] = _choice.get('evidence_n')
                c[_prefix + '_evidence_rate'] = _choice.get('evidence_rate')
    out = cards if key is None else data
    with open('data/cards_simple.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('BUILD82_ENRICH cards', len(cards),
          'home_badges', home_badges, 'away_badges', away_badges)
    print('BUILD82_MISSING_BADGES', dict(missing))
    print('BUILD82_CONFIDENCE_SOURCES', dict(sources))
    return 0
if __name__ == '__main__':
    sys.exit(main())
