import json, os, re, math, glob, shutil, hashlib
from datetime import date, datetime, timedelta

TODAY = date.today()
TARGET_END = date(TODAY.year + 1, 12, 31)
os.makedirs("data", exist_ok=True)
os.makedirs(".github/workflows", exist_ok=True)

EXPECTED = [
    ("الدوري المصري", ["egypt", "مصري", "مصر"]),
    ("الدوري السعودي", ["saudi", "سعودي", "السعودية"]),
    ("دوري أبطال أوروبا", ["champions league", "uefa champions", "أبطال أوروبا", "ابطال اوروبا"]),
    ("دوري المؤتمر الأوروبي", ["conference league", "المؤتمر"]),
    ("الدوري الأوروبي", ["europa league", "الدوري الأوروبي", "الدوري الاوروبي"]),
    ("الدوري الإنجليزي", ["premier league", "english premier", "الإنجليزي", "الانجليزي"]),
    ("الدوري الإسباني", ["la liga", "laliga", "الإسباني", "الاسباني"]),
    ("الدوري الإيطالي", ["serie a", "الإيطالي", "الايطالي"]),
    ("الدوري الألماني", ["bundesliga", "الألماني", "الالماني"]),
    ("الدوري الفرنسي", ["ligue 1", "الفرنسي"]),
    ("الدوري الهولندي", ["eredivisie", "الهولندي"]),
    ("الدوري البرتغالي", ["primeira", "portugal", "البرتغالي"]),
    ("الدوري التركي", ["super lig", "süper lig", "turkey", "التركي"]),
]

def load(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def write_json(p, obj):
    old = load(p, None)
    if old == obj:
        return False
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return True

def write_text(p, text):
    old = ""
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            old = f.read()
    if old == text:
        return False
    if old:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        os.makedirs("backup_repair_" + stamp, exist_ok=True)
        shutil.copy2(p, os.path.join("backup_repair_" + stamp, os.path.basename(p)))
    parent = os.path.dirname(p)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return True

def num(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        try:
            return float(x)
        except Exception:
            return None
    return None

def parse_date(v):
    if not isinstance(v, str):
        return None
    m = re.search(r"(20\d\d)-(\d{2})-(\d{2})", v)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except Exception:
            return None
    m = re.search(r"(\d{2})[/-](\d{2})[/-](20\d\d)", v)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except Exception:
            return None
    return None

def norm(s):
    s = str(s or "").lower()
    s = s.replace("【entity-vitória sc¦canonical_name=Vitória SC】", "【entity-vitória guimarães¦canonical_name=Vitória Guimarães】").replace("【entity-man utd¦canonical_name=Man Utd】", "manchester united").replace("man city", "manchester city")
    s = re.sub(r"\b(fc|afc|cf|sc|club)\b", " ", s)
    s = re.sub(r"[^0-9a-z\u0600-\u06ff]+", "", s)
    return s

def team_name(v):
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, dict):
        return str(v.get("name") or v.get("team") or v.get("club") or "").strip()
    return ""

def first(item, keys):
    for k in keys:
        if isinstance(item, dict) and item.get(k) not in [None, ""]:
            return item.get(k)
    return None

def item_date(item):
    if not isinstance(item, dict):
        return None
    for k in ["date", "match_date", "fixture_date", "kickoff", "kickoff_date", "datetime", "match_time", "time"]:
        d = parse_date(str(item.get(k) or ""))
        if d:
            return d
    for k, v in item.items():
        if isinstance(v, str) and any(t in k.lower() for t in ["date", "kickoff", "time"]):
            d = parse_date(v)
            if d:
                return d
    return None

def home_away(item):
    if not isinstance(item, dict):
        return "", ""
    home = team_name(first(item, ["home", "home_team", "team1", "homeTeam", "team_home"]))
    away = team_name(first(item, ["away", "away_team", "team2", "awayTeam", "team_away"]))
    return home, away

def score_pair(item):
    if not isinstance(item, dict):
        return None
    pairs = [("home_score", "away_score"), ("home_goals", "away_goals"), ("goals_home", "goals_away"), ("score_home", "score_away"), ("ft_home", "ft_away")]
    for hk, ak in pairs:
        h, a = num(item.get(hk)), num(item.get(ak))
        if h is not None and a is not None:
            return int(h), int(a)
    for k in ["score", "ft_score", "full_time_score", "final_score", "result_score"]:
        v = item.get(k)
        if isinstance(v, str):
            m = re.search(r"(\d+)\s*-\s*(\d+)", v)
            if m:
                return int(m.group(1)), int(m.group(2))
    return None

def league_canonical(raw):
    s = str(raw or "").strip()
    low = s.lower()
    for name, keys in EXPECTED:
        if any(k in low or k in s for k in keys):
            return name
    return s if s else "غير معروف - NEED_SOURCE"

def is_fake_text(s):
    return bool(re.search(r"fake|dummy|test[_ -]?data", str(s or ""), re.I))

def get_list(raw):
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for k in ["matches", "fixtures", "predictions", "history", "results", "data", "items", "response", "news"]:
            if isinstance(raw.get(k), list) and raw[k]:
                return raw[k]
        best = []
        for v in raw.values():
            if isinstance(v, (dict, list)):
                cand = get_list(v)
                if len(cand) > len(best):
                    best = cand
        return best
    return []

for p in ["data/news_updates.json", "data/results_updates.json"]:
    if not os.path.exists(p):
        write_json(p, [])

history = get_list(load("data/history.json", []))
history = [x for x in history if isinstance(x, dict)]
def hist_key(x):
    h, a = home_away(x)
    d = item_date(x)
    return str(d or "") + "|" + norm(h) + "|" + norm(a)
seen_hist = set(hist_key(x) for x in history)

results_updates = get_list(load("data/results_updates.json", []))
results_added = 0
results_rejected = 0
for item in results_updates:
    if not isinstance(item, dict):
        results_rejected += 1
        continue
    d = item_date(item)
    h, a = home_away(item)
    sp = score_pair(item)
    source = str(first(item, ["source", "source_url", "url"]) or "")
    if not d or d > TODAY or not h or not a or not sp or is_fake_text(source):
        results_rejected += 1
        continue
    if not (source.startswith("http") or any(t in source.lower() for t in ["api-football", "football-data", "openligadb", "openfootball", "espn"])):
        results_rejected += 1
        continue
    rec = {"date": d.isoformat(), "league": str(first(item, ["league", "competition", "tournament"]) or ""), "team1": h, "team2": a, "home_goals": sp[0], "away_goals": sp[1], "source": source}
    k = hist_key(rec)
    if k not in seen_hist:
        seen_hist.add(k)
        history.append(rec)
        results_added += 1

history = [x for x in history if item_date(x) and score_pair(x) and not is_fake_text(x.get("source"))]
history.sort(key=lambda x: str(item_date(x)))
write_json("data/history.json", history)

ratings = load("data/ratings.json", {})
if not isinstance(ratings, dict):
    ratings = {}
rating_by_norm = {}
for team, vals in ratings.items():
    if isinstance(vals, dict):
        rating_by_norm[norm(team)] = (team, vals)

elo = {}
for item in sorted(history, key=lambda x: str(item_date(x))):
    h, a = home_away(item)
    sp = score_pair(item)
    if not h or not a or not sp:
        continue
    eh = elo.get(h, 1500.0)
    ea = elo.get(a, 1500.0)
    expected = 1.0 / (1.0 + 10 ** (-((eh + 60.0 - ea) / 400.0)))
    actual = 1.0 if sp[0] > sp[1] else 0.5 if sp[0] == sp[1] else 0.0
    diff = abs(sp[0] - sp[1])
    k = 20.0 * (1.5 if diff >= 4 else 1.25 if diff == 3 else 1.0)
    elo[h] = eh + k * (actual - expected)
    elo[a] = ea + k * ((1.0 - actual) - (1.0 - expected))
elo_out = dict(sorted(((k, round(v, 1)) for k, v in elo.items()), key=lambda x: x[1], reverse=True))
write_json("data/elo.json", elo_out)
elo_by_norm = {norm(k): v for k, v in elo_out.items()}

strength = {}
for team, val in elo_out.items():
    vals = rating_by_norm.get(norm(team), (team, {}))[1]
    strength[team] = {"elo": val, "attack": vals.get("attack", 1.0), "defense": vals.get("defense", 1.0), "played": vals.get("played"), "gf": vals.get("gf"), "ga": vals.get("ga")}
for team, vals in ratings.items():
    if norm(team) not in elo_by_norm and isinstance(vals, dict):
        strength[team] = {"elo": 1500.0, "attack": vals.get("attack", 1.0), "defense": vals.get("defense", 1.0), "played": vals.get("played"), "gf": vals.get("gf"), "ga": vals.get("ga"), "note": "no history elo"}
write_json("data/team_strength_2027.json", strength)

scored = [score_pair(x) for x in history if score_pair(x)]
avg_home = round(sum(x[0] for x in scored) / len(scored), 3) if scored else 1.477
avg_away = round(sum(x[1] for x in scored) / len(scored), 3) if scored else 1.135

pending_raw = get_list(load("data/pending.json", []))
finished_raw = get_list(load("data/finished_moved.json", []))
past_raw = get_list(load("data/past_no_score.json", []))
pending, finished, past_no_score = [], [], []
finished_keys = set()
for x in finished_raw + past_raw:
    if isinstance(x, dict):
        finished_keys.add(hist_key(x))
for item in pending_raw:
    if not isinstance(item, dict):
        continue
    d = item_date(item)
    k = hist_key(item)
    if k in seen_hist or (d and d < TODAY and score_pair(item)):
        if k not in finished_keys:
            finished.append(item)
            finished_keys.add(k)
    elif d and d < TODAY and not score_pair(item):
        if k not in finished_keys:
            past_no_score.append(item)
            finished_keys.add(k)
    else:
        pending.append(item)
for x in finished_raw:
    if isinstance(x, dict) and x not in finished:
        finished.append(x)
for x in past_raw:
    if isinstance(x, dict) and x not in past_no_score:
        past_no_score.append(x)
write_json("data/pending.json", pending)
write_json("data/finished_moved.json", finished)
write_json("data/past_no_score.json", past_no_score)

news_raw = get_list(load("data/news_updates.json", []))
news = []
news_rejected = 0
for item in news_raw:
    if not isinstance(item, dict):
        news_rejected += 1
        continue
    source = str(first(item, ["source_url", "source", "url"]) or "")
    title = str(first(item, ["title", "headline", "text", "news"]) or "")
    d = item_date(item)
    if not source.startswith("http") or not title or not d or is_fake_text(source):
        news_rejected += 1
        continue
    news.append({"date": d.isoformat(), "team": str(item.get("team") or ""), "league": str(item.get("league") or ""), "title": title, "source_url": source, "impact_home": num(item.get("impact_home")) or 0.0, "impact_away": num(item.get("impact_away")) or 0.0})

BLACK = ["fake", "broken", "quarantine", "unverified", "no_confirmed", "backup", "prediction_log", "agents", "context", "brain", "daily", "learning", "ratings", "elo", "history", "finished", "past_no_score", "news_updates", "results_updates", "team_strength", "summary", "live_state"]
def walk(x, depth=0):
    if depth > 7:
        return
    if isinstance(x, dict):
        h, a = home_away(x)
        if h and a and item_date(x):
            yield x
        for k, v in x.items():
            if k in ["opinions", "news"]:
                continue
            yield from walk(v, depth + 1)
    elif isinstance(x, list):
        for item in x:
            yield from walk(item, depth + 1)

fixtures = {}
source_counts = {}
for path in sorted(glob.glob("data/*.json")):
    name = os.path.basename(path).lower()
    if any(t in name for t in BLACK):
        continue
    try:
        if os.path.getsize(path) > 15000000:
            continue
    except Exception:
        continue
    raw = load(path, None)
    if raw is None:
        continue
    for item in walk(raw):
        d = item_date(item)
        h, a = home_away(item)
        if not d or d < TODAY or d > TARGET_END or not h or not a:
            continue
        if hist_key(item) in seen_hist:
            continue
        league_raw = str(first(item, ["league", "leagueAr", "competition", "tournament"]) or "")
        league = league_canonical(league_raw)
        source = str(first(item, ["source", "source_url", "url"]) or "")
        source_file = str(item.get("source_file") or path)
        verified = bool(item.get("verified")) or source.startswith("http") or any(t in source.lower() for t in ["api-football", "football-data", "openligadb", "openfootball", "espn"])
        if is_fake_text(source) or is_fake_text(source_file):
            continue
        evidence = str(first(item, ["evidenceAr", "evidenceEn", "evidence"]) or "")
        quality = (4 if verified else 0) + (2 if evidence else 0) + (1 if "NEED_SOURCE" not in league else 0) + (2 if os.path.basename(source_file) in ["matches.json", "sigma_matches.json", "pending.json"] else 0)
        key = d.isoformat() + "|" + norm(h) + "|" + norm(a)
        rec = {"date": d.isoformat(), "league": league, "league_raw": league_raw, "home": h, "away": a, "source": source, "source_file": source_file, "verified": verified, "evidence": evidence[:300], "lineup_confirmed": bool(item.get("lineup_confirmed")), "_quality": quality}
        if key not in fixtures or quality > fixtures[key]["_quality"]:
            fixtures[key] = rec
            source_counts[source_file] = source_counts.get(source_file, 0) + 1

def clamp(x, lo, hi):
    return max(lo, min(hi, x))

def pois(k, lam):
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

matches = []
for fx in sorted(fixtures.values(), key=lambda x: (x["date"], x["league"], x["home"])):
    d = parse_date(fx["date"])
    home, away = fx["home"], fx["away"]
    elo_h = elo_by_norm.get(norm(home), 1500.0)
    elo_a = elo_by_norm.get(norm(away), 1500.0)
    rh = rating_by_norm.get(norm(home), (home, {}))[1]
    ra = rating_by_norm.get(norm(away), (away, {}))[1]
    att_h = clamp(num(rh.get("attack")) or 1.0, 0.5, 1.8)
    def_h = clamp(num(rh.get("defense")) or 1.0, 0.5, 1.8)
    att_a = clamp(num(ra.get("attack")) or 1.0, 0.5, 1.8)
    def_a = clamp(num(ra.get("defense")) or 1.0, 0.5, 1.8)
    attached = []
    impact_h = 0.0
    impact_a = 0.0
    for n in news:
        nd = parse_date(n["date"])
        if not nd or nd > d or nd < d - timedelta(days=14):
            continue
        text = (n["title"] + " " + n["team"] + " " + n["league"]).lower()
        if home.lower() in text or away.lower() in text or fx["league"].lower() in text or norm(n["team"]) in [norm(home), norm(away)]:
            attached.append(n)
            impact_h += n["impact_home"]
            impact_a += n["impact_away"]
    impact_h = clamp(impact_h, -0.15, 0.15)
    impact_a = clamp(impact_a, -0.15, 0.15)
    elo_factor = clamp(math.exp((elo_h + 60.0 - elo_a) / 1200.0), 0.85, 1.18)
    lam_h = clamp(avg_home * att_h * def_a * elo_factor * (1.0 + impact_h), 0.25, 3.8)
    lam_a = clamp(avg_away * att_a * def_h / elo_factor * (1.0 + impact_a), 0.2, 3.4)
    p_home = p_draw = p_away = p_over15 = p_over25 = p_under35 = p_btts = total = 0.0
    best_score, best_p = "1-1", -1.0
    for i in range(9):
        for j in range(9):
            p = pois(i, lam_h) * pois(j, lam_a)
            total += p
            if i > j:
                p_home += p
            elif i == j:
                p_draw += p
            else:
                p_away += p
            if i + j >= 2:
                p_over15 += p
            if i + j >= 3:
                p_over25 += p
            if i + j <= 3:
                p_under35 += p
            if i > 0 and j > 0:
                p_btts += p
            if p > best_p:
                best_p, best_score = p, str(i) + "-" + str(j)
    def pct(x):
        return round(100.0 * x / total, 1) if total else 0.0
    probs = {"home": pct(p_home), "draw": pct(p_draw), "away": pct(p_away), "over_1_5": pct(p_over15), "over_2_5": pct(p_over25), "under_3_5": pct(p_under35), "btts": pct(p_btts)}
    confidence = max(probs["home"], probs["draw"], probs["away"])
    win_label = "فوز " + home if probs["home"] == confidence else "تعادل" if probs["draw"] == confidence else "فوز " + away
    candidates = [(win_label, confidence), ("Over 1.5", probs["over_1_5"]), ("Under 3.5", probs["under_3_5"])]
    best_label, best_prob = max(candidates, key=lambda x: x[1])
    if not fx["verified"]:
        decision = "NEED_SOURCE - توقع مش رهان"
    elif confidence < 65:
        decision = "ABSTAIN"
    elif best_prob >= 85 and fx["lineup_confirmed"]:
        decision = "قوي - يحتاج مراجعة أخيرة"
    else:
        decision = "توقع مش رهان آمن"
    opinions = [
        {"agent": "سيجما", "text": "النتيجة الأقرب " + best_score + "، أعلى احتمال " + win_label + " بنسبة " + str(confidence) + "%", "reason": "Elo " + home + " " + str(round(elo_h)) + " مقابل " + away + " " + str(round(elo_a))},
        {"agent": "بواسون", "text": "Lambda " + str(round(lam_h, 2)) + " - " + str(round(lam_a, 2)) + "، Over 2.5 بنسبة " + str(probs["over_2_5"]) + "%", "reason": "متوسط أهداف التاريخ " + str(avg_home) + " للبيت و " + str(avg_away) + " للضيف"},
        {"agent": "هجوم ودفاع", "text": "هجوم " + str(att_h) + "/" + str(att_a) + "، دفاع " + str(def_h) + "/" + str(def_a), "reason": "من ratings.json، والدفاع الأعلى يعني استقبال أكثر"},
        {"agent": "الداتا", "text": "المصدر " + fx["source_file"] + ("، موثق" if fx["verified"] else "، غير موثق NEED_SOURCE"), "reason": "مفيش تشكيل أو كورنرز مؤكدة من غير مصدر"},
        {"agent": "الأخبار", "text": ("أخبار موثقة مربوطة: " + " | ".join(n["title"] for n in attached[:3])) if attached else "NEED_SOURCE", "reason": "الأخبار من غير رابط مصدر بتترفض ومش بتغير النسبة"},
        {"agent": "جمهور وصحافة وسوشيال", "text": ("دليل محفوظ في الملف: " + fx["evidence"][:160]) if fx["evidence"] else "NEED_SOURCE", "reason": "مش هنخترع رأي جمهور أو صحافة أو سوشيال"},
        {"agent": "الذهب", "text": "NO GOLD", "reason": "الذهب يحتاج 85% على الأقل وماتش موثق وتشكيل مؤكد"},
        {"agent": "البرنامج", "text": decision, "reason": "الأضمن حسابيا " + best_label + " بنسبة " + str(best_prob) + "%"},
    ]
    matches.append({"date": fx["date"], "league": fx["league"], "league_raw": fx["league_raw"], "home": home, "away": away, "source": fx["source"], "source_file": fx["source_file"], "verified": fx["verified"], "evidence": fx["evidence"], "lineup_confirmed": fx["lineup_confirmed"], "lineups": "مؤكدة" if fx["lineup_confirmed"] else "NEED_SOURCE", "corners": "NEED_SOURCE", "prediction": best_score, "confidence": confidence, "probabilities": probs, "lambda": {"home": round(lam_h, 3), "away": round(lam_a, 3)}, "elo": {"home": round(elo_h, 1), "away": round(elo_a, 1)}, "best_safe": {"label": best_label, "probability": best_prob}, "decision": decision, "news": attached, "opinions": opinions})

leagues = {}
by_year = {}
for m in matches:
    leagues[m["league"]] = leagues.get(m["league"], 0) + 1
    y = m["date"][:4]
    by_year[y] = by_year.get(y, 0) + 1
missing = [name for name, keys in EXPECTED if name not in leagues]
old_pred = load("data/predictions_next_year.json", {}) or {}
generated_at = old_pred.get("generated_at") if old_pred.get("matches") == matches and old_pred.get("leagues") == leagues else datetime.now().isoformat(timespec="seconds")
pred = {"generated_at": generated_at, "today": TODAY.isoformat(), "target_end": TARGET_END.isoformat(), "count": len(matches), "by_year": by_year, "leagues": leagues, "missing_leagues_need_source": missing, "verified_count": sum(1 for m in matches if m["verified"]), "need_source_count": sum(1 for m in matches if not m["verified"]), "matches": matches}
write_json("data/predictions_next_year.json", pred)
write_json("data/predictions_2027.json", pred)
summary = {"generated_at": generated_at, "count": len(matches), "by_year": by_year, "leagues": leagues, "missing_leagues_need_source": missing, "verified_count": pred["verified_count"], "need_source_count": pred["need_source_count"], "history_count": len(history), "elo_teams": len(elo_out), "pending_count": len(pending), "past_no_score_count": len(past_no_score), "results_added": results_added, "results_rejected": results_rejected, "news_attached_matches": sum(1 for m in matches if m["news"]), "news_rejected": news_rejected}
write_json("data/predictions_2027_summary.json", summary)

stats = load("data/learning_stats.json", {}) or {}
old_history_count = stats.get("history_count")
stats["history_count"] = len(history)
stats["teams_learned_repair"] = len(elo_out)
if len(elo_out) > (num(stats.get("teams_learned")) or 0):
    stats["teams_learned"] = len(elo_out)
stats["avg_home"] = avg_home
stats["avg_away"] = avg_away
stats["scored_matches_repair"] = len(scored)
if old_history_count != len(history):
    stats["previous_last_learned"] = stats.get("last_learned")
    stats["last_learned"] = datetime.now().isoformat(timespec="seconds")
    stats["repaired_at"] = stats["last_learned"]
stats["repair_source"] = "real history + verified results_updates, fake excluded"
write_json("data/learning_stats.json", stats)

state_core = {"history_count": len(history), "elo_teams": len(elo_out), "pending_count": len(pending), "past_no_score_count": len(past_no_score), "predictions_count": len(matches), "by_year": by_year, "leagues": leagues, "missing_leagues_need_source": missing}
data_hash = hashlib.sha256(json.dumps(state_core, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
old_state = load("data/sigma_live_state.json", {}) or {}
updated_at = old_state.get("updated_at") if old_state.get("data_hash") == data_hash else datetime.now().isoformat(timespec="seconds")
state = dict(state_core)
state["data_hash"] = data_hash
state["updated_at"] = updated_at
state["auto_update"] = "sigma_auto_update_2027.py every 3 hours by GitHub Actions"
write_json("data/sigma_live_state.json", state)

HTML = r"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>سيجما 2027</title>
<style>
body{margin:0;background:#070b14;color:#eef4ff;font-family:system-ui,sans-serif}
header{position:sticky;top:0;background:#0b1220;padding:14px;border-bottom:1px solid #22304d;z-index:2}
h1{margin:0 0 8px;font-size:24px}.sub{color:#a9bad3;font-size:14px;line-height:1.7}
.controls{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px}
input,select{width:100%;box-sizing:border-box;padding:11px;border-radius:10px;border:1px solid #2b3d5f;background:#101a2c;color:#fff}
main{padding:12px;max-width:900px;margin:auto}.card{background:#101a2c;border:1px solid #22304d;border-radius:16px;padding:14px;margin:0 0 12px}
.meta{color:#9fb3cf;font-size:13px}.teams{font-size:19px;font-weight:800;margin:7px 0}.score{color:#ffd166;font-weight:800}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin:10px 0}.box{background:#0b1220;border-radius:10px;padding:8px;text-align:center;font-size:13px}
.best{color:#7CFC9A;font-weight:700}.decision{color:#ffb3b3;font-weight:700}details{margin-top:10px}summary{cursor:pointer;color:#8ec5ff;font-weight:700}
.op{border-top:1px solid #22304d;padding:8px 0;line-height:1.7}.op b{color:#ffd166}.reason{color:#a9bad3;font-size:13px}
a{color:#8ec5ff}
</style>
</head>
<body>
<header>
<h1>سيجما - السنة الجاية</h1>
<div class="sub" id="summary">جاري التحميل</div>
<div class="controls">
<input id="q" placeholder="ابحث عن فريق">
<select id="league"><option value="">كل الدوريات</option></select>
<select id="decision"><option value="">كل القرارات</option><option>ABSTAIN</option><option>NEED_SOURCE - توقع مش رهان</option><option>توقع مش رهان آمن</option></select>
<a href="index.html">رجوع لسيجما</a>
</div>
</header>
<main id="app"></main>
<script>
let DATA={matches:[],leagues:{},missing_leagues_need_source:[]};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function render(){
 const q=document.getElementById('q').value.trim().toLowerCase();
 const league=document.getElementById('league').value;
 const decision=document.getElementById('decision').value;
 const rows=DATA.matches.filter(m=>(!league||m.league===league)&&(!decision||m.decision===decision)&&(!q||(m.home+' '+m.away+' '+m.league).toLowerCase().includes(q)));
 document.getElementById('app').innerHTML=rows.length?rows.map(m=>`
 <article class="card">
  <div class="meta">${esc(m.date)} - ${esc(m.league)} - ${m.verified?'ماتش موثق':'NEED_SOURCE'}</div>
  <div class="teams">${esc(m.home)} ضد ${esc(m.away)}</div>
  <div>النتيجة الأقرب <span class="score">${esc(m.prediction)}</span> - الثقة ${esc(m.confidence)}%</div>
  <div class="grid">
   <div class="box">بيت<br><b>${esc(m.probabilities.home)}%</b></div>
   <div class="box">تعادل<br><b>${esc(m.probabilities.draw)}%</b></div>
   <div class="box">ضيف<br><b>${esc(m.probabilities.away)}%</b></div>
   <div class="box">BTTS<br><b>${esc(m.probabilities.btts)}%</b></div>
   <div class="box">Over 1.5<br><b>${esc(m.probabilities.over_1_5)}%</b></div>
   <div class="box">Over 2.5<br><b>${esc(m.probabilities.over_2_5)}%</b></div>
   <div class="box">Under 3.5<br><b>${esc(m.probabilities.under_3_5)}%</b></div>
   <div class="box">Elo<br><b>${esc(Math.round(m.elo.home))} - ${esc(Math.round(m.elo.away))}</b></div>
  </div>
  <div class="best">الأضمن حسابيا: ${esc(m.best_safe.label)} - ${esc(m.best_safe.probability)}%</div>
  <div class="decision">${esc(m.decision)}</div>
  <details><summary>كل الآراء والأسباب</summary>
   ${m.opinions.map(o=>`<div class="op"><b>${esc(o.agent)}:</b> ${esc(o.text)}<div class="reason">السبب: ${esc(o.reason)}</div></div>`).join('')}
  </details>
 </article>`).join(''):'<div class="card">مفيش ماتشات مطابقة. الدوريات الناقصة محتاجة مصدر حقيقي، ومش هنخترع ماتشات.</div>';
}
fetch('data/predictions_next_year.json?ts='+Date.now()).then(r=>r.json()).then(d=>{
 DATA=d;
 document.getElementById('summary').textContent='الماتشات: '+d.count+' - موثق: '+d.verified_count+' - NEED_SOURCE: '+d.need_source_count+' - دوريات ناقصة: '+(d.missing_leagues_need_source||[]).join('، ');
 const sel=document.getElementById('league');
 Object.keys(d.leagues||{}).sort().forEach(x=>{const o=document.createElement('option');o.value=x;o.textContent=x+' ('+d.leagues[x]+')';sel.appendChild(o)});
 render();
}).catch(e=>{document.getElementById('summary').textContent='مش قادر أقرا data/predictions_next_year.json';});
['q','league','decision'].forEach(id=>document.getElementById(id).addEventListener('input',render));
</script>
</body>
</html>
"""
write_text("sigma_2027.html", HTML)

WORKFLOW = r"""name: Sigma Auto Update 2027
on:
  schedule:
    - cron: "0 */3 * * *"
  workflow_dispatch:
permissions:
  contents: write
concurrency:
  group: sigma-auto-update-2027
  cancel-in-progress: false
jobs:
  update:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Recalculate Sigma from real data
        run: python3 sigma_auto_update_2027.py
      - name: Commit only Sigma data
        run: |
          git config user.name "Sigma Auto Update"
          git config user.email "actions@users.noreply.github.com"
          git add data/elo.json data/team_strength_2027.json data/predictions_next_year.json data/predictions_2027.json data/predictions_2027_summary.json data/history.json data/pending.json data/finished_moved.json data/past_no_score.json data/learning_stats.json data/sigma_live_state.json sigma_2027.html
          if git diff --cached --quiet; then
            echo "No real data change"
          else
            git commit -m "Sigma auto update: real results, news and next year predictions"
            git push
          fi
"""
pass  # AUTO_WF_OFF merged workflow managed separately

print("ELO TEAMS:", len(elo_out))
print("HISTORY:", len(history), "RESULTS ADDED:", results_added, "RESULTS REJECTED:", results_rejected)
print("PENDING:", len(pending), "FINISHED:", len(finished), "PAST NO SCORE:", len(past_no_score))
print("FIXTURES FOUND:", len(matches), "BY YEAR:", by_year)
print("LEAGUES:", leagues)
print("VERIFIED:", pred["verified_count"], "NEED SOURCE:", pred["need_source_count"])
print("MISSING LEAGUES NEED_SOURCE:", missing)
print("NEWS ATTACHED MATCHES:", summary["news_attached_matches"], "NEWS REJECTED:", news_rejected)
print("DONE - NO DELETE - NO PUSH")
