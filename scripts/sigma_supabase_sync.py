import collections
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

DRY = "--dry-run" in sys.argv
URL = (os.getenv("SUPABASE_URL") or "").strip().rstrip("/")
if URL.endswith("/rest/v1"):
    URL = URL[:-8].rstrip("/")
KEY = (os.getenv("SUPABASE_KEY") or "").strip()
KEY_TYPE = (
    "publishable" if KEY.startswith("sb_publishable_")
    else "secret" if KEY.startswith("sb_secret_")
    else "jwt" if KEY.startswith("eyJ")
    else "other" if KEY else "empty"
)
HOST = urllib.parse.urlparse(URL).hostname or ""
print("SUPABASE_HOST", HOST, "KEY_TYPE", KEY_TYPE, "len", len(KEY), flush=True)

def req(method, path, body=None, prefer="return=minimal"):
    request = urllib.request.Request(
        URL + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "apikey": KEY,
            **({} if KEY.startswith("sb_") else {"Authorization": "Bearer " + KEY}),
            "Content-Type": "application/json",
            "Prefer": prefer,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()
    except Exception as exc:
        return 0, f"{type(exc).__name__}: {exc}"

def cand():
    try:
        with open("data/history.json", encoding="utf-8") as handle:
            history = json.load(handle)
    except Exception as exc:
        print("SYNC_NO_HISTORY", exc)
        return []
    rows = history if isinstance(history, list) else []
    out, seen = [], set()
    rejected = collections.Counter()
    for item in rows:
        try:
            home = str(item["team1"]).strip()
            away = str(item["team2"]).strip()
            home_goals = item["home_goals"]
            away_goals = item["away_goals"]
            match_date = str(item["date"])[:10]
            league = str(item["league"]).strip()
            source = str(item.get("source") or "")
            date.fromisoformat(match_date)
        except Exception:
            rejected["shape"] += 1
            continue
        if not home or not away or not league:
            rejected["empty"] += 1
            continue
        if type(home_goals) is not int or type(away_goals) is not int:
            rejected["score_type"] += 1
            continue
        if not (0 <= home_goals <= 30 and 0 <= away_goals <= 30):
            rejected["score_range"] += 1
            continue
        if not (
            source.startswith("http")
            or any(token in source.lower() for token in ("api-football", "football-data", "openligadb"))
        ):
            rejected["source"] += 1
            continue
        row = {
            "home": home,
            "score": f"{home_goals} - {away_goals}",
            "away": away,
            "result": f"history-{league}-{match_date}",
            "status": "correct",
        }
        key = (row["home"], row["score"], row["away"], row["result"])
        if key in seen:
            rejected["duplicate"] += 1
            continue
        seen.add(key)
        out.append(row)
    print(
        "HISTORY", len(rows),
        "CANDIDATES", len(out),
        "REJECTED", sum(rejected.values()),
        dict(rejected),
    )
    return out

def existing():
    found, offset = set(), 0
    while True:
        status, body = req(
            "GET",
            "/rest/v1/sigma_matches"
            f"?select=home,score,away,result&order=id.asc&limit=1000&offset={offset}",
        )
        if status != 200:
            print("SYNC_READ_FAIL", status, body[:500])
            sys.exit(1)
        try:
            rows = json.loads(body)
        except Exception as exc:
            print("SYNC_READ_BAD_JSON", exc, body[:300])
            sys.exit(1)
        if not isinstance(rows, list):
            print("SYNC_READ_BAD_SHAPE", type(rows).__name__, body[:300])
            sys.exit(1)
        for row in rows:
            found.add((row.get("home"), row.get("score"), row.get("away"), row.get("result")))
        if len(rows) < 1000:
            break
        offset += 1000
    print("EXISTING", len(found))
    return found

def main():
    rows = cand()
    if DRY and (not URL or not KEY):
        print("SYNC_DRY_NO_ENV", "candidates", len(rows))
        return
    if not URL or not KEY:
        print("SYNC_SKIP_NO_ENV")
        return
    before = existing()
    new = [
        row for row in rows
        if (row["home"], row["score"], row["away"], row["result"]) not in before
    ]
    print("NEW_ROWS", len(new))
    for row in new[:10]:
        print("NEW", row)
    if DRY:
        print("SYNC_DRY_OK")
        return
    if not new:
        print("SYNC_OK", 0, "ALREADY_SYNCED")
        return

    inserted = skipped = errors = 0
    error_samples = []
    for start in range(0, len(new), 100):
        batch = new[start:start + 100]
        status, body = req("POST", "/rest/v1/sigma_matches", batch)
        if status in (200, 201, 204):
            inserted += len(batch)
            print("INSERTED", inserted)
            continue
        print("SYNC_BATCH_FAIL", status, body[:500], "fallback_rows", len(batch))
        for row in batch:
            row_status, row_body = req("POST", "/rest/v1/sigma_matches", [row])
            if row_status in (200, 201, 204):
                inserted += 1
            elif row_status == 409:
                skipped += 1
            else:
                errors += 1
                if len(error_samples) < 5:
                    error_samples.append((row_status, row_body[:300], row))
        print("INSERT_PROGRESS", inserted, "SKIPPED", skipped, "ERRORS", errors)

    after = existing()
    print(
        "VERIFY_EXISTING", len(after),
        "EXPECTED_MIN", len(before) + inserted,
        "INSERTED", inserted,
        "SKIPPED", skipped,
        "ERRORS", errors,
    )
    for sample in error_samples:
        print("SYNC_ERROR_SAMPLE", sample)
    if errors:
        print("SYNC_PARTIAL_OR_FAIL")
        sys.exit(1)
    print("SYNC_OK", inserted)

if __name__ == "__main__":
    main()
