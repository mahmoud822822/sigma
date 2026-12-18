#!/usr/bin/env python3
"""Sigma Engine v2 — Dixon-Coles/Poisson + Elo + weighted form (last 5)
+ self-learning + free data sources with GitHub Secrets and fallbacks.
Python standard library only, so GitHub Actions needs no installs.

Data source order:
1) Football-Data.org  if FOOTBALL_DATA_TOKEN secret exists
2) API-Football       if API_FOOTBALL_KEY secret exists
3) ESPN public scoreboard JSON (no key) as free fallback
4) TheSportsDB free day events as second fallback
Existing researched predictions are never replaced by fake data.
Outputs: predictions.json + history.json (repo root, read by the site)
and mirrors in data/ for compatibility.
"""
import json, math, os, sys, unicodedata, urllib.request
from datetime import date, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
LEAGUES = {
    "eng.1": ("Premier League", "الدوري الإنجليزي"),
    "esp.1": ("La Liga", "الدوري الإسباني"),
    "ita.1": ("Serie A", "الدوري الإيطالي"),
    "ger.1": ("Bundesliga", "الدوري الألماني"),
    "fra.1": ("Ligue 1", "الدوري الفرنسي"),
    "caf.champions": ("CAF Champions League", "دوري أبطال أفريقيا"),
    "caf.confed": ("CAF Confederation Cup", "الكونفدرالية الأفريقية"),
}
ALIASES = {
    "pyramids fc": "pyramids", "al hilal omdurman": "al hilal",
    "zamalek sc": "zamalek", "young africans sc": "young africans",
    "al ahly": "al ahly", "raja casablanca": "raja casablanca",
    "fc bayern munchen": "bayern munich", "bayern munchen": "bayern munich",
    "internazionale": "inter", "inter milan": "inter",
    "rc deportivo la coruna": "deportivo la coruna",
    "deportivo de la coruna": "deportivo la coruna",
}

def load(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def save(path, value):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)

def load_all():
    matches = load(os.path.join(BASE, "predictions.json"), None)
    if matches is None:
        matches = load(os.path.join(DATA, "matches.json"), [])
    history = load(os.path.join(BASE, "history.json"), None)
    if history is None:
        history = load(os.path.join(DATA, "history.json"), [])
    weights = load(os.path.join(DATA, "weights.json"),
                   {"home": 1.0, "form": 1.0, "injury": 1.0, "baseBlend": 0.65})
    elo = load(os.path.join(DATA, "elo.json"), {})
    return matches, history, weights, elo

def save_all(matches, history, weights, elo):
    save(os.path.join(BASE, "predictions.json"), matches)
    save(os.path.join(BASE, "history.json"), history)
    save(os.path.join(DATA, "matches.json"), matches)
    save(os.path.join(DATA, "history.json"), history)
    save(os.path.join(DATA, "weights.json"), weights)
    save(os.path.join(DATA, "elo.json"), elo)

def norm(name):
    text = unicodedata.normalize("NFKD", (name or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    for junk in [" fc", " sc", " cf", " ac "]:
        text = text.replace(junk, " ")
    text = " ".join(text.split())
    return ALIASES.get(text, text)

def key(m):
    return (m.get("date"), norm(m.get("home")), norm(m.get("away")))

# ---------------- Free data sources ----------------

def http_json(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "Sigma/2.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def blank(item):
    item.setdefault("corners", "9-12")
    item.setdefault("score", "1-1")
    item.setdefault("evidenceAr", "مباراة حقيقية من مصدر البيانات؛ الاستنتاج من المحرك لحد ما تتحدث أخبارها.")
    item.setdefault("evidenceEn", "Real fixture from the data source; engine inference until news is updated.")
    return item

def fetch_football_data(days):
    token = os.environ.get("FOOTBALL_DATA_TOKEN")
    if not token:
        return []
    out = []
    start, end = days[0].isoformat(), days[-1].isoformat()
    data = http_json(
        f"https://api.football-data.org/v4/matches?dateFrom={start}&dateTo={end}",
        {"X-Auth-Token": token})
    for m in data.get("matches", []):
        score = ((m.get("score") or {}).get("fullTime") or {})
        finished = m.get("status") == "FINISHED"
        out.append(blank({
            "id": str(m.get("id")), "date": (m.get("utcDate") or "")[:10],
            "time": (m.get("utcDate") or "")[11:16],
            "league": (m.get("competition") or {}).get("name", "Football"),
            "leagueAr": (m.get("competition") or {}).get("name", "كرة قدم"),
            "home": m["homeTeam"]["name"], "away": m["awayTeam"]["name"],
            "homeAr": m["homeTeam"]["name"], "awayAr": m["awayTeam"]["name"],
            "status": "finished" if finished else "scheduled",
            "actual": f"{score.get('home',0)}-{score.get('away',0)}" if finished else None,
        }))
    return out

def fetch_api_football(days):
    key_env = os.environ.get("API_FOOTBALL_KEY")
    if not key_env:
        return []
    out = []
    for day in days:
        data = http_json(
            f"https://v3.football.api-sports.io/fixtures?date={day.isoformat()}",
            {"x-apisports-key": key_env})
        for m in data.get("response", []):
            status = ((m.get("fixture") or {}).get("status") or {}).get("short")
            finished = status in ("FT", "AET", "PEN")
            goals = m.get("goals") or {}
            out.append(blank({
                "id": str((m.get("fixture") or {}).get("id")),
                "date": ((m.get("fixture") or {}).get("date") or "")[:10],
                "time": ((m.get("fixture") or {}).get("date") or "")[11:16],
                "league": (m.get("league") or {}).get("name", "Football"),
                "leagueAr": (m.get("league") or {}).get("name", "كرة قدم"),
                "home": m["teams"]["home"]["name"], "away": m["teams"]["away"]["name"],
                "homeAr": m["teams"]["home"]["name"], "awayAr": m["teams"]["away"]["name"],
                "status": "finished" if finished else "scheduled",
                "actual": f"{goals.get('home',0)}-{goals.get('away',0)}" if finished else None,
            }))
    return out

def fetch_espn(days):
    out = []
    for day in days:
        for league, (en, ar) in LEAGUES.items():
            try:
                data = http_json(
                    "https://site.api.espn.com/apis/site/v2/sports/soccer/"
                    f"{league}/scoreboard?dates={day.strftime('%Y%m%d')}")
            except Exception as e:
                print(f"ESPN unavailable {league} {day}: {e}")
                continue
            for ev in data.get("events", []):
                comp = (ev.get("competitions") or [{}])[0]
                teams = comp.get("competitors") or []
                if len(teams) < 2:
                    continue
                home = next((t for t in teams if t.get("homeAway") == "home"), teams[0])
                away = next((t for t in teams if t.get("homeAway") == "away"), teams[1])
                state = ((ev.get("status") or {}).get("type") or {}).get("state", "pre")
                out.append(blank({
                    "id": str(ev.get("id")), "date": (ev.get("date") or "")[:10],
                    "time": (ev.get("date") or "")[11:16],
                    "league": en, "leagueAr": ar,
                    "home": home["team"]["displayName"], "away": away["team"]["displayName"],
                    "homeAr": home["team"]["displayName"], "awayAr": away["team"]["displayName"],
                    "status": "finished" if state == "post" else "live" if state == "in" else "scheduled",
                    "actual": f"{home.get('score','0')}-{away.get('score','0')}" if state == "post" else None,
                }))
    return out

def fetch_thesportsdb(days):
    out = []
    for day in days:
        try:
            data = http_json(
                "https://www.thesportsdb.com/api/v1/json/3/eventsday.php"
                f"?d={day.isoformat()}&s=Soccer")
        except Exception as e:
            print(f"TheSportsDB unavailable {day}: {e}")
            continue
        for ev in data.get("events") or []:
            hs, aws = ev.get("intHomeScore"), ev.get("intAwayScore")
            finished = hs is not None and aws is not None
            out.append(blank({
                "id": str(ev.get("idEvent")), "date": ev.get("dateEvent"),
                "time": (ev.get("strTime") or "")[:5],
                "league": ev.get("strLeague") or "Football",
                "leagueAr": ev.get("strLeague") or "كرة قدم",
                "home": ev.get("strHomeTeam"), "away": ev.get("strAwayTeam"),
                "homeAr": ev.get("strHomeTeam"), "awayAr": ev.get("strAwayTeam"),
                "status": "finished" if finished else "scheduled",
                "actual": f"{hs}-{aws}" if finished else None,
            }))
    return out

def fetch_all():
    days = [date.today() + timedelta(days=o) for o in range(-1, 4)]
    for name, fn in [("Football-Data.org", fetch_football_data),
                     ("API-Football", fetch_api_football),
                     ("ESPN fallback", fetch_espn),
                     ("TheSportsDB fallback", fetch_thesportsdb)]:
        try:
            items = fn(days)
        except Exception as e:
            print(f"{name} failed: {e}")
            items = []
        if items:
            print(f"Data source: {name} returned {len(items)} real events.")
            return items
    print("All sources unavailable; keeping existing real data.")
    return []

# ---------------- Ratings, form, Dixon-Coles ----------------

def weighted_form(team, history):
    """Weighted moving average of last 5 results: newest weighs most.
    Returns -1..+1. Falls back to 0 when no history exists."""
    results = []
    for h in reversed(history):
        if not h.get("actual"):
            continue
        hg, ag = [int(x) for x in h["actual"].split("-")]
        if norm(h.get("home")) == norm(team):
            results.append(1 if hg > ag else 0 if hg == ag else -1)
        elif norm(h.get("away")) == norm(team):
            results.append(1 if ag > hg else 0 if hg == ag else -1)
        if len(results) == 5:
            break
    if not results:
        return None
    weights = list(range(len(results), 0, -1))
    return sum(r * w for r, w in zip(results, weights)) / sum(weights)

def poisson(k, lam):
    return math.exp(-lam) * lam ** k / math.factorial(k)

def dixon_coles_tau(i, j, lh, la, rho=-0.08):
    if i == 0 and j == 0: return 1 - lh * la * rho
    if i == 0 and j == 1: return 1 + lh * rho
    if i == 1 and j == 0: return 1 + la * rho
    if i == 1 and j == 1: return 1 - rho
    return 1.0

def expected_goals(m, w, elo, history):
    home_attack = m.get("homeAttack", 1.45)
    away_attack = m.get("awayAttack", 1.20)
    home_defense = m.get("homeDefense", 1.15)
    away_defense = m.get("awayDefense", 1.35)
    home_form = weighted_form(m.get("home"), history)
    away_form = weighted_form(m.get("away"), history)
    if home_form is None: home_form = m.get("homeForm", 0.0)
    if away_form is None: away_form = m.get("awayForm", 0.0)
    elo_home = elo.get(norm(m.get("home")), 1500)
    elo_away = elo.get(norm(m.get("away")), 1500)
    elo_diff = (elo_home + 60 - elo_away)  # +60 home advantage in Elo points
    lh = home_attack * away_defense / 1.35
    la = away_attack * home_defense / 1.35
    lh *= 1 + w["home"] * 0.12
    lh *= 1 + w["form"] * home_form * 0.10
    la *= 1 + w["form"] * away_form * 0.10
    lh *= math.exp(max(-0.35, min(0.35, elo_diff / 900)))
    la *= math.exp(max(-0.35, min(0.35, -elo_diff / 900)))
    lh *= max(0.72, 1 - w["injury"] * m.get("homeInjuries", 0) * 0.025)
    la *= max(0.72, 1 - w["injury"] * m.get("awayInjuries", 0) * 0.025)
    return max(0.15, min(4.2, lh)), max(0.10, min(3.8, la)), elo_home, elo_away

def predict(m, w, elo, history):
    lh, la, elo_home, elo_away = expected_goals(m, w, elo, history)
    home = draw = away = over25 = btts = total = 0.0
    best_score, best_p = "1-1", 0.0
    for i in range(9):
        for j in range(9):
            p = poisson(i, lh) * poisson(j, la) * dixon_coles_tau(i, j, lh, la)
            total += p
            if i > j: home += p
            elif i == j: draw += p
            else: away += p
            if i + j > 2.5: over25 += p
            if i > 0 and j > 0: btts += p
            if p > best_p:
                best_p, best_score = p, f"{i}-{j}"
    model = [home / total * 100, draw / total * 100, away / total * 100]
    over25, btts = over25 / total * 100, btts / total * 100
    if m.get("probs") and m.get("researched", True):
        # Blend from the immutable researched base every run, so hourly
        # updates never drift probabilities further and further.
        m.setdefault("baseProbs", list(m["probs"]))
        m.setdefault("baseOver25", m.get("over25", round(over25)))
        m.setdefault("baseBtts", m.get("btts", round(btts)))
        blend = w.get("baseBlend", 0.8)
        has_ratings = all(k in m for k in
                          ("homeAttack", "awayAttack", "homeDefense", "awayDefense"))
        if has_ratings:
            probs = [round(blend * b + (1 - blend) * x) for b, x in zip(m["baseProbs"], model)]
            m["over25"] = round(blend * m["baseOver25"] + (1 - blend) * over25)
            m["btts"] = round(blend * m["baseBtts"] + (1 - blend) * btts)
        else:
            # Researched news/standings probabilities stay exact until real
            # team ratings are supplied; defaults must not distort them.
            probs = list(m["baseProbs"])
            m["over25"], m["btts"] = m["baseOver25"], m["baseBtts"]
    else:
        probs = [round(x) for x in model]
        m["over25"], m["btts"], m["score"] = round(over25), round(btts), best_score
        m["researched"] = False
    probs[probs.index(max(probs))] += 100 - sum(probs)
    m["probs"] = probs
    m["expectedGoals"] = [round(lh, 2), round(la, 2)]
    m["elo"] = [round(elo_home), round(elo_away)]
    m["confidence"] = max(probs + [m["over25"], 100 - m["over25"], m["btts"], 100 - m["btts"]])
    return m

# ---------------- Self-learning ----------------

def learn(history, weights, elo):
    graded = [h for h in history if h.get("probs") and h.get("actual")]
    if not graded:
        print("No finished graded matches yet; weights and Elo unchanged.")
        return
    brier = home_bias = 0.0
    for h in graded:
        hg, ag = [int(x) for x in h["actual"].split("-")]
        outcome = 0 if hg > ag else 1 if hg == ag else 2
        for i, p in enumerate(h["probs"]):
            brier += ((p / 100) - (1 if i == outcome else 0)) ** 2
        home_bias += (1 if outcome == 0 else 0) - h["probs"][0] / 100
        h["correct"] = max(range(3), key=lambda i: h["probs"][i]) == outcome
        if not h.get("eloUpdated"):
            hk, ak = norm(h.get("home")), norm(h.get("away"))
            rh, ra = elo.get(hk, 1500), elo.get(ak, 1500)
            expected = 1 / (1 + 10 ** (-((rh + 60 - ra) / 400)))
            actual = 1 if hg > ag else 0.5 if hg == ag else 0
            margin = 1 + math.log1p(abs(hg - ag)) * 0.35
            delta = 20 * margin * (actual - expected)
            elo[hk], elo[ak] = round(rh + delta, 1), round(ra - delta, 1)
            h["eloUpdated"] = True
    brier /= len(graded)
    weights["home"] = max(0.4, min(1.8, weights["home"] + home_bias / len(graded) * 0.25))
    if brier > 0.62:
        weights["baseBlend"] = min(0.85, weights.get("baseBlend", 0.65) + 0.02)
    elif brier < 0.48:
        weights["baseBlend"] = max(0.45, weights.get("baseBlend", 0.65) - 0.01)
    weights["brier"] = round(brier, 4)
    weights["learnedFrom"] = len(graded)
    print(f"Learned from {len(graded)} matches. Brier={brier:.4f}")

def merge(matches, history, fetched):
    by_key = {key(m): m for m in matches}
    for item in fetched:
        old = by_key.get(key(item))
        if item["status"] == "finished":
            record = dict(old or item)
            record.update({"status": "finished", "actual": item["actual"]})
            if not any(key(h) == key(record) for h in history):
                history.append(record)
            by_key.pop(key(item), None)
        elif old:
            old.update({"status": item["status"],
                        "time": item["time"] or old.get("time", "")})
        else:
            item["researched"] = False
            by_key[key(item)] = item
    return sorted(by_key.values(), key=lambda m: (m.get("date", ""), m.get("time", "")))

def main():
    matches, history, weights, elo = load_all()
    if "--fetch" in sys.argv:
        matches = merge(matches, history, fetch_all())
    if "--learn" in sys.argv or "--fetch" in sys.argv:
        learn(history, weights, elo)
    matches = [predict(m, weights, elo, history)
               for m in matches if m.get("status") != "finished"]
    save_all(matches, history, weights, elo)
    print(f"Sigma updated predictions.json: {len(matches)} upcoming, {len(history)} in history.")

if __name__ == "__main__":
    main()
