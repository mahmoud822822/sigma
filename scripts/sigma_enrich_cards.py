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
            c[side + '_badge'] = m.get('badge') if m else None
            if m and m.get('badge'):
                if side == 'home':
                    home_badges += 1
                else:
                    away_badges += 1
            elif not m:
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
    _b153_rc = main()
    # BUILD153 final calibration after extra choices
    import json as _b153_json
    _b153_path = 'data/cards_simple.json'
    _b153_raw = open(_b153_path, encoding='utf-8').read()
    _b153_data = _b153_json.loads(_b153_raw)
    if isinstance(_b153_data, list):
        _b153_cards = _b153_data
    else:
        _b153_key = max((k for k, v in _b153_data.items() if isinstance(v, list)),
                        key=lambda k: len(_b153_data[k]))
        _b153_cards = _b153_data[_b153_key]
    try:
        _b153_acc = _b153_json.load(open('data/sigma_accuracy.json', encoding='utf-8'))
        _b153_store = ((_b153_acc.get('archive') or {}).get('by_kind_prob_bucket') or {})
    except Exception:
        _b153_store = {}
    _b153_sources = {}
    for _b153_card in _b153_cards:
        _b153_choices = _b153_card.get('choices') or []
        for _b153_choice in _b153_choices:
            _b153_prob = float(_b153_choice.get('prob') or 0)
            _b153_bucket = min(90, int(_b153_prob // 10 * 10))
            _b153_ev = _b153_store.get('%s|%s' % (_b153_choice.get('kind'), _b153_bucket)) or {}
            _b153_n = int(_b153_ev.get('n') or 0)
            _b153_hits = int(_b153_ev.get('hits') or 0)
            _b153_choice['evidence_n'] = _b153_n
            _b153_choice['evidence_hits'] = _b153_hits
            _b153_choice['evidence_rate'] = round(_b153_hits / _b153_n, 4) if _b153_n else None
            if _b153_n >= 30:
                _b153_choice['confidence'] = round(((_b153_hits + 30 * (_b153_prob / 100)) / (_b153_n + 30)) * 100, 1)
                _b153_choice['confidence_source'] = 'archive_kind_bucket_shrunk'
                _b153_choice['rank_score'] = round(
                    0.65 * float(_b153_choice.get('ai_score') or _b153_prob)
                    + 0.35 * _b153_choice['confidence'], 1)
            else:
                _b153_choice['confidence'] = _b153_prob
                _b153_choice['confidence_source'] = 'model_probability'
                _b153_choice['rank_score'] = float(_b153_choice.get('ai_score') or _b153_prob)
            _b153_sources[_b153_choice['confidence_source']] = _b153_sources.get(_b153_choice['confidence_source'], 0) + 1
        for _b153_prefix, _b153_label_field in (('', 'bet'), ('safest_', 'safest_label'),
                                                ('opportunity_', 'opportunity_label')):
            _b153_selected = next((x for x in _b153_choices
                                   if x.get('label') == _b153_card.get(_b153_label_field)), None)
            if _b153_selected:
                _b153_card[_b153_prefix + 'confidence'] = _b153_selected.get('confidence')
                _b153_card[_b153_prefix + 'confidence_source'] = _b153_selected.get('confidence_source')
                _b153_card[_b153_prefix + 'evidence_n'] = _b153_selected.get('evidence_n')
                _b153_card[_b153_prefix + 'evidence_hits'] = _b153_selected.get('evidence_hits')
                _b153_card[_b153_prefix + 'evidence_rate'] = _b153_selected.get('evidence_rate')
                _b153_card[_b153_prefix + 'evidence_label'] = _b153_selected.get('evidence_label')
    _b153_indent = 2 if '\n  ' in _b153_raw[:2000] else None
    with open(_b153_path, 'w', encoding='utf-8') as _b153_file:
        _b153_json.dump(_b153_data, _b153_file, ensure_ascii=False, indent=_b153_indent,
                        separators=(',', ':') if _b153_indent is None else None)
    print('BUILD153_ENRICH_FINAL', len(_b153_cards), _b153_sources)
    sys.exit(_b153_rc)
