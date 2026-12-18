#!/data/data/com.termux/files/usr/bin/bash
set -e
echo "Sigma: validating before push..."
python3 -m py_compile engine.py updater.py
python3 - <<'PY'
import json
pred=json.load(open('predictions.json',encoding='utf-8'))
assert pred, 'predictions.json is empty'
for m in pred:
    assert sum(m['probs'])==100, (m['home'],m['probs'])
print(f"VALIDATION OK: {len(pred)} matches")
PY
git add index.html style.css app.js engine.py updater.py publish.sh README.md predictions.json history.json data .github
git commit -m "Sigma full publish: dashboard cards engine auto-update" || echo "No changes to commit"
git push
echo "PUSH DONE"
echo "Site: https://mahmoud822822.github.io/sigma/"
echo "Actions: https://github.com/mahmoud822822/sigma/actions"
