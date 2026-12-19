import json
from datetime import datetime, timezone
from pathlib import Path
cards_path = Path('data/cards_simple.json')
archive_path = Path('data/prediction_archive.json')
d = json.loads(cards_path.read_text(encoding='utf-8')) if cards_path.exists() else {}
cards = d.get('cards', []) if isinstance(d, dict) else d
archive = {}
if archive_path.exists():
    try:
        archive = json.loads(archive_path.read_text(encoding='utf-8'))
    except Exception:
        archive = {}
now = datetime.now(timezone.utc).isoformat()
added = 0
for c in cards:
    choices = c.get('choices') or []
    if not choices:
        continue
    top = choices[0]
    key = f"{c.get('date','')}|{c.get('home','')}|{c.get('away','')}"
    if key not in archive:
        added += 1
    archive[key] = {
        'date': c.get('date'), 'league': c.get('league'),
        'home': c.get('home'), 'away': c.get('away'),
        'label': top.get('label'), 'prob': top.get('prob'),
        'ai_score': top.get('ai_score'), 'ai_verdict': top.get('ai_verdict'),
        'ai_risk': top.get('ai_risk'), 'fair_odds': top.get('fair_odds'),
        'cls': c.get('cls'), 'status': c.get('status'),
        'archived_at': now,
    }
archive_path.write_text(json.dumps(archive, ensure_ascii=False), encoding='utf-8')
print('ARCHIVE_OK total', len(archive), 'new', added)
