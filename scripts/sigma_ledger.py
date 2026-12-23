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
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sigma_archive_v2 import settle as archive_settle, spec_for
from sigma_standings import canon, canonical_league

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data" / "prediction_archive_v2.json"
CARDS = ROOT / "data" / "cards_simple.json"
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


def card_match_key(card):
    league = canonical_league(card.get("league_key") or card.get("league")) or card.get("league_key") or card.get("league")
    return "|".join([
        str(card.get("date")),
        str(league),
        canon(card.get("home")),
        canon(card.get("away")),
    ])

def checkpoint_snapshot(card, match_key, lead_days, captured_at):
    home = card.get("home")
    away = card.get("away")
    choices = []
    for choice in card.get("choices") or []:
        if not isinstance(choice, dict):
            continue
        choices.append({
            "kind": choice.get("kind"),
            "label": choice.get("label"),
            "prob": choice.get("prob"),
            "ai_score": choice.get("ai_score"),
            "spec": spec_for(choice, home, away),
        })
    snapshot = {
        "key": match_key,
        "captured_at": captured_at,
        "checkpoint_policy": "t2",
        "lead_days": lead_days,
        "model": card.get("model"),
        "date": card.get("date"),
        "time": card.get("time"),
        "league_key": card.get("league_key") or card.get("league"),
        "league": card.get("league"),
        "home": home,
        "away": away,
        "source": card.get("source"),
        "status": card.get("status"),
        "cls": card.get("cls"),
        "risk": card.get("risk"),
        "main_label": card.get("bet"),
        "main_prob": card.get("prob"),
        "main_kind": card.get("kind"),
        "main_confidence": card.get("confidence"),
        "safest_label": card.get("safest_label"),
        "safest_prob": card.get("safest_prob"),
        "safest_kind": card.get("safest_kind"),
        "safest_confidence": card.get("safest_confidence"),
        "opportunity_label": card.get("opportunity_label"),
        "opportunity_prob": card.get("opportunity_prob"),
        "opportunity_kind": card.get("opportunity_kind"),
        "opportunity_ai_score": card.get("opportunity_ai_score"),
        "selection_version": card.get("selection_version"),
        "choices": choices,
    }
    for field in ("home_rank", "home_played", "home_wins", "away_rank", "away_played", "away_wins"):
        if field in card:
            snapshot[field] = card.get(field)
    return snapshot

def build_checkpoint_records(existing_predictions, snapshots, now):
    if not CARDS.exists():
        print("SIGMA_CHECKPOINT cards_missing=1")
        return []
    try:
        cards_obj = json.loads(CARDS.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"SIGMA_CHECKPOINT cards_bad_json={exc}")
        return []
    cards = cards_obj.get("cards") if isinstance(cards_obj, dict) else cards_obj
    if not isinstance(cards, list):
        print("SIGMA_CHECKPOINT cards_bad_shape=1")
        return []
    try:
        now_dt = datetime.fromisoformat(str(now))
    except Exception:
        now_dt = datetime.now(timezone.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        local_date = now_dt.astimezone(ZoneInfo("Africa/Cairo")).date()
    except Exception:
        local_date = (now_dt.astimezone(timezone.utc) + timedelta(hours=2)).date()
    existing_keys = {
        p.get("match_key")
        for p in existing_predictions
        if p.get("record_type") == "prediction_checkpoint"
    }
    existing_ids = {p.get("record_id") for p in existing_predictions}
    settled_keys = {
        s.get("key") for s in snapshots if isinstance(s, dict) and s.get("settlement")
    }
    candidates = []
    for card in cards:
        if not isinstance(card, dict) or not card.get("bet") or not card.get("choices"):
            continue
        try:
            match_date = date.fromisoformat(str(card.get("date")))
        except Exception:
            continue
        lead_days = (match_date - local_date).days
        if lead_days not in (1, 2):
            continue
        match_key = card_match_key(card)
        if match_key in existing_keys or match_key in settled_keys:
            continue
        candidates.append((str(card.get("date")), str(card.get("home")), lead_days, match_key, card))
    records = []
    for _, _, lead_days, match_key, card in sorted(candidates, key=lambda x: (x[0], x[1], x[3])):
        if match_key in existing_keys:
            continue
        snapshot = checkpoint_snapshot(card, match_key, lead_days, now)
        identity_snapshot = dict(snapshot)
        identity_snapshot.pop("captured_at", None)
        identity_snapshot.pop("lead_days", None)
        record_id = sha_obj({
            "record_type": "prediction_checkpoint",
            "checkpoint_policy": "t2",
            "match_key": match_key,
            "snapshot": identity_snapshot,
        })
        if record_id in existing_ids:
            continue
        records.append({
            "schema_version": 1,
            "record_type": "prediction_checkpoint",
            "record_id": record_id,
            "match_key": match_key,
            "date": card.get("date"),
            "league_key": card.get("league_key") or card.get("league"),
            "home": card.get("home"),
            "away": card.get("away"),
            "captured_at": now,
            "recorded_at": now,
            "legacy_import": False,
            "calibration_eligible": True,
            "revision": 1,
            "checkpoint_policy": "t2",
            "lead_days": lead_days,
            "owner": OWNER,
            "snapshot": snapshot,
        })
        existing_keys.add(match_key)
        existing_ids.add(record_id)
    return records

def write_calibration(predictions, results, now):
    results_by_snapshot = {}
    for result in results:
        results_by_snapshot[result.get("snapshot_record_id")] = result

    legacy = [p for p in predictions if p.get("legacy_import")]
    locked_all = [p for p in predictions if not p.get("legacy_import")]
    checkpoints = [p for p in locked_all if p.get("record_type") == "prediction_checkpoint"]
    checkpoint_keys = {p.get("match_key") for p in checkpoints}
    locked = [
        p for p in locked_all
        if p.get("record_type") == "prediction_checkpoint"
        or p.get("match_key") not in checkpoint_keys
    ]
    payload = {
        "schema_version": 2,
        "generated_at": now,
        "owner": OWNER,
        "source": "data/prediction_archive_v2.json + data/cards_simple.json",
        "policy": {
            "legacy_import_separate": True,
            "official": "archive_snapshot_revision_linked_to_settlement",
            "post_settlement_import_excluded": True,
            "checkpoint_policy": "t2_lead_1_2_days_once",
            "checkpoint_preferred_over_archive_locked": True,
        },
        "counts": {
            "prediction_records": len(predictions),
            "legacy_records": len(legacy),
            "locked_records": len(locked),
            "locked_all_records": len(locked_all),
            "checkpoint_records": len(checkpoints),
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

    checkpoint_records = build_checkpoint_records(
        predictions + new_predictions, snapshots, now
    )
    new_predictions.extend(checkpoint_records)
    new_checkpoints = len(checkpoint_records)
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

    archive_by_key = {
        s.get("key"): s for s in snapshots if isinstance(s, dict) and s.get("key")
    }
    for pred in predictions:
        if pred.get("record_type") != "prediction_checkpoint":
            continue
        if not pred.get("calibration_eligible"):
            continue
        archive_snapshot = archive_by_key.get(pred.get("match_key")) or {}
        archive_settlement = archive_snapshot.get("settlement") or {}
        result = archive_settlement.get("result") or {}
        if result.get("home_goals") is None or result.get("away_goals") is None:
            continue
        snapshot = pred.get("snapshot") or {}
        hits = [
            archive_settle(
                choice.get("spec"),
                result.get("home_goals"),
                result.get("away_goals"),
                result.get("home_corners"),
                result.get("away_corners"),
                result.get("home_yellow"),
                result.get("away_yellow"),
            )
            for choice in (snapshot.get("choices") or [])
            if isinstance(choice, dict)
        ]
        settlement = {
            "settled_at": archive_settlement.get("settled_at") or now,
            "result": result,
            "hits": hits,
            "stats_source": archive_settlement.get("stats_source"),
            "checkpoint_policy": "t2",
        }
        result_id = sha_obj({
            "match_key": pred.get("match_key"),
            "snapshot_record_id": pred.get("record_id"),
            "settlement": settlement_identity(settlement),
        })
        if result_id in existing_result_ids or result_id in existing_result_keys:
            continue
        new_results.append({
            "schema_version": 1,
            "record_type": "settlement",
            "record_id": result_id,
            "snapshot_record_id": pred.get("record_id"),
            "match_key": pred.get("match_key"),
            "date": pred.get("date"),
            "league_key": pred.get("league_key"),
            "home": pred.get("home"),
            "away": pred.get("away"),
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
        f"predictions={len(predictions)} new_predictions={len(new_predictions)} new_checkpoints={new_checkpoints} "
        f"results={len(results)} new_results={len(new_results)} "
        f"legacy_settled_matches={calibration['legacy']['settled_matches']} "
        f"locked_settled_matches={calibration['locked']['settled_matches']} "
        f"calibration_written={int(calibration_written)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
