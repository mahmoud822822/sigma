import json, os, sys, urllib.request, urllib.error
from datetime import date
DRY = "--dry-run" in sys.argv
URL = (os.getenv("SUPABASE_URL") or "").rstrip("/")
KEY = os.getenv("SUPABASE_KEY") or ""
KEY_TYPE = ("publishable" if KEY.startswith("sb_publishable_") else "secret" if KEY.startswith("sb_secret_") else "jwt" if KEY.startswith("eyJ") else "other" if KEY else "empty")
print("KEY_TYPE", KEY_TYPE, "len", len(KEY), flush=True)
if not URL or not KEY:
    print("SYNC_SKIP_NO_ENV"); sys.exit(0)
def req(method, path, body=None):
    r = urllib.request.Request(URL + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"apikey": KEY, **({} if KEY.startswith("sb_") else {"Authorization": "Bearer " + KEY}),
                 "Content-Type": "application/json", "Prefer": "return=minimal"})
    try:
        with urllib.request.urlopen(r, timeout=60) as x:
            return x.status, x.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
def cand():
    try:
        a = json.load(open("data/history.json", encoding="utf-8"))
    except Exception as e:
        print("SYNC_NO_HISTORY", e); return []
    out, seen, bad = [], set(), 0
    for x in (a if isinstance(a, list) else []):
        try:
            h = str(x["team1"]).strip(); aw = str(x["team2"]).strip()
            hg = x["home_goals"]; ag = x["away_goals"]
            d = str(x["date"])[:10]; lg = str(x["league"]).strip()
            src = str(x.get("source") or "")
            date.fromisoformat(d)
            ok = bool(h and aw and lg and type(hg) is int and type(ag) is int
                      and 0 <= hg <= 30 and 0 <= ag <= 30
                      and (src.startswith("http") or any(t in src.lower()
                           for t in ("api-football", "football-data", "openligadb"))))
        except Exception:
            ok = False
        if not ok:
            bad += 1; continue
        row = {"home": h, "score": f"{hg} - {ag}", "away": aw,
               "result": f"history-{lg}-{d}", "status": "correct"}
        k = (row["home"], row["score"], row["away"], row["result"])
        if k not in seen:
            seen.add(k); out.append(row)
    print("CANDIDATES", len(out), "REJECTED", bad)
    return out
def existing():
    s, off = set(), 0
    while True:
        st, body = req("GET", f"/rest/v1/sigma_matches?select=home,score,away,result&order=id.asc&limit=1000&offset={off}")
        if st != 200:
            print("SYNC_READ_FAIL", st, body[:300]); sys.exit(1)
        rows = json.loads(body)
        for r in rows:
            s.add((r.get("home"), r.get("score"), r.get("away"), r.get("result")))
        if len(rows) < 1000:
            break
        off += 1000
    print("EXISTING", len(s))
    return s
rows = cand(); ex = existing()
new = [r for r in rows if (r["home"], r["score"], r["away"], r["result"]) not in ex]
print("NEW_ROWS", len(new))
for r in new[:10]:
    print("NEW", r)
if DRY:
    print("SYNC_DRY_OK"); sys.exit(0)
ins = 0
for i in range(0, len(new), 500):
    st, body = req("POST", "/rest/v1/sigma_matches", new[i:i+500])
    if st not in (200, 201, 204):
        print("SYNC_INSERT_FAIL", st, body[:500]); sys.exit(1)
    ins += len(new[i:i+500]); print("INSERTED", ins)
print("SYNC_OK", ins)
