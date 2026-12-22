import json, collections, re, unicodedata, math, csv, os
from datetime import date

d = json.load(open("data/predictions_2027_clean.json", encoding="utf-8"))
ms = d["matches"]
try:
    _live = json.load(open("data/fixtures_live.json", encoding="utf-8"))
except Exception:
    _live = []
from datetime import datetime as _dt, timezone as _tz, timedelta as _td
_today = (_dt.now(_tz.utc) + _td(hours=2)).date().isoformat()
_live_added = 0
for _r in _live:
    if not isinstance(_r, dict):
        continue
    _date = str(_r.get("date") or "")
    _status = str(_r.get("status") or "").lower()
    if _date < _today or _status in ("finished", "played", "ft", "full_time", "ended", "complete", "completed"):
        continue
    _src = str(_r.get("source") or "")
    if _src.startswith("pitchapi"):
        _tier = "SOURCE_NAMED_PITCHAPI"
    elif ("esp" + "n") in _src.lower():
        _tier = "SOURCE_NAMED_" + "ESP" + "N"
    elif "football-data" in _src.lower():
        _tier = "SOURCE_NAMED_FOOTBALL_DATA"
    elif "openligadb" in _src.lower():
        _tier = "SOURCE_NAMED_OPENLIGADB"
    elif "openfootball" in _src.lower():
        _tier = "SOURCE_NAMED_OPENFOOTBALL"
    else:
        _tier = "NEED_SOURCE"
    ms.append({
        "date": _date,
        "time": str(_r.get("time") or ""),
        "league": str(_r.get("league") or ""),
        "league_raw": str(_r.get("league") or ""),
        "league_clean": str(_r.get("league") or "").strip(),
        "home": str(_r.get("home") or _r.get("team1") or ""),
        "away": str(_r.get("away") or _r.get("team2") or ""),
        "source": _src,
        "source_file": "data/fixtures_live.json",
        "source_tier": _tier,
        "source_priority": 130,
        "verified": bool(_r.get("verified")),
        "lineup_confirmed": bool(_r.get("lineup_confirmed")),
        "evidence": _src,
    })
    _live_added += 1
print("LIVE_FIXTURES_ADDED", _live_added, "today", _today)
LEAGUE_AR = {
    "Egyptian "+"Premier League": "الدوري المصري",
    "Saudi "+"Pro League": "الدوري السعودي",
    "Turkish "+"Super Lig": "الدوري التركي",
    "UE"+"FA Europa League": "الدوري الأوروبي",
    "UE"+"FA Conference League": "دوري المؤتمر الأوروبي",
    "English Premier League": "الدوري الإنجليزي",
    "English Championship": "التشامبيونشيب",
    "Italian Serie A": "الدوري الإيطالي",
    "Spanish La Liga": "الدوري الإسباني",
    "German Bundesliga": "الدوري الألماني",
    "German 2. Bundesliga": "الألماني درجة تانية",
    "Portuguese Primeira Liga": "الدوري البرتغالي",
    "French Ligue 1": "الدوري الفرنسي",
    "Dutch Eredivisie": "الدوري الهولندي",
    "UEFA Champions League": "دوري أبطال أوروبا",
    "CAF Champions League": "دوري أبطال أفريقيا",
    "CAF Confederation Cup": "الكونفدرالية الأفريقية",
}

def norm(s):
    s = str(s).lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.replace("man city", "manchester city").replace("man utd", "manchester united")
    s = s.replace("fc bayern munchen", "bayern munich").replace("bayern munchen", "bayern munich")
    s = re.sub(r"[^0-9a-z]+", " ", s)
    s = s.replace("vitoria sc", "vitoria guimaraes")
    stop = {"fc", "afc", "cf", "cfc", "sc", "club", "sv", "tsg", "fsv", "vfl", "ac", "as", "ss", "us", "acf", "calcio", "1913", "1"}
    s = " ".join(x for x in s.split() if x not in stop)
    alias = {"newcastle united": "newcastle", "tottenham hotspur": "tottenham", "brighton hove albion": "brighton", "west ham united": "west ham", "leeds united": "leeds", "wolverhampton wanderers": "wolverhampton", "wolves": "wolverhampton"}
    return alias.get(s, s)

def priority(m):
    p = 50 if m.get("source_tier") != "NEED_SOURCE" else 0
    f = m.get("source_file", "")
    if f.endswith("fixtures_live.json"): p += 60
    if str(m.get("source", "")).startswith("pitchapi"): p += 5
    elif f.endswith("all_matches_v3.json"): p += 40
    elif f.endswith("pending.json"): p += 35
    elif f.endswith("sigma_bulk_predictions.json"): p += 30
    elif f.endswith("matches.json"): p += 10
    return p

for m in ms:
    _lc = m.get("league_clean", "").strip()
    if "canonical_name=" in _lc and "entity-" in _lc:
        _lc = _lc.split("entity-", 1)[1].split("¦", 1)[0].strip()
    m["_league"] = _lc
    _k = lambda s: " ".join(w for w in "".join(c if c.isalpha() else " " for c in norm(s).lower()).split() if w not in {"fc", "sv", "sc", "cf", "afc"})
    m["_nh"], m["_na"] = _k(m.get("home", "")), _k(m.get("away", ""))
    m["_d"] = date.fromisoformat(m["date"])

kept, dups = [], []
for m in sorted(ms, key=lambda x: -priority(x)):
    dup = any(k["_league"] == m["_league"] and k["_nh"] == m["_nh"] and k["_na"] == m["_na"] and abs((m["_d"] - k["_d"]).days) <= 2 for k in kept)
    (dups if dup else kept).append(m)
kept.sort(key=lambda x: (x["date"], x["_league"], x["home"]))

# Elo
elo = {}

def add_elo(name, value):
    try:
        v = float(value)
    except:
        return
    if name and 500 <= v <= 3500:
        elo[norm(name)] = v

def walk_elo(o):
    if isinstance(o, dict):
        name = o.get("team") or o.get("name") or o.get("club")
        for key in ["rating", "elo", "value", "score", "points"]:
            if name and isinstance(o.get(key), (int, float)):
                add_elo(name, o[key])
                break
        for k, v in o.items():
            if isinstance(v, (int, float)):
                add_elo(k, v)
            else:
                walk_elo(v)
    elif isinstance(o, list):
        for x in o:
            walk_elo(x)

try:
    walk_elo(json.load(open("data/elo.json", encoding="utf-8")))
except:
    pass

elo_items = [(k, set(k.split()), v) for k, v in elo.items()]

def lookup(table_items, table, team):
    n = norm(team)
    if n in table:
        return table[n]
    tokens = set(n.split())
    best, best_score = None, 0
    for key, kt, value in table_items:
        overlap = len(tokens & kt)
        if overlap and (tokens <= kt or kt <= tokens):
            score = overlap * 10 - abs(len(tokens) - len(kt))
            if score > best_score:
                best, best_score = value, score
    return best

# History stats
stats = {}
history_matches = 0
total_goals = 0

def add_result(home, away, hg, ag):
    global history_matches, total_goals
    try:
        hg, ag = int(float(hg)), int(float(ag))
    except:
        return
    if not home or not away or not (0 <= hg <= 15 and 0 <= ag <= 15):
        return
    for team, gf, ga in [(home, hg, ag), (away, ag, hg)]:
        row = stats.setdefault(norm(team), [0, 0, 0])
        row[0] += 1
        row[1] += gf
        row[2] += ga
    history_matches += 1
    total_goals += hg + ag

def row_get(row, names):
    low = {str(k).lower(): v for k, v in row.items()}
    for n in names:
        if low.get(n) not in [None, ""]:
            return low[n]
    return None

def parse_row(row):
    if not isinstance(row, dict):
        return
    home = row_get(row, ["home", "home_team", "team1", "hometeam", "home_name"])
    away = row_get(row, ["away", "away_team", "team2", "awayteam", "away_name"])
    hg = row_get(row, ["home_goals", "hg", "home_score", "score_home", "goals_home", "fthg"])
    ag = row_get(row, ["away_goals", "ag", "away_score", "score_away", "goals_away", "ftag"])
    if hg is None or ag is None:
        score = row_get(row, ["score", "result", "ft", "full_time", "final_score"])
        found = re.search(r"(\d+)\s*[-:]\s*(\d+)", str(score or ""))
        if found:
            hg, ag = found.groups()
    add_result(home, away, hg, ag)

for path in ["data/sigma_history_merged.csv", "data/sigma_history.csv", "data/history.csv", "data/results.csv"]:
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="ignore", newline="") as f:
            for row in csv.DictReader(f):
                parse_row(row)
        if history_matches >= 50:
            break

if history_matches < 50:
    def collect_lists(o, out):
        if isinstance(o, list):
            out.append(o)
            for x in o[:30]:
                collect_lists(x, out)
        elif isinstance(o, dict):
            for v in o.values():
                collect_lists(v, out)

    for path in ["data/history.json", "data/sigma_history.json", "data/results.json", "data/matches_history.json"]:
        if not os.path.exists(path):
            continue
        try:
            lists = []
            collect_lists(json.load(open(path, encoding="utf-8")), lists)
            for rows in sorted(lists, key=len, reverse=True)[:5]:
                before = history_matches
                for row in rows:
                    parse_row(row)
                if history_matches - before >= 50:
                    break
        except:
            pass
        if history_matches >= 50:
            break

stats_items = [(k, set(k.split()), v) for k, v in stats.items()]
league_avg = total_goals / (2 * history_matches) if history_matches else 1.35

def getf(m, names):
    for n in names:
        if m.get(n) not in [None, "", [], {}]:
            return m[n]
    for box in ["probs", "baseProbs", "prediction", "predictions", "model"]:
        b = m.get(box)
        if isinstance(b, dict):
            for n in names:
                if b.get(n) not in [None, "", [], {}]:
                    return b[n]
    return None

def poisson(k, lam):
    return math.exp(-lam) * lam**k / math.factorial(k)

try:
    SIGMA_RHO = float(json.load(open("data/sigma_learning.json", encoding="utf-8")).get("best_rho") or 0)
except Exception:
    SIGMA_RHO = 0.0
SIGMA_RHO = max(-0.2, min(0.2, SIGMA_RHO))

def sigma_tau(i, j, lam_h, lam_a):
    if i == 0 and j == 0:
        return max(0.05, 1 - lam_h * lam_a * SIGMA_RHO)
    if i == 0 and j == 1:
        return max(0.05, 1 + lam_h * SIGMA_RHO)
    if i == 1 and j == 0:
        return max(0.05, 1 + lam_a * SIGMA_RHO)
    if i == 1 and j == 1:
        return max(0.05, 1 - SIGMA_RHO)
    return 1.0

def expected_goals(home, away, eh, ea, sh, sa):
    if sh and sa and sh[0] >= 3 and sa[0] >= 3:
        atk_h = (sh[1] + league_avg * 5) / (sh[0] + 5)
        def_h = (sh[2] + league_avg * 5) / (sh[0] + 5)
        atk_a = (sa[1] + league_avg * 5) / (sa[0] + 5)
        def_a = (sa[2] + league_avg * 5) / (sa[0] + 5)
        lam_h = league_avg + (atk_h * def_a / league_avg * 1.12 - league_avg) * 0.72
        lam_a = league_avg + (atk_a * def_h / league_avg * 0.92 - league_avg) * 0.72
        lam_h = max(0.25, min(3.40, lam_h))
        lam_a = max(0.20, min(3.20, lam_a))
        _tot = lam_h + lam_a
        if _tot > 4.60:
            lam_h *= 4.60 / _tot
            lam_a *= 4.60 / _tot
        return lam_h, lam_a, "الحساب من أهداف الفريقين في النتائج التاريخية"

    if eh is not None and ea is not None:
        supremacy = max(-1.6, min(1.6, (eh - ea) / 180))
        lam_h = max(0.25, (2.65 + supremacy) / 2 + 0.18)
        lam_a = max(0.20, (2.65 - supremacy) / 2 - 0.08)
        return lam_h, lam_a, "الحساب من فرق Elo وأفضلية الأرض"

    return None, None, "لا توجد بيانات Elo أو تاريخ كفاية للفريقين"

def choice_probs(lam_h, lam_a):
    lam_h = max(0.2, min(4.2, lam_h))
    lam_a = max(0.2, min(4.2, lam_a))
    total = lam_h + lam_a
    ph = pd = pa = o15 = o25 = u25 = u35 = 0.0
    for i in range(11):
        for j in range(11):
            p = poisson(i, lam_h) * poisson(j, lam_a) * sigma_tau(i, j, lam_h, lam_a)
            if i > j:
                ph += p
            elif i == j:
                pd += p
            else:
                pa += p
            if i + j >= 2:
                o15 += p
            if i + j >= 3:
                o25 += p
            if i + j <= 2:
                u25 += p
            if i + j <= 3:
                u35 += p
    _prob_mass = ph + pd + pa
    if _prob_mass > 0:
        ph, pd, pa, o15, o25, u25, u35 = [x / _prob_mass for x in (ph, pd, pa, o15, o25, u25, u35)]
    return ph, pd, pa, o15, o25, u25, u35, total, lam_h, lam_a

def win_choices(home, away, ph, pd, pa, elo_text, xg_text):
    return [
        {"label": f"فوز {home}", "prob": round(ph * 100, 1), "kind": "win", "reason": xg_text + elo_text},
        {"label": f"فوز {away}", "prob": round(pa * 100, 1), "kind": "win", "reason": xg_text + elo_text},
        {"label": "تعادل", "prob": round(pd * 100, 1), "kind": "win", "reason": xg_text + " الفريقين قريبين في التوقع."},
        {"label": f"فرصة مزدوجة {home} أو تعادل", "prob": round((ph + pd) * 100, 1), "kind": "dc", "reason": "بيغطي فوز صاحب الأرض أو التعادل، فهو أأمن من الفوز الصريح." + elo_text},
        {"label": f"فرصة مزدوجة {away} أو تعادل", "prob": round((pa + pd) * 100, 1), "kind": "dc", "reason": "بيغطي فوز الضيف أو التعادل، فهو أأمن من الفوز الصريح." + elo_text},
    ]

def goal_choices(total, o15, o25, u25, u35):
    return [
        {"label": "أكثر من 1.5 هدف", "prob": round(o15 * 100, 1), "kind": "goals", "reason": f"مجموع الأهداف المتوقعة {total:.2f}، وخط 1.5 أأمن من 2.5."},
        {"label": "أكثر من 2.5 هدف", "prob": round(o25 * 100, 1), "kind": "goals", "reason": f"مجموع الأهداف المتوقعة {total:.2f}، والماتش شكله مفتوح."},
        {"label": "أقل من 3.5 هدف", "prob": round(u35 * 100, 1), "kind": "goals", "reason": f"مجموع الأهداف المتوقعة {total:.2f}، وخط 3.5 بيدي مساحة أمان."},
        {"label": "أقل من 2.5 هدف", "prob": round(u25 * 100, 1), "kind": "goals", "reason": f"مجموع الأهداف المتوقعة {total:.2f}، والماتش شكله مقفول."},
    ]

def build_choices(home, away, lam_h, lam_a, eh, ea):
    if lam_h is None or lam_a is None:
        return []
    ph, pd, pa, o15, o25, u25, u35, total, lam_h, lam_a = choice_probs(lam_h, lam_a)
    elo_text = ""
    if eh is not None and ea is not None:
        strong = home if eh >= ea else away
        elo_text = f" Elo أعلى عند {strong} بفرق {abs(int(eh - ea))}."
    xg_text = f"الأهداف المتوقعة {lam_h:.2f} مقابل {lam_a:.2f}."
    choices = win_choices(home, away, ph, pd, pa, elo_text, xg_text)
    choices += goal_choices(total, o15, o25, u25, u35)
    choices += all_market_choices(home, away, lam_h, lam_a)
    uniq = {}
    for c in choices:
        k = c["label"]
        if k not in uniq or c["prob"] > uniq[k]["prob"]:
            uniq[k] = c
    choices = list(uniq.values())
    ai_grade_choices(choices, eh, ea, home, away)
    choices.sort(key=lambda x: (-x.get("ai_score", 0), -x["prob"]))
    return choices[:12]

def all_market_choices(home, away, lam_h, lam_a):
    cells = [(i, j, poisson(i, lam_h) * poisson(j, lam_a) * sigma_tau(i, j, lam_h, lam_a)) for i in range(9) for j in range(9)]
    total = sum(p for _, _, p in cells) or 1
    cells = [(i, j, p / total) for i, j, p in cells]
    P = lambda fn: sum(p for i, j, p in cells if fn(i, j))
    out = []
    def add(label, prob, kind):
        pct = round(prob * 100, 1)
        if 1 <= pct <= 99.5:
            out.append({"label": label, "prob": pct, "kind": kind, "reason": f"من توزيع الأهداف المتوقع {lam_h:.2f} مقابل {lam_a:.2f}."})
    rows = [
        ("الفريقان يسجلان: نعم", P(lambda i, j: i > 0 and j > 0), "btts"),
        ("الفريقان يسجلان: لا", P(lambda i, j: i == 0 or j == 0), "btts"),
        (f"هدف على الأقل من {home}", P(lambda i, j: i >= 1), "team_goals"),
        (f"هدفان على الأقل من {home}", P(lambda i, j: i >= 2), "team_goals"),
        (f"هدف على الأقل من {away}", P(lambda i, j: j >= 1), "team_goals"),
        (f"هدفان على الأقل من {away}", P(lambda i, j: j >= 2), "team_goals"),
        ("أكثر من 0.5 هدف", P(lambda i, j: i + j >= 1), "goals"),
        ("أكثر من 3.5 هدف", P(lambda i, j: i + j >= 4), "goals"),
        ("أقل من 1.5 هدف", P(lambda i, j: i + j <= 1), "goals"),
        ("أقل من 4.5 هدف", P(lambda i, j: i + j <= 4), "goals"),
        (f"شباك نظيفة {home}", P(lambda i, j: j == 0), "clean_sheet"),
        (f"شباك نظيفة {away}", P(lambda i, j: i == 0), "clean_sheet"),
        (f"فوز {home} بشباك نظيفة", P(lambda i, j: i > j and j == 0), "win_to_nil"),
        (f"فوز {away} بشباك نظيفة", P(lambda i, j: j > i and i == 0), "win_to_nil"),
        (f"هانديكاب {home} -1", P(lambda i, j: i - j >= 2), "handicap"),
        (f"هانديكاب {away} -1", P(lambda i, j: j - i >= 2), "handicap"),
        (f"هانديكاب {home} +1.5", P(lambda i, j: i - j >= -1), "handicap"),
        (f"هانديكاب {away} +1.5", P(lambda i, j: j - i >= -1), "handicap"),
        ("مجموع الأهداف زوجي", P(lambda i, j: (i + j) % 2 == 0), "parity"),
        ("مجموع الأهداف فردي", P(lambda i, j: (i + j) % 2 == 1), "parity"),
    ]
    for label, prob, kind in rows:
        add(label, prob, kind)
    for i, j, prob in sorted(cells, key=lambda x: -x[2])[:3]:
        add(f"نتيجة دقيقة {i}-{j}", prob, "exact")
    return out

def ai_grade_choices(choices, eh, ea, home, away):
    adj = {"win": 4, "dc": -12, "goals": -6, "btts": 0, "team_goals": -2, "exact": -25, "handicap": -4, "clean_sheet": -6, "win_to_nil": -8, "parity": -3}
    for c in choices:
        prob = float(c.get("prob") or 0)
        score = prob + adj.get(c.get("kind"), 0)
        if prob > 88:
            score -= (prob - 88) * 1.2
        if prob > 90:
            score -= (prob - 90) * 2
        if prob < 35:
            score -= (35 - prob) * 0.5
        if eh is not None and ea is not None and ((home in c.get("label", "") and eh > ea) or (away in c.get("label", "") and ea > eh)):
            score += min(5, abs(eh - ea) / 80)
        score = round(max(1, min(99, score)), 1)
        verdict = "ممتاز" if score >= 75 else "جيد" if score >= 65 else "حذر" if score >= 55 else "ضعيف"
        risk = "منخفضة" if prob >= 75 else "متوسطة" if prob >= 60 else "عالية" if prob >= 45 else "عالية جدًا"
        fair = round(100 / prob, 2) if prob > 0 else None
        c.update({"ai_score": score, "ai_verdict": verdict, "ai_risk": risk, "fair_odds": fair})
        if "رأي الذكاء" not in c.get("reason", ""):
            c["reason"] = (c.get("reason", "") + " " + f"رأي الذكاء: {verdict} ({score}/100)، مخاطرة {risk}، أودز عادل {fair}.").strip()
    return choices


def card_reasons(tier, basis, best, bp):
    reasons = []
    if tier == "NEED_SOURCE":
        reasons.append("المصدر غير موثق، فده مش رهان")
    else:
        reasons.append("المصدر مسمى: " + tier.replace("SOURCE_NAMED_", ""))
    reasons.append(basis)
    if bp is not None:
        reasons.append(f"أعلى اختيار {best['prob']:.1f}%، وحد الأمان عندنا 85%")
        if best and best.get("ai_verdict"):
            reasons.append(f"رأي الذكاء في الاختيار الأول: {best['ai_verdict']} ({best['ai_score']}/100)، مخاطرة {best['ai_risk']}، أودز عادل {best['fair_odds']}.")
    return reasons

def card_status(tier, bp, lineup):
    risks = []
    if tier == "NEED_SOURCE":
        risks.append("المصدر غير موثق")
    if bp is None:
        risks.append("لا توجد احتمالات كافية")
    elif bp < 0.85:
        risks.append("النسبة أقل من 85%")
    if not lineup:
        risks.append("التشكيل غير مؤكد")
    if tier == "NEED_SOURCE" or bp is None or bp < 0.65:
        status, cls = "ABSTAIN - لا رهان", "abstain"
    elif bp >= 0.85 and lineup:
        status, cls = "آمن", "safe"
    else:
        status, cls = "مراجعة", "review"
    risk = "، ".join(risks) if risks else "لا خطر واضح"
    return status, cls, risk

cards = []
try:
    _ru = json.load(open("data/results_updates.json", encoding="utf-8"))
except Exception:
    _ru = []
_seen = set()
try:
    with open("data/sigma_history_merged.csv", encoding="utf-8", errors="ignore", newline="") as _fh:
        for _row in csv.DictReader(_fh):
            _low = {str(k).lower(): v for k, v in _row.items()}
            _seen.add((str(_low.get("date") or ""), norm(str(_low.get("home") or "")), norm(str(_low.get("away") or ""))))
except Exception:
    pass
_new_elo = {}
def _elo_val(team):
    _v = lookup(elo_items, elo, team)
    if _v is not None:
        return float(_v)
    return _new_elo.get(norm(team))
def _goals(row, keys):
    for _k in keys:
        _v = row.get(_k)
        if isinstance(_v, (int, float)):
            return int(_v)
        if isinstance(_v, str) and _v.strip().lstrip("-").isdigit():
            return int(_v)
    return None
for _r in sorted([x for x in _ru if isinstance(x, dict)], key=lambda x: str(x.get("date") or "")):
    _date = str(_r.get("date") or "")
    _h = str(_r.get("home") or _r.get("team1") or "")
    _a = str(_r.get("away") or _r.get("team2") or "")
    _hg = _goals(_r, ["home_goals", "score_home", "goals_home", "home_score", "hg"])
    _ag = _goals(_r, ["away_goals", "score_away", "goals_away", "away_score", "ag"])
    if _hg is None and isinstance(_r.get("score"), str) and "-" in _r.get("score"):
        _parts = _r.get("score").split("-")
        try:
            _hg, _ag = int(_parts[0]), int(_parts[1])
        except Exception:
            _hg, _ag = None, None
    if not _h or not _a or _hg is None or _ag is None:
        continue
    _key = (_date, norm(_h), norm(_a))
    if _key not in _seen:
        _seen.add(_key)
        add_result(_h, _a, _hg, _ag)
    _eh = _elo_val(_h)
    _ea = _elo_val(_a)
    if _eh is None and norm(_h) not in _new_elo:
        _new_elo[norm(_h)] = 1500.0
        _eh = 1500.0
    if _ea is None and norm(_a) not in _new_elo:
        _new_elo[norm(_a)] = 1500.0
        _ea = 1500.0
    if _eh is None or _ea is None:
        continue
    _ph = 1.0 / (1.0 + 10.0 ** ((_ea - _eh - 30.0) / 400.0))
    _sc = 1.0 if _hg > _ag else (0.5 if _hg == _ag else 0.0)
    _nh = _eh + 20.0 * (_sc - _ph)
    _na = _ea + 20.0 * ((1.0 - _sc) - (1.0 - _ph))
    if norm(_h) in _new_elo:
        _new_elo[norm(_h)] = _nh
    if norm(_a) in _new_elo:
        _new_elo[norm(_a)] = _na
for _k, _v in _new_elo.items():
    elo[_k] = round(_v, 1)
elo_items = [[k, set(k.split()), v] for k, v in elo.items()]
stats_items = [[k, set(k.split()), v] for k, v in stats.items()]
print("ELO_FALLBACK", "new_teams", len(_new_elo), "elo_total", len(elo))
_fallback_teams = set(_new_elo.keys())
print("FALLBACK_TEAMS", len(_fallback_teams))
for m in kept:
    home, away = m.get("home", ""), m.get("away", "")
    tier = m.get("source_tier", "NEED_SOURCE")
    if tier == "NEED_SOURCE":
        continue
    eh, ea = lookup(elo_items, elo, home), lookup(elo_items, elo, away)
    sh, sa = lookup(stats_items, stats, home), lookup(stats_items, stats, away)
    lineup = bool(getf(m, ["lineup_confirmed", "confirmed_lineup", "lineups_confirmed"]))
    lam_h, lam_a, basis = expected_goals(home, away, eh, ea, sh, sa)
    choices = build_choices(home, away, lam_h, lam_a, eh, ea)
    best = choices[0] if choices else None
    bp = best["prob"] / 100 if best else None
    reasons = card_reasons(tier, basis, best, bp)
    status, cls, risk = card_status(tier, bp, lineup)
    if cls == "review" and best and best.get("ai_score", 0) >= 85 and bp is not None and bp >= 0.85:
        status, cls, risk = "آمن", "safe", "منخفضة"
    if cls == "safe" and (norm(home) in _fallback_teams or norm(away) in _fallback_teams):
        status, cls = "مراجعة", "review"
        risk = (risk + " - Elo fallback") if risk else "Elo fallback"
    league_key = m["_league"]
    league = LEAGUE_AR.get(league_key, LEAGUE_AR.get(" " + league_key, league_key))
    cards.append({
        "date": m["date"],
        "time": m.get("time", ""),
        "league": league,
            "league_key": league_key,
        "home": home,
        "away": away,
        "choices": choices,
        "bet": best["label"] if best else "لا اختيار",
        "prob": best["prob"] if best else 0,
        "kind": best["kind"] if best else "none",
        "status": status,
        "cls": cls,
        "reasons": reasons,
        "risk": risk,
        "source": tier,
    })

# SIGMA_IDENTITY_DEDUPE_V1
# SIGMA_TURKISH_KEY_V2
for _r in cards:
    if _r.get("league_key") == "الدوري التركي":
        _r["league_key"] = "Turkish Super Lig"
def _sigma_norm_team(x):
    return ' '.join(str(x or '').strip().lower().split())
def _sigma_card_rank(r):
    src = str(r.get('source', ''))
    rank = 0
    if 'PITCHAPI' in src:
        rank = 50
    elif 'FOOTBALL_DATA' in src:
        rank = 40
    elif 'OPENFOOTBALL' in src or 'OPENLIGADB' in src or 'LIVE' in src:
        rank = 30
    elif 'OTHER' in src:
        rank = 10
    return (1 if r.get('cls') == 'safe' else 0, rank,
            1 if r.get('time') else 0, float(r.get('prob') or 0))
_sigma_best = {}
_sigma_order = []
for _r in cards:
    _k = (str(_r.get('date'))[:10], _sigma_norm_team(_r.get('home')),
          _sigma_norm_team(_r.get('away')))
    if _k not in _sigma_best:
        _sigma_best[_k] = _r
        _sigma_order.append(_k)
    elif _sigma_card_rank(_r) > _sigma_card_rank(_sigma_best[_k]):
        _sigma_best[_k] = _r
_sigma_removed = len(cards) - len(_sigma_order)
print('CARD_DEDUPE', len(cards), '->', len(_sigma_order),
      'REMOVED', _sigma_removed)
cards = [_sigma_best[_k] for _k in _sigma_order]
with open("data/cards_simple.json", "w", encoding="utf-8") as f:
    json.dump({"count": len(cards), "duplicates_marked": len(dups), "identity_duplicates_removed": _sigma_removed, "cards": cards}, f, ensure_ascii=False, indent=2)

html = """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>سيجما</title>
<style>
*{box-sizing:border-box}
body{font-family:system-ui;background:radial-gradient(circle at top,#17315f,#070d1d 55%);color:#fff;margin:0;padding:14px;width:100%;max-width:100vw;min-height:100vh;overflow-x:hidden}
header{position:sticky;top:0;left:0;right:0;z-index:5;background:rgba(7,13,29,.94);backdrop-filter:blur(14px);margin:0 -14px;padding:10px 14px 12px}
h1{font-size:22px;margin:2px 0}
.sub{color:#aeb9d4;font-size:14px}
.controls{display:grid;grid-template-columns:minmax(0,1fr);gap:9px;margin-top:12px;min-width:0;width:100%}.controls>*{min-width:0}
.row{display:flex;gap:8px;overflow-x:auto;width:100%;max-width:100%;min-width:0;padding-bottom:2px;scrollbar-width:none}
button,select,input{font-size:15px;border-radius:999px;border:1px solid rgba(255,255,255,.14);padding:10px 14px;background:#18264a;color:#fff;white-space:nowrap;transition:.25s}
button.on{background:#00a86b;border-color:#00a86b;transform:translateY(-1px)}
input,select{flex:1;min-width:0;background:#fff;color:#111}
#summary{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0;color:#dbe6ff;font-size:14px}
.pill{background:rgba(255,255,255,.09);padding:7px 11px;border-radius:999px}
#list{display:grid;grid-template-columns:minmax(0,1fr);width:100%;min-width:0;gap:14px;transition:opacity .18s,transform .18s}
#list.fade{opacity:0;transform:translateY(8px)}
.card{min-width:0;max-width:100%;overflow:hidden;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.035));border:1px solid rgba(255,255,255,.12);border-radius:22px;padding:16px;box-shadow:0 14px 35px rgba(0,0,0,.28);opacity:0;transform:translateY(16px);transition:opacity .45s,transform .45s}
.card.show{opacity:1;transform:none}
.meta{display:flex;justify-content:space-between;gap:10px;color:#aeb9d4;font-size:13px}
.teams{direction:ltr;display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:center;gap:10px;margin:16px 0;text-align:center}
.standing{display:block;font-size:11px;opacity:.75;margin-top:2px}.evidence{font-size:11px;opacity:.85}.team{min-width:0;overflow-wrap:anywhere;font-weight:850;font-size:18px;line-height:1.35}
.avatar{width:48px;height:48px;margin:0 auto 7px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:#243b73;font-weight:900;position:relative;overflow:hidden}.avatar img{position:absolute;inset:2px;width:44px;height:44px;object-fit:contain;background:#243b73;border-radius:50%}.sigma-signature{margin-top:4px;font-size:13px;font-weight:800;letter-spacing:.4px;color:#9db8ff;text-align:center;direction:ltr}.sigma-signature-footer{position:fixed;left:0;right:0;bottom:0;z-index:999;padding:5px 10px;background:rgba(8,15,35,.88);color:#9db8ff;font-size:12px;font-weight:800;letter-spacing:.4px;text-align:center;direction:ltr;pointer-events:none}body{padding-bottom:32px}
.vs{background:#00a86b;border-radius:999px;padding:6px 10px;font-weight:900;font-size:13px}
"""

html += """.roles{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;font-size:13px;opacity:.92}.roles span{border:1px solid rgba(255,255,255,.16);border-radius:999px;padding:4px 8px}.betbox{background:rgba(0,0,0,.25);border:1px solid rgba(255,255,255,.12);border-radius:18px;padding:14px}
.betbox.safe{border-color:#00a86b}
.betbox.review{border-color:#e0a800}
.betbox.abstain{border-color:#d64545}
.bet{font-size:21px;font-weight:950}
.prob{font-size:32px;font-weight:950;color:#00e39a}
.betbox.abstain .prob{color:#ff7b7b}.betbox.review .prob{color:#ffd166}.bar{height:10px;background:rgba(255,255,255,.12);border-radius:999px;overflow:hidden;margin-top:10px}
.fill{height:100%;width:0;background:linear-gradient(90deg,#00a86b,#00e39a);border-radius:999px;transition:width .8s}
.choices{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;margin-top:12px}
.choice{min-width:0;max-width:100%;white-space:normal;display:flex;justify-content:space-between;gap:10px;align-items:center;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.08);border-radius:16px;padding:11px 12px;cursor:pointer;transition:.25s;text-align:right;width:100%}
.choice.on{background:rgba(0,168,107,.22);border-color:#00a86b}
.choice>span{flex:1;min-width:0;overflow-wrap:anywhere;line-height:1.5}.choice small{display:block;white-space:normal;color:#aeb9d4;margin-top:3px;line-height:1.45}
.choice b{color:#00e39a;white-space:nowrap}
.why{min-width:0;overflow-wrap:anywhere;background:rgba(0,0,0,.22);border-radius:16px;padding:12px;margin-top:12px;line-height:1.75;font-size:15px}
.risk{color:#ffd166}
.empty{text-align:center;color:#aeb9d4;padding:35px 10px}
@media(min-width:760px){#list{grid-template-columns:1fr 1fr}body{padding:22px}}

/*سيجما-تصميم-11A*/
body{background:radial-gradient(900px 500px at 85% -5%,rgba(0,212,255,.16),transparent 60%),radial-gradient(800px 500px at 10% 0,rgba(124,58,237,.18),transparent 55%),#070b16;color:#eef2ff;-webkit-font-smoothing:antialiased}
header,.header{backdrop-filter:blur(14px);background:rgba(7,11,22,.80);border-bottom:1px solid rgba(255,255,255,.08)}
.row{scrollbar-width:none;padding-bottom:2px}.row::-webkit-scrollbar{display:none}
.row button{min-height:44px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.06);color:#dbe4ff;border-radius:999px;padding:9px 14px;font-weight:700;white-space:nowrap}
.row button.on,.row button.active{background:linear-gradient(135deg,#00d4ff,#2563eb);color:#fff;border-color:transparent;box-shadow:0 8px 20px rgba(37,99,235,.35)}
.pill,.chip{border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.06);border-radius:999px;padding:7px 11px}
.card{content-visibility:auto;contain-intrinsic-size:auto 420px;border-radius:24px;border-color:rgba(255,255,255,.14);box-shadow:0 18px 40px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.08)}
.meta{color:#aeb9d4;font-size:13px;font-weight:700}
.team{unicode-bidi:isolate;overflow-wrap:break-word;font-size:clamp(16px,4.6vw,20px);line-height:1.4}
.vs{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);border-radius:999px;padding:5px 10px;font-size:12px;font-weight:900;color:#cfe0ff}
.betbox{border:1px solid rgba(255,255,255,.12);border-inline-start:5px solid rgba(255,255,255,.25);border-radius:18px;padding:14px;background:rgba(0,0,0,.24)}
.betbox.safe{border-color:rgba(52,211,153,.50);border-inline-start-color:#34d399}
.betbox.review{border-color:rgba(255,209,102,.50);border-inline-start-color:#ffd166}
.betbox.abstain{border-color:rgba(255,123,123,.45);border-inline-start-color:#ff7b7b;border-style:dashed}
.betbox.abstain .bar{opacity:.35;filter:grayscale(1)}
.prob,.num{direction:ltr;unicode-bidi:isolate;white-space:nowrap;font-variant-numeric:tabular-nums}
.prob{font-size:clamp(30px,9vw,40px);font-weight:950;line-height:1}
.bar{direction:rtl;overflow:hidden;background:rgba(255,255,255,.10);border-radius:999px}
.bar>*{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,#00d4ff,#34d399)}
.betbox.review .bar>*{background:linear-gradient(90deg,#f59e0b,#ffd166)}
.betbox.abstain .bar>*{background:linear-gradient(90deg,#9ca3af,#6b7280)}
.choice{min-height:44px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.055);border-radius:16px;padding:12px 14px;color:#eef2ff;text-align:start;transition:transform .15s,border-color .15s,background .15s}
.choice:active{transform:scale(.99)}
.choice.on{border-color:rgba(0,212,255,.65);background:rgba(0,212,255,.12);box-shadow:0 0 0 1px rgba(0,212,255,.25) inset}
.choice.on b::after{content:" ✓";color:#34d399}
.choice b{direction:ltr;unicode-bidi:isolate;white-space:nowrap;font-variant-numeric:tabular-nums;color:#fff}
.choice small{color:#c3cee6;font-size:15px;line-height:1.6}
.why{border-inline-start:3px solid rgba(0,212,255,.55);background:rgba(255,255,255,.045);font-size:15px;line-height:1.75}
select,input[type=search]{min-height:44px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.06);color:#eef2ff;border-radius:14px;padding:9px 12px}
button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid #00d4ff;outline-offset:2px}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
@media (max-width:380px){.card{padding:14px}.choice{padding:11px 12px}.team{font-size:16px}}

/*سيجما-تصميم-11B1*/
input{background:#0d1526!important;color:#eef2ff!important;border:1px solid rgba(255,255,255,.14)!important;border-radius:999px!important;padding:9px 14px!important;min-height:44px}
input::placeholder{color:#93a4c4}
select:focus-visible,input:focus-visible{outline:none;box-shadow:0 0 0 2px rgba(0,212,255,.65);border-color:rgba(0,212,255,.65)}
.choice.on b::after{content:" ●";color:#00d4ff;font-size:11px}
.card:has(.betbox.review) .choice.on{border-color:rgba(255,209,102,.65);background:rgba(255,209,102,.10);box-shadow:0 0 0 1px rgba(255,209,102,.22) inset}
.card:has(.betbox.safe) .choice.on{border-color:rgba(52,211,153,.65);background:rgba(52,211,153,.10)}
.card:has(.betbox.abstain) .choice{opacity:.55;filter:grayscale(.45)}
.card{scroll-margin-top:220px}
.empty{color:#aeb9d4;text-align:center;padding:28px 12px}

/*سيجما-فلاتر-11C1*/
.daynav{display:flex;gap:8px;align-items:stretch}
.daynav #dates{flex:1;min-width:0;scroll-behavior:smooth;scrollbar-width:none}
.daynav #dates::-webkit-scrollbar{display:none}
.daynav>button{flex:0 0 auto;min-height:44px;padding:8px 12px;border-radius:999px;background:#0d1526;color:#eef2ff;border:1px solid rgba(255,255,255,.16);font-weight:700}
.daynav>button:disabled{opacity:.35}
/*11B2*/
#summary{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
#summary .pill{white-space:nowrap;text-align:center;padding:8px 4px;font-size:13px;overflow:hidden}
.betbox.abstain + .choices{opacity:.48;filter:grayscale(.55)}
.betbox.abstain + .choices>div{box-shadow:none!important}
.betbox.abstain + .choices i{display:none!important}
.alt-note{font-size:13px;color:#f0b429;margin:2px 4px 8px}
.betbox.abstain + .choices .dot{visibility:hidden!important}
.betbox.abstain + .choices *::before,.betbox.abstain + .choices *::after{content:none!important}
#dates{gap:6px;scrollbar-width:none}
#dates button{flex:0 0 auto;padding:10px 10px!important;font-size:14px!important;white-space:nowrap}
.daynav>button{padding:10px 8px!important;font-size:14px!important}
/*11D1*/
body{padding-bottom:96px!important}
.choices>*,.betbox{cursor:pointer}
.slip-on{outline:2px solid #22c55e!important;outline-offset:2px}
.betbox.abstain .prob,.betbox.abstain .pct{font-size:38px!important}
#slipbar{position:fixed;left:12px;right:12px;bottom:12px;z-index:999;display:none;align-items:center;gap:8px;background:rgba(8,20,36,.96);border:1px solid rgba(56,189,248,.45);border-radius:18px;padding:10px 12px;box-shadow:0 10px 30px rgba(0,0,0,.45)}
#slipbar.on{display:flex}
#slipbar b{flex:1;color:#fff}
#slipbar button{border:0;border-radius:999px;padding:10px 14px;font-weight:700;background:#0ea5e9;color:#fff}
#slipClear{background:#1f2937!important}
#slipToast{position:fixed;left:50%;bottom:84px;transform:translateX(-50%) translateY(10px);z-index:1000;background:#111827;color:#fff;border:1px solid rgba(255,255,255,.18);padding:10px 14px;border-radius:999px;opacity:0;pointer-events:none;transition:.2s;white-space:nowrap}
#slipToast.on{opacity:1;transform:translateX(-50%) translateY(0)}
.resetFilters{display:block;margin:14px auto;padding:10px 18px;border-radius:999px;background:#00a6d6;color:#fff;border:0;font-weight:800}

/*سيجما-فلاتر-11C2*/
#dates button{white-space:nowrap;padding:8px 10px;font-size:14px}
.daynav>button{padding:8px 10px}
</style>
<header><h1>⚽ سيجما</h1><div class="sigma-signature">🧠 Mahmoud Emad</div><div class="sub">أسهل اختيار لكل ماتش، وليه اخترناه، وايه الخطر</div>
<div class="controls">
<div class="daynav"><button id="prevDay" onclick="moveDay(-1)" aria-label="اليوم اللي قبله">قبله</button><div class="row" id="dates"></div><button id="nextDay" onclick="moveDay(1)" aria-label="اليوم اللي بعده">بعده</button></div>
<div class="row" id="statuses"></div>
<div class="row"><select id="league"></select><input id="q" placeholder="ابحث عن فريق"></div><div class="row" id="sigmaExtraFilters"><select id="market"><option value="الكل">سوق: الكل</option><option>النتيجة</option><option>فرصة مزدوجة</option><option>أهداف</option><option>كلا الفريقين</option><option>شباك نظيفة</option><option>هانديكاب</option><option>ركنيات</option><option>بطاقات</option><option>أخرى</option></select><select id="aiMin"><option value="0">ذكاء: الكل</option><option value="60">ذكاء 60+</option><option value="70">ذكاء 70+</option><option value="75">ذكاء 75+</option><option value="80">ذكاء 80+</option><option value="85">ذكاء 85+</option></select><select id="risk"><option value="الكل">مخاطرة: الكل</option><option>منخفضة</option><option>متوسطة</option><option>عالية</option></select><select id="sortBy"><option value="ai">ترتيب: الذكاء</option><option value="prob">ترتيب: الاحتمال</option><option value="time">ترتيب: الوقت</option></select></div><div id="sigmaInfo" class="row"></div><style>.dimchoice{opacity:.35;filter:grayscale(.4)}#sigmaInfo{flex-wrap:wrap;gap:6px}.sigma-finished{width:100%;font-size:13px;line-height:1.7}#sigmaExtraFilters{display:grid;grid-template-columns:1fr 1fr;gap:6px}#sigmaExtraFilters select{width:100%;min-width:0}header{padding:8px 10px}h1{font-size:20px}.sub{font-size:13px}.controls{gap:7px;margin-top:8px}.row{gap:6px}.row button{min-height:38px;padding:7px 12px}button,select,input{font-size:14px;padding:8px 12px}#sigmaInfo{gap:5px}#sigmaInfo .pill{padding:5px 9px;font-size:13px}#summary{margin:9px 0}#sigmaFinished{margin:14px 0 96px}</style>
</div></header>
<div id="summary"></div><main id="list"></main><section id="sigmaFinished"></section>
"""

html += """<script>
const CARDS = __DATA__;
CARDS.sort((a,b)=>a.date.localeCompare(b.date)||b.prob-a.prob);
let LIMIT=60;
let F={date:(CARDS.find(c=>c.date===new Date().toLocaleDateString("en-CA"))||CARDS[0]||{}).date||"الكل",status:"الكل",league:"الكل",q:"",market:"الكل",ai:"0",risk:"الكل",sort:"ai"};
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/&/g,"&amp;").replace(/</g,"&lt;");

var DATE_COUNTS=null;
function dateLabel(v){
 if(v==="الكل")return v;
 if(!DATE_COUNTS){DATE_COUNTS={};CARDS.forEach(c=>{DATE_COUNTS[c.date]=(DATE_COUNTS[c.date]||0)+1;});}
 const today=new Date().toLocaleDateString("en-CA");
 const t=new Date();t.setDate(t.getDate()+1);
 const tomorrow=t.toLocaleDateString("en-CA");
 const d=new Date(v+"T12:00:00");
 const wd=d.toLocaleDateString("ar-EG",{weekday:"short"});
 const name=v===today?"اليوم":(v===tomorrow?"غدًا":wd);
 return name+" "+v.slice(8,10)+"/"+v.slice(5,7)+" •"+(DATE_COUNTS[v]||0);
}
const initials=s=>s.split(/\\s+/).filter(Boolean).slice(0,2).map(x=>x[0]).join("").toUpperCase();
function uniq(a){return [...new Set(a)]}
function buttons(id,vals,key){
 $(id).innerHTML=vals.map(v=>`<button class="${F[key]===v?"on":""}" onclick="setF('${key}','${v}')">${esc(key==="date"?dateLabel(v):String(v).replace("ABSTAIN - ",""))}</button>`).join("");
}
function setF(k,v){F[k]=v;LIMIT=60;draw(true)}
function pick(i,j){
 const c=CARDS[i],ch=c.choices[j];
 if(c._sigmaBet==null)c._sigmaBet=c.bet;c.bet=ch.label;c.prob=ch.prob;c.kind=ch.kind;c.confidence=ch.confidence;c.confidence_source=ch.confidence_source;c.evidence_label=ch.evidence_label;c.evidence_n=ch.evidence_n;c.evidence_rate=ch.evidence_rate;c._manual=ch.label!==c._sigmaBet;c._pick=j;
 draw(false);
}
function bind(){
 buttons("dates",["الكل",...uniq(CARDS.map(c=>c.date))],"date");
 buttons("statuses",["الكل","آمن","مراجعة","ABSTAIN - لا رهان"],"status");
 $("league").innerHTML=["الكل",...uniq(CARDS.map(c=>c.league))].map(v=>{const n=v==="الكل"?CARDS.length:CARDS.filter(c=>c.league===v).length;return `<option value="${esc(v)}" ${F.league===v?"selected":""}>${esc(v)} (${n})</option>`}).join("");
 $("league").onchange=e=>setF("league",e.target.value);const _set=(k,v)=>{F[k]=v;LIMIT=60;draw(false);save();};const _sm=$("market"),_sa=$("aiMin"),_sr=$("risk"),_ss=$("sortBy");if(_sm){_sm.value=F.market||"الكل";_sm.onchange=e=>_set("market",e.target.value);}if(_sa){_sa.value=F.ai||"0";_sa.onchange=e=>_set("ai",e.target.value);}if(_sr){_sr.value=F.risk||"الكل";_sr.onchange=e=>_set("risk",e.target.value);}if(_ss){_ss.value=F.sort||"ai";_ss.onchange=e=>_set("sort",e.target.value);}sigmaInfoLoad();
 $("q").oninput=e=>{F.q=e.target.value.trim().toLowerCase();LIMIT=60;draw(false)};
}
"""

html += """function sigmaMarket(ch){const t=((ch.kind||"")+" "+(ch.label||"")).toLowerCase();
if(/corner|ركن/.test(t))return "ركنيات";
if(/card|بطاق|إنذار|انذار/.test(t))return "بطاقات";
if(/btts|both teams|كلا|يسجل الفريقان|الفريقان يسجل/.test(t))return "كلا الفريقين";
if(/clean sheet|شباك نظيفة/.test(t))return "شباك نظيفة";
if(/double chance|فرصة مزدوجة|1x|x2/.test(t))return "فرصة مزدوجة";
if(/handicap|هانديكاب/.test(t))return "هانديكاب";
if(/over|under|أكثر من|اكثر من|أقل من|اقل من|أهداف|اهداف|total goals/.test(t))return "أهداف";
if(/فوز|تعادل|draw|home win|away win|1x2/.test(t))return "النتيجة";
return "أخرى";}
function sigmaRiskPass(ch){const r=F.risk||"الكل";if(r==="الكل")return true;const t=(ch.ai_risk||"").toLowerCase();if(r==="منخفضة")return /منخفض|low/.test(t);if(r==="متوسطة")return /متوسط|medium|med/.test(t);if(r==="عالية")return /عالي|مرتفع|high/.test(t);return t.includes(r);}
function sigmaChoicePass(ch){return ((F.market||"الكل")==="الكل"||sigmaMarket(ch)===F.market)&&((+F.ai||0)===0||(+ch.ai_score||0)>=(+F.ai||0))&&sigmaRiskPass(ch);}
function sigmaCardPass(c){const active=(F.market||"الكل")!=="الكل"||(+F.ai||0)>0||(F.risk||"الكل")!=="الكل";if(!active)return true;return !!(c.choices&&c.choices.some(sigmaChoicePass));}
function sigmaBestAi(c){return Math.max(0,...((c.choices||[]).map(ch=>+ch.ai_score||0)));}
function sigmaBestProb(c){return Math.max(0,...((c.choices||[]).map(ch=>+ch.prob||0)));}
function sigmaRows(x){if(Array.isArray(x))return x;if(x&&typeof x==="object"){for(const k of ["results","matches","rows","data","items"])if(Array.isArray(x[k]))return x[k];}return [];}
function sigmaInfoLoad(){if(window._sigmaInfoLoaded)return;window._sigmaInfoLoaded=true;const el=document.getElementById("sigmaInfo");if(!el)return;const upd=(()=>{const d=new Date(document.lastModified);return isNaN(d)?String(document.lastModified||""):String(d.getDate()).padStart(2,"0")+"/"+String(d.getMonth()+1).padStart(2,"0")+"/"+d.getFullYear()+" "+String(d.getHours()).padStart(2,"0")+":"+String(d.getMinutes()).padStart(2,"0")+":"+String(d.getSeconds()).padStart(2,"0")})();el.innerHTML=`<span class="pill">آخر تحديث ${esc(String(upd))}</span>`;
Promise.allSettled([fetch("data/sigma_learning.json?v="+Date.now()).then(r=>r.ok?r.json():null),fetch("data/results_updates.json?v="+Date.now()).then(r=>r.ok?r.json():null),fetch("data/prediction_archive.json?v="+Date.now()).then(r=>r.ok?r.json():null)]).then(([a,b,arc])=>{const ARCH=arc.status==="fulfilled"&&arc.value?arc.value:{};let h=`<span class="pill">آخر تحديث ${esc(String(upd))}</span>`;const L=a.status==="fulfilled"?a.value:null;if(L){h+=`<span class="pill">التعلم: ${esc(String(L.history_rows??""))} مباراة</span>`;if(L.generated_at)h+=`<span class="pill">تعلم <bdi>${esc(String(L.generated_at).slice(0,16).replace("T"," "))}</bdi></span>`;}
const R=b.status==="fulfilled"?sigmaRows(b.value):[];const fin=R.filter(r=>r&&(r.home_goals!=null||r.score||r.result)).sort((a,b)=>String(b.date||"").localeCompare(String(a.date||""))).slice(0,8);let finHtml="";if(fin.length){finHtml=`<div class="sigma-finished"><b>نتائج منتهية مقابل توقع سيجما</b>`+fin.map(r=>{const _h=r.home||r.team1||"",_a=r.away||r.team2||"";const card=CARDS.find(c=>c.home===_h&&c.away===_a&&(!r.date||c.date===r.date));const top=(card&&card.choices&&card.choices[0])||ARCH[r.date+"|"+_h+"|"+_a]||null;const sc=r.score||((r.home_goals??"")+"-"+(r.away_goals??""));return `<div>${esc(String(r.date||""))} ${esc(String(_h))} ${esc(String(sc))} ${esc(String(_a))}${top?` • التوقع: ${esc(String(top.label))} ${esc(String(top.prob))}% ذكاء ${esc(String(top.ai_score??""))}`:""}</div>`}).join("")+"</div>";}
el.innerHTML=h;const fe=document.getElementById("sigmaFinished");if(fe)fe.innerHTML=finHtml;}).catch(()=>{});}

function choiceHtml(c,i){
 return c.choices.map((ch,j)=>{
  const on=((c._pick??c.choices.findIndex(x=>x.label===c.bet))===j?"on":"")+(sigmaChoicePass(ch)?"":" dimchoice");
  return `<button class="choice ${on}" onclick="pick(${i},${j})"><span>${esc(ch.label)}<small>${esc(ch.reason)}${ch.evidence_label?` • ${esc(ch.evidence_label)}`:""}${ch.ai_score!=null?` • ذكاء ${ch.ai_score}/100 ${esc(String(ch.ai_verdict||""))} • مخاطرة ${esc(String(ch.ai_risk||""))} • أودز عادل ${ch.fair_odds||""}`:""}</small></span><b>${ch.prob}%</b></button>`;
 }).join("");
}
function rolesHtml(c){if(c.cls==="abstain")return '';const p=[];const main=c._sigmaBet||c.bet;const safe=c.safest_label&&c.safest_label!==main;const opp=c.opportunity_label&&c.opportunity_label!==main;if(safe&&opp&&c.safest_label===c.opportunity_label)p.push(`<span><b>الأأمن والفرصة:</b> ${esc(c.safest_label)} ${c.safest_prob}%</span>`);else{if(safe)p.push(`<span><b>الأأمن:</b> ${esc(c.safest_label)} ${c.safest_prob}%</span>`);if(opp)p.push(`<span><b>فرصة إضافية:</b> ${esc(c.opportunity_label)} ${c.opportunity_prob}%</span>`);}return p.length?`<div class="roles">${p.join('')}</div>`:'';}
function cardHtml(c,i){
 return `<article class="card">
 <div class="meta"><span>${esc(c.league)}</span><span>${esc(c.date)} ${esc(c.time||"")}</span></div>
 <div class="teams">
  <div class="team"><div class="avatar">${esc(initials(c.home))}${c.home_badge?`<img src="${esc(c.home_badge)}" alt="" loading="lazy" onerror="this.remove()">`:''}</div>${esc(c.home)}${c.home_rank?`<small class="standing">#${c.home_rank} • فاز ${c.home_wins}</small>`:""}</div>
  <div class="vs">VS</div>
  <div class="team"><div class="avatar">${esc(initials(c.away))}${c.away_badge?`<img src="${esc(c.away_badge)}" alt="" loading="lazy" onerror="this.remove()">`:''}</div>${esc(c.away)}${c.away_rank?`<small class="standing">#${c.away_rank} • فاز ${c.away_wins}</small>`:""}</div>
 </div>
 <div class="betbox ${c.cls}"><div class="meta"><span>${c.cls==="abstain"?"الحالة":(c._manual?"اختيارك":"اختيار سيجما")}</span><span>${esc(String(c.status).replace("ABSTAIN - ",""))}</span></div>
 <div class="bet">${esc(c.cls==="abstain"?"لا اختيار":c.bet)}</div><div class="prob">${c.cls!=="abstain"&&(c.confidence||c.prob)?(c.confidence||c.prob)+"%":"لا نسبة"}</div>
 <div class="bar"><div class="fill" data-w="${c.cls==="abstain"?0:c.prob}"></div></div></div>
 <div class="choices">${c.cls==="abstain"?'<div class="alt-note">حسابات للمراجعة، مش رهان</div>':""}${choiceHtml(c,i)}</div>
 ${rolesHtml(c)}<div class="why">${c.evidence_label?`<span class="evidence">${esc(c.evidence_label)}</span><br>`:""}<b>ليه؟</b><br>${c.reasons.map(x=>esc(x).replace(/(\\d+(?:\\.\\d+)?%?)/g,'<bdi dir="ltr">$1</bdi>')).join("<br>")}<br><span class="risk"><b>الخطر:</b> ${esc(c.risk)}</span></div>
 </article>`;
}
"""

html += """function draw(animate){
 bind();
 const rows=CARDS.map((c,i)=>[c,i]).filter(([c])=>
  (F.date==="الكل"||c.date===F.date)&&
  
  (F.league==="الكل"||c.league===F.league)&&
  (!F.q||(c.home+" "+c.away).toLowerCase().includes(F.q))&&sigmaCardPass(c)
 );
 const safe=rows.filter(([c])=>c.cls==="safe").length;
 const review=rows.filter(([c])=>c.cls==="review").length;
 const abstain=rows.filter(([c])=>c.cls==="abstain").length;
 /*11C3*/ rows.splice(0,rows.length,...rows.filter(([c])=>F.status==="الكل"||c.status===F.status));if(F.sort==="ai")rows.sort((a,b)=>sigmaBestAi(b[0])-sigmaBestAi(a[0]));else if(F.sort==="prob")rows.sort((a,b)=>sigmaBestProb(b[0])-sigmaBestProb(a[0]));else if(F.sort==="time")rows.sort((a,b)=>String(a[0].date+" "+(a[0].time||"")).localeCompare(String(b[0].date+" "+(b[0].time||""))));
 $("summary").innerHTML=`<span class="pill">الظاهر ${rows.length}</span><span class="pill">آمن ${safe}</span><span class="pill">مراجعة ${review}</span><span class="pill">لا رهان ${abstain}</span>`;
 const list=$("list");
 const render=()=>{
  list.innerHTML=rows.length?rows.slice(0,LIMIT).map(([c,i])=>cardHtml(c,i)).join("")+(rows.length>LIMIT?`<button onclick="LIMIT+=60;draw(false)">عرض المزيد (${rows.length-LIMIT})</button>`:""):`<div class="empty">لا توجد ماتشات مطابقة</div>`;
  requestAnimationFrame(()=>{
   document.querySelectorAll(".card").forEach((el,k)=>setTimeout(()=>el.classList.add("show"),Math.min(k,12)*35));
   document.querySelectorAll(".fill").forEach(el=>el.style.width=el.dataset.w+"%");
  });
  list.classList.remove("fade");
 };
 if(animate){list.classList.add("fade");setTimeout(render,160)}else render();
}
draw(false);
</script><script>
/*سيجما-فلاتر-11C1*/
(function(){
const allDates=[...new Set(CARDS.map(c=>c.date))].sort();
const today=new Date().toLocaleDateString("en-CA");
function save(){try{localStorage.setItem("filters11c",JSON.stringify(F));}catch(e){}}
(function(){try{
var slipKey='sigmaSlip11d';var slip=[];try{slip=JSON.parse(localStorage.getItem(slipKey)||'[]')}catch(e){slip=[]}
var bar=document.createElement('div');bar.id='slipbar';bar.innerHTML='<b id="slipCount"></b><button id="slipCopy" type="button">نسخ الورقة</button><button id="slipClear" type="button">مسح</button>';document.body.appendChild(bar);
var toast=document.createElement('div');toast.id='slipToast';document.body.appendChild(toast);
function showToast(t){toast.textContent=t;toast.classList.add('on');setTimeout(function(){toast.classList.remove('on')},1800)}
function saveSlip(){try{localStorage.setItem(slipKey,JSON.stringify(slip))}catch(e){}document.getElementById('slipCount').textContent='الورقة: '+slip.length;bar.classList.toggle('on',slip.length>0)}
function lines(el){return (el.innerText||'').split('\n').map(function(x){return x.trim()}).filter(Boolean)}
function cardOf(el){var n=el;for(var k=0;k<9&&n;k++){if(n.querySelector&&n.querySelector('.betbox'))return n;n=n.parentElement}return null}
function makeItem(el,card){var ls=lines(el);var pct=(ls.join(' ').match(/\\d+(?:\\.\\d+)?%/)||[''])[0];var label=ls.filter(function(x){return x.indexOf('%')<0&&x.length<70&&!/مجموع|بيغطي|الاختيار|الحالة|مراجعة|ABSTAIN|لا اختيار|لا نسبة/.test(x)})[0]||ls[0]||'اختيار';var cls=lines(card);var teams=cls.filter(function(x){return /^[A-Za-z]/.test(x)&&x.length>2&&x!=='vs'&&x.indexOf('ABSTAIN')<0}).slice(0,4).join(' ');var date=(cls.join(' ').match(/20\\d\\d-\\d\\d-\\d\\d/)||[''])[0];return{key:date+'|'+teams+'|'+label+'|'+pct,text:(date?date+' ':'')+teams+': '+label+(pct?' '+pct:'')}}
function mark(){document.querySelectorAll('.choices>*,.betbox').forEach(function(el){var c=cardOf(el);if(!c)return;var key=makeItem(el,c).key;el.classList.toggle('slip-on',slip.some(function(x){return x.key===key}))})}
document.addEventListener('click',function(e){var ch=e.target.closest?e.target.closest('.choices>*'):null;var bb=e.target.closest?e.target.closest('.betbox'):null;var el=ch||bb;if(!el)return;var card=cardOf(el);if(!card)return;var box=card.querySelector('.betbox');if(box&&box.classList.contains('abstain')){showToast('لا رهان، مش هتتحط في الورقة');return}var item=makeItem(el,card);var ix=slip.findIndex(function(x){return x.key===item.key});if(ix>=0){slip.splice(ix,1);showToast('اتشالت من الورقة')}else{slip.push(item);showToast('اتضافت للورقة')}saveSlip();mark()});
document.getElementById('slipCopy').onclick=function(){if(!slip.length)return;var txt='ورقة سيجما\n'+slip.map(function(x,i){return (i+1)+'. '+x.text}).join('\n');function done(){showToast('الورقة اتنسخت')}function fallback(){var ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();try{document.execCommand('copy')}catch(e){}ta.remove();done()}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(done).catch(fallback)}else fallback()};
document.getElementById('slipClear').onclick=function(){slip=[];saveSlip();mark();showToast('الورقة اتمسحت')};
function fixNums(){document.querySelectorAll('.choices,.why').forEach(function(root){var walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);var nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);nodes.forEach(function(node){if(!node.nodeValue||!/\\d/.test(node.nodeValue))return;if(node.parentElement&&node.parentElement.tagName==='BDI')return;var parts=node.nodeValue.split(/(\\d+(?:\\.\\d+)?%?[.]?)/g);if(parts.length<2)return;var frag=document.createDocumentFragment();parts.forEach(function(part){if(/^\\d/.test(part)){var b=document.createElement('bdi');b.setAttribute('dir','ltr');b.textContent=part;frag.appendChild(b)}else frag.appendChild(document.createTextNode(part))});node.parentNode.replaceChild(frag,node)})})}
var list=document.getElementById('list');var busy=false;function refresh(){if(busy)return;busy=true;setTimeout(function(){fixNums();mark();busy=false},40)}
if(list&&window.MutationObserver){new MutationObserver(refresh).observe(list,{childList:true,subtree:true})}
saveSlip();refresh();
}catch(err){}})();
function syncDayNav(){
 const row=document.getElementById("dates");
 const on=row?row.querySelector("button.on"):null;
 if(on)on.scrollIntoView({behavior:"smooth",inline:"center",block:"nearest"});
 const i=allDates.indexOf(F.date);
 const p=document.getElementById("prevDay");
 const n=document.getElementById("nextDay");
 if(p)p.disabled=i<0; /*11C5*/
 if(n)n.disabled=i===allDates.length-1;
}
function afterFilter(){save();window.scrollTo({top:0,behavior:"smooth"});setTimeout(syncDayNav,60);}
window.moveDay=function(dir){
 let i=allDates.indexOf(F.date);
 if(i<0){if(dir<0)return;if(typeof setF==="function")setF("date",allDates.includes(today)?today:allDates[0]);return;}
 if(i===0&&dir<0){if(typeof setF==="function")setF("date","الكل");return;} i=Math.min(allDates.length-1,Math.max(0,i+dir));
 if(typeof setF==="function")setF("date",allDates[i]);
};
window.resetFilters=function(){
 F.date=allDates.includes(today)?today:(allDates[0]||"الكل");
 F.status="الكل";F.league="الكل";F.q="";F.market="الكل";F.ai="0";F.risk="الكل";F.sort="ai";
 const q=document.getElementById("q");if(q)q.value="";
 if(typeof draw==="function")draw(true);
 setTimeout(afterFilter,220);
};
try{
 const saved=JSON.parse(localStorage.getItem("filters11c")||"null");
 if(saved){
  if(saved.date==="الكل"||allDates.includes(saved.date))F.date=saved.date;
  if(["الكل","آمن","مراجعة","ABSTAIN - لا رهان"].includes(saved.status))F.status=saved.status;
  if(saved.league==="الكل"||CARDS.some(c=>c.league===saved.league))F.league=saved.league;
  if(typeof saved.q==="string"){F.q=saved.q;const q=document.getElementById("q");if(q)q.value=saved.q;}
 }
}catch(e){}
document.addEventListener("click",function(e){
 if(e.target.closest("#dates button,#statuses button,#prevDay,#nextDay"))setTimeout(afterFilter,220);
});
const league=document.getElementById("league");
if(league)league.addEventListener("change",function(){setTimeout(afterFilter,220);});
const q=document.getElementById("q");
if(q)q.addEventListener("input",function(){setTimeout(save,80);});
function addReset(){
 const els=[...document.querySelectorAll("*")];
 const empty=els.find(el=>el.children.length===0&&el.textContent.trim()==="لا توجد ماتشات مطابقة");
 if(empty&&empty.parentElement&&!empty.parentElement.querySelector(".resetFilters")){
  const b=document.createElement("button");
  b.className="resetFilters";b.textContent="تصفير الفلاتر";b.onclick=window.resetFilters;
  empty.parentElement.appendChild(b);
 }
}
new MutationObserver(function(){setTimeout(addReset,30);}).observe(document.body,{childList:true,subtree:true});
if(typeof draw==="function")draw(false);
setTimeout(function(){syncDayNav();addReset();},80);
})();
</script>
<div class="sigma-signature-footer">🧠 Mahmoud Emad</div></html>
"""

html = html.replace("__DATA__", json.dumps(cards, ensure_ascii=False))
with open("sigma_cards.html", "w", encoding="utf-8") as f:
    f.write(html)

status_counts = {}
for c in cards:
    status_counts[c["cls"]] = status_counts.get(c["cls"], 0) + 1
print("ELO_TEAMS", len(elo))
print("SIGMA_RHO", SIGMA_RHO, "HISTORY_MATCHES", history_matches, "LEAGUE_AVG", round(league_avg, 3))
print("WITH_CHOICES", sum(1 for c in cards if c["choices"]))
print("STATUS", status_counts)
print("TOTAL", len(cards), "AFTER_DEDUPE", len(kept), "DUPLICATES_MARKED", len(dups))
print("WROTE data/cards_simple.json sigma_cards.html")

# SIGMA_ASSISTANT_INJECT_V1
try:
    with open('sigma_cards.html', encoding='utf-8') as _f:
        _html = _f.read()
    _tag = '<script src="sigma_assistant.js?v=1"></script>'
    if _tag not in _html:
        with open('sigma_cards.html', 'a', encoding='utf-8') as _f:
            _f.write('\n' + _tag + '\n')
    print('ASSISTANT_INJECT_OK')
except Exception as _e:
    print('ASSISTANT_INJECT_ERR', repr(_e))

