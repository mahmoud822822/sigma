#!/usr/bin/env python3
"""Sigma locked prediction ledger.

Mirrors prediction_archive_v2 snapshots into append-only JSONL files with a
SHA-256 hash chain. Existing archive snapshots are imported once as legacy;
snapshots first seen after the ledger starts are locked at workflow time.
Settlement is stored separately and calibration is derived from the ledger.
"""
import argparse
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data" / "prediction_archive_v2.json"
LEDGER_DIR = ROOT / "data" / "ledger"
PREDICTIONS = LEDGER_DIR / "predictions.jsonl"
RESULTS = LEDGER_DIR / "results.jsonl"
CALIBRATION = LEDGER_DIR / "calibration.json"
GENESIS = "0" * 64
OWNER = "🧠 Mahmoud Emad"


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha_obj(obj):
    return sha_text(canonical(obj))


def record_hash(record):
    body = dict(record)
    body.pop("hash", None)
    return sha_obj(body)


def read_jsonl(path):
    if not path.exists():
        return []
    records = []
    prev = GENESIS
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except Exception as exc:
                raise SystemExit(f"LEDGER_BAD_JSON {path} line {line_no}: {exc}")
            if record.get("prev_hash") != prev:
                raise SystemExit(f"LEDGER_PREV_HASH_MISMATCH {path} line {line_no}")
            if record.get("hash") != record_hash(record):
                raise SystemExit(f"LEDGER_HASH_MISMATCH {path} line {line_no}")
            records.append(record)
            prev = record["hash"]
    return records


def append_records(path, existing, new_records):
    if not new_records:
        return existing
    path.parent.mkdir(parents=True, exist_ok=True)
    prev = existing[-1]["hash"] if existing else GENESIS
    written = []
    with path.open("a", encoding="utf-8") as f:
        for record in new_records:
            record = dict(record)
            record["prev_hash"] = prev
            record["hash"] = record_hash(record)
            f.write(canonical(record) + "\n")
            written.append(record)
            prev = record["hash"]
    return existing + written


def snapshot_payload(snapshot):
    return {
        k: v
        for k, v in snapshot.items()
        if k not in ("settlement", "home_standing", "away_standing")
    }


def lead_days(snapshot):
    try:
        match_day = date.fromisoformat(str(snapshot.get("date")))
        captured_day = datetime.fromisoformat(str(snapshot.get("captured_at"))).date()
        return (match_day - captured_day).days
    except Exception:
        return None

def settlement_identity(settlement):
    if not isinstance(settlement, dict):
        return settlement
    return {k: v for k, v in settlement.items() if k != "settled_at"}


def wilson(hits, n):
    if not n:
        return [None, None]
    z = 1.959963984540054
    p = hits / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / den
    return [round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4)]


def bucket_add(store, key, hit, prob, match_key=None):
    row = store[key]
    if hit is None:
        row["void"] += 1
        return
    if match_key is not None:
        row.setdefault("matches", set()).add(match_key)
    row["n"] += 1
    row["hits"] += 1 if hit else 0
    row["prob_sum"] += prob
    row["brier_sum"] += (prob - (1.0 if hit else 0.0)) ** 2


def finish_buckets(store):
    out = {}
    for key in sorted(store):
        row = store[key]
        n = row["n"]
        matches = len(row.get("matches") or ())
        out[key] = {
            "n": n,
            "matches": matches,
            "hits": row["hits"],
            "void": row["void"],
            "rate": round(row["hits"] / n, 4) if n else None,
            "avg_prob": round(row["prob_sum"] / n, 4) if n else None,
            "brier": round(row["brier_sum"] / n, 4) if n else None,
            "wilson95": wilson(row["hits"], n),
            "small_sample": n < 30 or matches < 30,
        }
    return out


def empty_store():
    return defaultdict(lambda: {"n": 0, "hits": 0, "void": 0, "prob_sum": 0.0, "brier_sum": 0.0, "matches": set()})


def calibration_section(predictions, results_by_snapshot):
    overall = empty_store()
    by_kind = empty_store()
    by_bucket = empty_store()
    by_kind_bucket = empty_store()
    settled_records = 0
    settled_matches = set()

    for pred in predictions:
        if not pred.get("calibration_eligible", True):
            continue
        result = results_by_snapshot.get(pred.get("record_id"))
        if not result:
            continue
        settlement = result.get("settlement") or {}
        hits = settlement.get("hits") or []
        choices = (pred.get("snapshot") or {}).get("choices") or []
        if len(hits) != len(choices):
            continue
        settled_records += 1
        settled_matches.add(pred.get("match_key"))
        for choice, hit in zip(choices, hits):
            if hit is not None and not isinstance(hit, bool):
                hit = bool(hit)
            try:
                prob = float(choice.get("prob"))
            except Exception:
                continue
            if prob > 1:
                prob /= 100.0
            prob = min(1.0, max(0.0, prob))
            kind = str(choice.get("kind") or "unknown")
            bucket = str(min(90, int(prob * 100) // 10 * 10))
            bucket_add(overall, "all", hit, prob, pred.get("match_key"))
            bucket_add(by_kind, kind, hit, prob, pred.get("match_key"))
            bucket_add(by_bucket, bucket, hit, prob, pred.get("match_key"))
            bucket_add(by_kind_bucket, f"{kind}|{bucket}", hit, prob, pred.get("match_key"))

    return {
        "settled_records": settled_records,
        "settled_matches": len(settled_matches),
        "overall": finish_buckets(overall).get("all", {
            "n": 0, "matches": 0, "hits": 0, "void": 0, "rate": None,
            "avg_prob": None, "brier": None,
            "wilson95": [None, None], "small_sample": True,
        }),
        "by_kind": finish_buckets(by_kind),
        "by_prob_bucket": finish_buckets(by_bucket),
        "by_kind_prob_bucket": finish_buckets(by_kind_bucket),
    }


def write_calibration(predictions, results, now):
    results_by_snapshot = {}
    for result in results:
        results_by_snapshot[result.get("snapshot_record_id")] = result

    legacy = [p for p in predictions if p.get("legacy_import")]
    locked = [p for p in predictions if not p.get("legacy_import")]
    payload = {
        "schema_version": 1,
        "generated_at": now,
        "owner": OWNER,
        "source": "data/prediction_archive_v2.json",
        "policy": {
            "legacy_import_separate": True,
            "official": "archive_snapshot_revision_linked_to_settlement",
            "post_settlement_import_excluded": True,
        },
        "counts": {
            "prediction_records": len(predictions),
            "legacy_records": len(legacy),
            "locked_records": len(locked),
            "result_records": len(results),
        },
        "legacy": calibration_section(legacy, results_by_snapshot),
        "locked": calibration_section(locked, results_by_snapshot),
    }

    CALIBRATION.parent.mkdir(parents=True, exist_ok=True)
    if CALIBRATION.exists():
        try:
            old = json.loads(CALIBRATION.read_text(encoding="utf-8"))
            old_cmp = dict(old)
            new_cmp = dict(payload)
            old_cmp.pop("generated_at", None)
            new_cmp.pop("generated_at", None)
            if old_cmp == new_cmp:
                return payload, False
        except Exception:
            pass
    tmp = CALIBRATION.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, CALIBRATION)
    return payload, True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()

    predictions = read_jsonl(PREDICTIONS)
    results = read_jsonl(RESULTS)
    if args.verify:
        print(f"SIGMA_LEDGER_VERIFY_OK predictions={len(predictions)} results={len(results)}")
        return 0

    if not ARCHIVE.exists():
        raise SystemExit(f"LEDGER_ARCHIVE_MISSING {ARCHIVE}")
    archive = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    snapshots = archive.get("snapshots") or []
    now = datetime.now(timezone.utc).isoformat()

    initial_import = len(predictions) == 0
    existing_ids = {p.get("record_id") for p in predictions}
    revisions = Counter(p.get("match_key") for p in predictions)
    snapshot_ids = {}
    new_predictions = []

    for snapshot in snapshots:
        payload = snapshot_payload(snapshot)
        record_id = sha_obj(payload)
        snapshot_ids[id(snapshot)] = record_id
        if record_id in existing_ids:
            continue
        match_key = snapshot.get("key")
        revisions[match_key] += 1
        post_settlement = bool(snapshot.get("settlement")) and not initial_import
        new_predictions.append({
            "schema_version": 1,
            "record_type": "prediction_snapshot",
            "record_id": record_id,
            "match_key": match_key,
            "revision": revisions[match_key],
            "date": snapshot.get("date"),
            "time": snapshot.get("time"),
            "league_key": snapshot.get("league_key"),
            "home": snapshot.get("home"),
            "away": snapshot.get("away"),
            "source": snapshot.get("source"),
            "captured_at": snapshot.get("captured_at"),
            "lead_days": lead_days(snapshot),
            "model": snapshot.get("model"),
            "selection_version": snapshot.get("selection_version"),
            "legacy_import": initial_import,
            "locked_at": None if initial_import else now,
            "imported_at": now if initial_import else None,
            "post_settlement_import": post_settlement,
            "calibration_eligible": not post_settlement,
            "snapshot": payload,
        })
        existing_ids.add(record_id)

    predictions = append_records(PREDICTIONS, predictions, new_predictions)

    existing_result_ids = {r.get("record_id") for r in results}
    existing_result_keys = {
        sha_obj({
            "match_key": r.get("match_key"),
            "snapshot_record_id": r.get("snapshot_record_id"),
            "settlement": settlement_identity(r.get("settlement")),
        })
        for r in results
    }
    new_results = []
    for snapshot in snapshots:
        settlement = snapshot.get("settlement")
        if not settlement:
            continue
        snapshot_id = snapshot_ids[id(snapshot)]
        result_id = sha_obj({
            "match_key": snapshot.get("key"),
            "snapshot_record_id": snapshot_id,
            "settlement": settlement_identity(settlement),
        })
        if result_id in existing_result_ids or result_id in existing_result_keys:
            continue
        new_results.append({
            "schema_version": 1,
            "record_type": "settlement",
            "record_id": result_id,
            "snapshot_record_id": snapshot_id,
            "match_key": snapshot.get("key"),
            "date": snapshot.get("date"),
            "league_key": snapshot.get("league_key"),
            "home": snapshot.get("home"),
            "away": snapshot.get("away"),
            "recorded_at": now,
            "settlement": settlement,
        })
        existing_result_ids.add(result_id)
        existing_result_keys.add(result_id)

    results = append_records(RESULTS, results, new_results)
    calibration, calibration_written = write_calibration(predictions, results, now)

    print(
        "SIGMA_LEDGER "
        f"snapshots={len(snapshots)} "
        f"predictions={len(predictions)} new_predictions={len(new_predictions)} "
        f"results={len(results)} new_results={len(new_results)} "
        f"legacy_settled_matches={calibration['legacy']['settled_matches']} "
        f"locked_settled_matches={calibration['locked']['settled_matches']} "
        f"calibration_written={int(calibration_written)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
