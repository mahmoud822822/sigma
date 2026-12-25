#!/usr/bin/env python3
"""Sigma OS: truth gate, model lab, value layer, agents, AI context.
Stdlib only. Never fabricates matches, odds, calibration, or provider status.
"""
import csv, json, math, os, re
from collections import defaultdict, Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
NOW = datetime.now(timezone.utc)
GENERATED = {"health.json","ai_context.json","model_lab.json","value.json","agents.json","sigma_agents.json"}

def cairo_time(dt):
    try:
        from zoneinfo import ZoneInfo
        return dt.astimezone(ZoneInfo("Africa/Cairo")).strftime("%Y-%m-%d %H:%M القاهرة")
    except Exception:
        return dt.astimezone(timezone(timedelta(hours=2))).strftime("%Y-%m-%d %H:%M القاهرة")

def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None

def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk(v)

def first(d, keys):
    lower = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k in lower and lower[k] not in (None, ""):
            return lower[k]
    return None

def parse_dt(value):
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        ts = value / 1000 if value > 10_000_000_000 else value
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except Exception:
            return None
    s = str(value).strip().replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.fromisoformat(s) if fmt is None else datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone(timedelta(hours=2)))
            return dt.astimezone(timezone.utc)
        except Exception:
            pass
    return None

def pct(value):
    try:
        x = float(str(value).replace("%", ""))
    except Exception:
        return None
    if 0 <= x <= 1:
        x *= 100
    return x if 0 <= x <= 100 else None

def extract_matches():
    matches, seen = [], set()
    files = []
    for path in sorted(DATA.glob("*.json")):
        if path.name in GENERATED:
            continue
        obj = load_json(path)
        if obj is None:
            continue
        files.append(path.name)
        for d in walk(obj):
            home = first(d, ["home","home_team","team_home","home_name","host"])
            away = first(d, ["away","away_team","team_away","away_name","guest"])
            title = first(d, ["match","fixture","title","name"])
            if home and away:
                match = f"{home} × {away}"
            elif title and ("×" in str(title) or " vs " in str(title).lower() or " - " in str(title)):
                match = str(title)
            else:
                continue
            kickoff_raw = first(d, ["kickoff","kick_off","start_time","datetime","date_time","match_date","date"])
            kickoff = parse_dt(kickoff_raw)
            probs = []
            market = first(d, ["market","selection","pick","prediction","best_pick"])
            for k, v in d.items():
                lk = str(k).lower()
                if any(x in lk for x in ["prob","chance","confidence","percent","pct"]):
                    p = pct(v)
                    if p is not None:
                        probs.append(p)
            # Common nested probability objects
            for v in d.values():
                if isinstance(v, dict):
                    for kk, vv in v.items():
                        if any(x in str(kk).lower() for x in ["prob","chance","percent","pct"]):
                            p = pct(vv)
                            if p is not None:
                                probs.append(p)
            max_prob = max(probs) if probs else None
            key = (match.lower(), kickoff.isoformat() if kickoff else str(kickoff_raw))
            if key in seen:
                continue
            seen.add(key)
            matches.append({
                "match": match,
                "kickoff": cairo_time(kickoff) if kickoff else (str(kickoff_raw) if kickoff_raw else None),
                "kickoff_iso": kickoff.isoformat() if kickoff else None,
                "market": str(market) if market else None,
                "max_probability": round(max_prob, 1) if max_prob is not None else None,
                "source_file": path.name,
            })
    matches.sort(key=lambda x: x["kickoff_iso"] or "9999")
    return matches, files

def find_number(obj, names):
    for d in walk(obj):
        for k, v in d.items():
            if str(k).lower() in names:
                try:
                    return float(v)
                except Exception:
                    pass
    return None

def source_health(files):
    warnings, locked_settled, source_status = [], None, "unknown"
    paths = sorted(
        DATA.rglob("*.json"),
        key=lambda p: (0 if "calibration" in p.name else 1 if "ledger" in str(p) else 2, str(p))
    )
    for path in paths:
        if path.name in GENERATED:
            continue
        try:
            if path.stat().st_size > 20_000_000:
                continue
        except Exception:
            continue
        obj = load_json(path)
        if obj is None:
            continue
        for d in walk(obj):
            locked_obj = d.get("locked")
            if isinstance(locked_obj, dict):
                val = locked_obj.get("settled_matches")
                try:
                    locked_settled = int(val)
                except Exception:
                    pass
            for k, v in d.items():
                if str(k).lower() in {"locked_settled", "settled_locked", "lockedsettled"}:
                    try:
                        locked_settled = int(float(v))
                    except Exception:
                        pass
        name = str(path).lower()
        if any(x in name for x in ["health", "status", "source", "calibration"]):
            text = json.dumps(obj, ensure_ascii=False).lower()
            if "degraded" in text or "http 400" in text or "source_error" in text:
                source_status = "degraded"
                warnings.append(f"مصدر متدهور ظاهر في {path.relative_to(ROOT)}")
    return source_status, locked_settled, warnings

def golden_and_strong(matches):
    strong, golden_candidates = [], []
    for m in matches:
        p = m["max_probability"]
        if p is None or p < 65:
            continue
        strong.append({"match":m["match"],"market":m["market"],"probability":p,"kickoff":m["kickoff"]})
        dt = parse_dt(m["kickoff_iso"])
        if dt and NOW <= dt <= NOW + timedelta(hours=48):
            golden_candidates.append({**strong[-1], "_dt":dt})
    strong.sort(key=lambda x: x["probability"], reverse=True)
    golden_candidates.sort(key=lambda x: x["probability"], reverse=True)
    picks, used_matches, used_markets = [], set(), Counter()
    for p in golden_candidates:
        market_family = re.sub(r"[^a-z0-9]+"," ",(p["market"] or "unknown").lower()).strip().split(" ")[0]
        if p["match"] in used_matches or used_markets[market_family] >= 1:
            continue
        picks.append({k:v for k,v in p.items() if not k.startswith("_")})
        used_matches.add(p["match"]); used_markets[market_family] += 1
        if len(picks) == 3:
            break
    combined = None
    if picks:
        combined = round(100 * math.prod(p["probability"]/100 for p in picks), 1)
    return strong[:50], {"window_hours":48,"picks":picks,"combined_probability":combined,
                         "status":"ok" if len(picks)==3 else "abstain"}

# ---------- Model Lab: walk-forward Poisson + Elo + Dixon-Coles rho ----------
def norm_key(k):
    return re.sub(r"[^a-z0-9]+","_",str(k).strip().lower()).strip("_")

def pick_col(row, names):
    for n in names:
        if n in row and row[n] not in (None,""):
            return row[n]
    return None

def poisson(k, lam):
    return math.exp(-lam) * lam**k / math.factorial(k)

def score_probs(lh, la, rho):
    grid = {}
    for h in range(9):
        for a in range(9):
            p = poisson(h,lh)*poisson(a,la)
            if (h,a)==(0,0): p *= max(0.01,1-lh*la*rho)
            elif (h,a)==(0,1): p *= max(0.01,1+lh*rho)
            elif (h,a)==(1,0): p *= max(0.01,1+la*rho)
            elif (h,a)==(1,1): p *= max(0.01,1-rho)
            grid[(h,a)] = p
    total = sum(grid.values())
    home = sum(p for (h,a),p in grid.items() if h>a)/total
    draw = sum(p for (h,a),p in grid.items() if h==a)/total
    away = sum(p for (h,a),p in grid.items() if h<a)/total
    return [home,draw,away]

def model_lab():
    candidates = [DATA/"sigma_history.csv", ROOT/"sigma_history.csv"]
    candidates += sorted(DATA.glob("*history*.csv"))
    path = next((p for p in candidates if p.exists()), None)
    if not path:
        return {"status":"no_history_csv","reason":"ملف التاريخ CSV مش موجود في data."}
    rows=[]
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.DictReader(f)
        fields=[norm_key(x) for x in (reader.fieldnames or [])]
        for raw in reader:
            row={norm_key(k):v for k,v in raw.items() if k is not None}
            date=parse_dt(pick_col(row,["date","match_date","kickoff","datetime"]))
            home=pick_col(row,["home","home_team","team_home","home_name"])
            away=pick_col(row,["away","away_team","team_away","away_name"])
            hg=pick_col(row,["home_goals","fthg","hg","home_score","goals_home"])
            ag=pick_col(row,["away_goals","ftag","ag","away_score","goals_away"])
            try:
                hg=int(float(hg)); ag=int(float(ag))
            except Exception:
                continue
            if date and home and away:
                rows.append({"date":date,"home":str(home),"away":str(away),"hg":hg,"ag":ag})
    if len(rows)<80:
        return {"status":"insufficient_history","rows":len(rows),"columns":fields,
                "reason":"محتاج على الأقل 80 ماتش تاريخي مفهوم الأعمدة للاختبار."}
    rows.sort(key=lambda x:x["date"])
    team=defaultdict(lambda:{"n":0,"gf":0,"ga":0,"elo":1500.0})
    total_goals=0; total_matches=0; outcomes=Counter()
    metrics={"brier":0.0,"logloss":0.0,"rps":0.0,"correct":0}
    base={"brier":0.0,"logloss":0.0,"rps":0.0,"correct":0}
    evaluated=0
    for r in rows:
        h,a=team[r["home"]],team[r["away"]]
        if total_matches>=50 and h["n"]>=3 and a["n"]>=3:
            league_avg=max(0.4,(total_goals/max(1,total_matches))/2)
            def rate(t, scored=True):
                raw=((t["gf"] if scored else t["ga"])+league_avg*5)/(t["n"]+5)
                return raw/max(league_avg,0.01)
            elo_diff=(h["elo"]-a["elo"]+55)/400
            elo_factor=10**(elo_diff/4)
            lh=max(0.15,min(4.5,league_avg*rate(h,True)*rate(a,False)*elo_factor))
            la=max(0.15,min(4.5,league_avg*rate(a,True)*rate(h,False)/elo_factor))
            # Fixed small rho; promotion requires beating baseline out-of-sample.
            probs=score_probs(lh,la,-0.08)
            base_probs=[max(0.02,outcomes[i]/max(1,total_matches)) for i in range(3)]
            s=sum(base_probs); base_probs=[x/s for x in base_probs]
            y=0 if r["hg"]>r["ag"] else 1 if r["hg"]==r["ag"] else 2
            for name,p in [("model",probs),("base",base_probs)]:
                target=metrics if name=="model" else base
                target["brier"]+=sum((p[i]-(1 if i==y else 0))**2 for i in range(3))
                target["logloss"]+=-math.log(max(1e-9,p[y]))
                cp=cy=0; rps=0
                for i in range(2):
                    cp+=p[i]; cy+=1 if i==y else 0; rps+=(cp-cy)**2
                target["rps"]+=rps/2
                target["correct"]+=1 if max(range(3),key=lambda i:p[i])==y else 0
            evaluated+=1
        # Update only after prediction: no leakage.
        expected=1/(1+10**(-((h["elo"]-a["elo"]+55)/400)))
        actual=1 if r["hg"]>r["ag"] else 0.5 if r["hg"]==r["ag"] else 0
        delta=20*(actual-expected); h["elo"]+=delta; a["elo"]-=delta
        h["n"]+=1; a["n"]+=1; h["gf"]+=r["hg"]; h["ga"]+=r["ag"]; a["gf"]+=r["ag"]; a["ga"]+=r["hg"]
        total_goals+=r["hg"]+r["ag"]; total_matches+=1
        outcomes[0 if r["hg"]>r["ag"] else 1 if r["hg"]==r["ag"] else 2]+=1
    if evaluated<30:
        return {"status":"insufficient_evaluated","rows":len(rows),"evaluated_matches":evaluated,
                "reason":"العينة القابلة للاختبار من غير تسريب صغيرة."}
    def finish(x):
        return {"brier":round(x["brier"]/evaluated,4),"log_loss":round(x["logloss"]/evaluated,4),
                "rps":round(x["rps"]/evaluated,4),"accuracy":round(100*x["correct"]/evaluated,1)}
    mm,bb=finish(metrics),finish(base)
    verdict="النموذج كسب Baseline في Brier" if mm["brier"]<bb["brier"] else "النموذج لسه ما كسبش Baseline؛ ممنوع ترقية"
    return {"status":"ok","source":path.name,"history_rows":len(rows),"evaluated_matches":evaluated,
            "method":"walk-forward Poisson + Elo + Dixon-Coles rho=-0.08","metrics":mm,"baseline":bb,"verdict":verdict}

# ---------- Value layer ----------
def value_layer():
    path=DATA/"odds.csv"
    template=DATA/"odds_template.csv"
    if not template.exists():
        template.write_text("match_id,market,selection,p_model,odds_taken,odds_close,result\n",encoding="utf-8")
    if not path.exists():
        return {"status":"no_odds","reason":"لا توجد أودز حقيقية مسجلة في data/odds.csv"}
    rows=[]
    with path.open(newline="",encoding="utf-8-sig") as f:
        for raw in csv.DictReader(f):
            row={norm_key(k):v for k,v in raw.items() if k}
            try:
                p=float(row["p_model"]); p=p/100 if p>1 else p
                taken=float(row["odds_taken"]); close=float(row["odds_close"]) if row.get("odds_close") else None
            except Exception:
                continue
            result=str(row.get("result","")).strip().lower()
            rows.append({"edge":p*taken-1,"clv":(taken/close-1 if close else None),
                         "profit":(taken-1 if result in ("win","won","1","true") else -1 if result in ("loss","lost","0","false") else None)})
    if not rows:
        return {"status":"odds_unusable","reason":"ملف الأودز موجود لكن صفوفه غير مفهومة"}
    clvs=[r["clv"] for r in rows if r["clv"] is not None]
    profits=[r["profit"] for r in rows if r["profit"] is not None]
    return {"status":"ok","count":len(rows),"avg_edge":round(100*sum(r["edge"] for r in rows)/len(rows),2),
            "avg_clv":round(100*sum(clvs)/len(clvs),2) if clvs else None,
            "roi":round(100*sum(profits)/len(profits),2) if profits else None,"settled":len(profits)}

def main():
    matches, files = extract_matches()
    source_status, locked_settled, warnings = source_health(files)
    strong, golden = golden_and_strong(matches)
    model = model_lab()
    value = value_layer()
    if not matches:
        warnings.append("لم يتم اكتشاف ماتشات من ملفات data JSON الحالية")
    if locked_settled is None:
        warnings.append("locked_settled غير معلن في البيانات الحالية")
    status = "degraded" if source_status=="degraded" or not matches else "ok"
    health = {
        "build":"BUILD262","status":status,"source_status":source_status,
        "generated_at":NOW.isoformat(),"generated_at_cairo":cairo_time(NOW),
        "matches_detected":len(matches),"data_files":files,
        "locked_settled":locked_settled,"warnings":warnings,
        "golden_status":golden["status"],"model_status":model["status"],"value_status":value["status"],
        "owner":"🧠 Mahmoud Emad"
    }
    context = {"build":"BUILD262","generated_at":NOW.isoformat(),"matches":matches[:500],
               "strong_picks":strong,"golden":golden,"owner":"🧠 Mahmoud Emad"}
    agents = {"generated_at":NOW.isoformat(),"agents":[
        {"name":"حارس البيانات","status":status,"note":f"{len(matches)} ماتش مكتشف، المصدر {source_status}"},
        {"name":"المعايرة","status":"waiting" if not locked_settled else "ok","note":f"Locked settled = {locked_settled}"},
        {"name":"مختبر النموذج","status":model["status"],"note":model.get("verdict") or model.get("reason","")},
        {"name":"القيمة وCLV","status":value["status"],"note":value.get("reason") or f"{value.get('count')} اختيار بأودز"},
        {"name":"الورقة الذهبية","status":golden["status"],"note":f"{len(golden['picks'])} اختيار داخل 48 ساعة، المشترك {golden['combined_probability']}"},
        {"name":"المخاطر","status":"ok","note":"ABSTAIN لأي احتمال أقل من 60%، ولا VALUE من غير أودز"},
    ]}
    # BUILD262 truth guard
    import re as _re241
    from datetime import datetime as _dt241, timezone as _tz241, timedelta as _td241
    def _parse241(v):
        _m = _re241.search(r"\d{4}-\d\d-\d\d(?:[ T]\d\d:\d\d(?::\d\d)?)?", str(v or ""))
        if not _m:
            return None
        try:
            _d = _dt241.fromisoformat(_m.group(0).replace(" ", "T"))
        except Exception:
            return None
        return _d.replace(tzinfo=_tz241.utc) if _d.tzinfo is None else _d
    def _norm241(s):
        s = str(s or "").lower().replace("manchester city", "man city").replace("manchester united", "man united")
        s = _re241.sub(r"[^a-z0-9]+", " ", s)
        _drop = {"fc", "sc", "afc", "united", "city", "town", "rovers", "wanderers", "athletic", "hotspur", "albion", "county"}
        return " ".join(_t for _t in s.split() if _t not in _drop)
    _bad241 = _re241.compile(r"test|backup|broken|archive|history|past|finished|old|before|suspect|unverified|basket")
    _priority241 = {"fixtures_live.json", "predictions_2027_clean.json", "matches_december_v3.json", "bsa_december.json", "cl_december.json", "cli_december.json", "all_matches_v3.json"}
    def _score241(m):
        _p = m.get("max_probability")
        _score = 0
        if m.get("market"):
            _score += 2
        if isinstance(_p, (int, float)):
            _score += 3 if 65 <= _p <= 90 else 1
        if m.get("source_file") in _priority241:
            _score += 1
        return _score
    _now241 = _dt241.now(_tz241.utc)
    _source241 = matches if "matches" in locals() else context.get("matches", [])
    _upcoming241 = []
    _contaminated241 = 0
    for _m in _source241:
        if _bad241.search(str(_m.get("source_file") or "").lower()):
            _contaminated241 += 1
            continue
        _t = _parse241(_m.get("kickoff_iso") or _m.get("kickoff"))
        if _t and _now241 - _td241(hours=3) <= _t <= _now241 + _td241(days=30):
            _upcoming241.append((_t, _m))
    _dedup241 = {}
    for _t, _m in _upcoming241:
        _key = (_norm241(_m.get("match")), _t.date().isoformat())
        if _key not in _dedup241 or _score241(_m) > _score241(_dedup241[_key][1]):
            _dedup241[_key] = (_t, _m)
    _deduped241 = sorted(_dedup241.values(), key=lambda x: (x[0], str(x[1].get("match") or "")))
    _context_matches241 = []
    for _t, _m in _deduped241[:160]:
        _mm = dict(_m)
        try:
            _sat = float(_mm.get("max_probability")) > 90
        except Exception:
            _sat = False
        if _sat:
            _mm["max_probability"] = None
        _mm["probability_saturated"] = _sat
        _context_matches241.append(_mm)
    _strong241 = []
    _seen_strong241 = set()
    for _t, _m in _deduped241:
        _p = _m.get("max_probability")
        _market = _m.get("market")
        if not _market or not isinstance(_p, (int, float)) or not (65 <= _p <= 90):
            continue
        if _t > _now241 + _td241(days=7):
            continue
        _family = _re241.sub(r"[^a-z0-9]+", " ", str(_market).lower()).strip().split(" ")[0]
        _key = (_norm241(_m.get("match")), _family)
        if _key in _seen_strong241:
            continue
        _seen_strong241.add(_key)
        _strong241.append({
            "match": _m.get("match"),
            "market": _market,
            "probability": _p,
            "kickoff": _m.get("kickoff"),
            "kickoff_iso": _m.get("kickoff_iso"),
            "source_file": _m.get("source_file"),
        })
    _strong241.sort(key=lambda x: x["probability"], reverse=True)
    _strong241 = _strong241[:20]
    _golden_picks241 = []
    _used_matches241 = set()
    _used_families241 = set()
    for _p in _strong241:
        _t = _parse241(_p.get("kickoff_iso") or _p.get("kickoff"))
        if not _t or _t > _now241 + _td241(hours=48):
            continue
        _family = _re241.sub(r"[^a-z0-9]+", " ", str(_p.get("market") or "unknown").lower()).strip().split(" ")[0]
        _match_key = _norm241(_p.get("match"))
        if _match_key in _used_matches241 or _family in _used_families241:
            continue
        _golden_picks241.append(_p)
        _used_matches241.add(_match_key)
        _used_families241.add(_family)
        if len(_golden_picks241) == 3:
            break
    _combined241 = 1.0
    for _p in _golden_picks241:
        _combined241 *= float(_p.get("probability", 0)) / 100.0
    _golden241 = {
        "window_hours": 48,
        "picks": _golden_picks241,
        "combined_probability": round(_combined241 * 100, 1) if _golden_picks241 else 0,
        "status": "eligible" if _golden_picks241 else "no_eligible",
    }

    def canonical_picks243(now=None):
        import json, re
        from pathlib import Path
        from datetime import datetime, timezone, timedelta
        now = now or datetime.now(timezone.utc)
        today = (now + timedelta(hours=2)).date()
        path = Path("data/predictions_2027_clean.json")
        stats = {"source": str(path), "today_cairo": str(today)}
        if not path.exists():
            stats["missing"] = True
            return [], stats
        try:
            obj = json.loads(path.read_text(errors="ignore"))
        except Exception as e:
            stats["error"] = str(e)
            return [], stats
        matches = obj.get("matches", []) if isinstance(obj, dict) else obj
        if not isinstance(matches, list):
            matches = []
        picks = []
        upcoming_count = 0
        for m in matches:
            if not isinstance(m, dict):
                continue
            dm = re.search(r"\d{4}-\d\d-\d\d", str(m.get("date") or m.get("kickoff") or m.get("kickoff_iso") or ""))
            if not dm:
                continue
            try:
                d = datetime.fromisoformat(dm.group(0)).date()
            except Exception:
                continue
            if d < today:
                continue
            upcoming_count += 1
            if d > today + timedelta(days=7):
                continue
            p = m.get("probabilities") or {}
            if not isinstance(p, dict):
                continue
            match = f"{m.get('home')} × {m.get('away')}"
            league = m.get("league_clean") or m.get("league")
            def add(market, prob, family):
                if isinstance(prob, bool) or not isinstance(prob, (int, float)):
                    return
                prob = float(prob)
                if 0 < prob <= 1:
                    prob *= 100
                if 65 <= prob <= 90:
                    picks.append({
                        "match": match,
                        "market": market,
                        "family": family,
                        "probability": round(prob, 1),
                        "kickoff": str(d),
                        "kickoff_iso": str(d),
                        "league": league,
                        "source_file": "predictions_2027_clean.json",
                    })
            add("فوز الأرض", p.get("home"), "winner")
            add("تعادل", p.get("draw"), "winner")
            add("فوز الضيف", p.get("away"), "winner")
            over25 = p.get("over_2_5")
            if isinstance(over25, (int, float)):
                add("فوق 2.5 أهداف", over25, "over25")
                add("تحت 2.5 أهداف", 100 - float(over25), "under25")
            btts = p.get("btts")
            if isinstance(btts, (int, float)):
                add("BTTS نعم", btts, "btts_yes")
                add("BTTS لا", 100 - float(btts), "btts_no")
        picks = sorted(picks, key=lambda x: (-x["probability"], x["kickoff"], x["match"]))
        stats.update({
            "matches_total": len(matches),
            "upcoming": upcoming_count,
            "candidates_7d": len(picks),
            "strong_matches_7d": len({(p["match"].lower(), p["kickoff"]) for p in picks}),
        })
        return picks, stats

    def select_golden243(picks, now=None):
        import re
        from datetime import datetime, timezone, timedelta
        now = now or datetime.now(timezone.utc)
        today = (now + timedelta(hours=2)).date()
        pool = []
        for p in picks:
            dm = re.search(r"\d{4}-\d\d-\d\d", str(p.get("kickoff_iso") or p.get("kickoff") or ""))
            if not dm:
                continue
            try:
                d = datetime.fromisoformat(dm.group(0)).date()
            except Exception:
                continue
            if today <= d <= today + timedelta(days=2):
                pool.append(p)
        selected, used, families = [], set(), {}
        for p in pool:
            key = p["match"].lower()
            family = p.get("family") or "unknown"
            if key in used or families.get(family, 0) >= 2:
                continue
            selected.append(p)
            used.add(key)
            families[family] = families.get(family, 0) + 1
            if len(selected) == 3:
                break
        if len(selected) < 3:
            for p in pool:
                if p["match"].lower() in used:
                    continue
                selected.append(p)
                used.add(p["match"].lower())
                if len(selected) == 3:
                    break
        return selected

    _canonical243, _canonical_stats243 = canonical_picks243(_now241)
    if _canonical243:
        _strong241 = _canonical243[:20]
        _selected243 = select_golden243(_canonical243, _now241)
        if _selected243:
            _golden_picks241 = _selected243
            _combined243 = 1.0
            for _p in _selected243:
                _combined243 *= float(_p.get("probability", 0)) / 100.0
            _golden241 = {
                "window_hours": 72,
                "window_label": "next_round",
                "selection_days": 2,
                "picks": _selected243,
                "combined_probability": round(_combined243 * 100, 1),
                "status": "eligible",
            }
    context["canonical260"] = _canonical_stats243
    try:
        import json as _json244
        from pathlib import Path as _Path244
        _pred244 = _json244.loads(_Path244("data/predictions_2027_clean.json").read_text(errors="ignore"))
        _matches244 = _pred244.get("matches", []) if isinstance(_pred244, dict) else _pred244
        _today244 = (_now241 + _td241(hours=2)).date()
        _canonical_matches244 = []
        for _m in _matches244:
            if not isinstance(_m, dict):
                continue
            _t = _parse241(_m.get("date") or _m.get("kickoff") or _m.get("kickoff_iso"))
            if not _t:
                continue
            _d = _t.date()
            if _today244 <= _d <= _today244 + _td241(days=7):
                _canonical_matches244.append({
                    "match": f"{_m.get('home')} × {_m.get('away')}",
                    "home": _m.get("home"),
                    "away": _m.get("away"),
                    "date": str(_d),
                    "league": _m.get("league_clean") or _m.get("league"),
                    "probabilities": _m.get("probabilities"),
                    "lambda": _m.get("lambda"),
                    "confidence": _m.get("confidence"),
                    "decision": _m.get("decision"),
                    "source_file": "predictions_2027_clean.json",
                })
        context["canonical_matches"] = _canonical_matches244
    except Exception as _e244:
        context["canonical_matches"] = []
        context["canonical_matches_error"] = str(_e244)

    context["build"] = "BUILD262"
    context["matches"] = _context_matches241
    context["strong_picks"] = _strong241
    context["golden"] = _golden241
    context["truth_rules"] = [
        "Use only fixtures and fields present in this Sigma context.",
        "If the exact fixture or market breakdown is absent, say unavailable or ABSTAIN; do not invent probabilities.",
        "Probabilities above 90 are saturated and must not be presented as strong picks.",
        "Value is ABSTAIN when real odds are absent.",
    ]
    context["quality260"] = {
        "generated_at": context.get("generated_at"),
        "raw_matches": len(_source241),
        "contaminated_excluded": _contaminated241,
        "upcoming_raw": len(_upcoming241),
        "upcoming_deduped": len(_deduped241),
        "context_matches": len(_context_matches241),
        "strong_eligible": len(_strong241),
        "golden_eligible": len(_golden_picks241),
        "guard": "BUILD262",
    }
    health["build"] = "BUILD262"
    health["ui_build"] = "BUILD262"
    health["strong_status"] = "eligible" if _strong241 else "no_eligible"
    health["golden_status"] = _golden241["status"]
    health["prediction_status"] = "model_only" if _strong241 and _golden_picks241 else "ABSTAIN"
    health["context_guard"] = "BUILD262"
    if not _strong241 or health.get("value_status") == "no_odds" or health.get("locked_settled") == 0:
        health["status"] = "degraded"
    for name,obj in [("health.json",health),("ai_context.json",context),("model_lab.json",model),
                     ("value.json",value),("sigma_agents.json",agents)]:
        (DATA/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(health,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
