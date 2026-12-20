import json, os, re, shutil
from datetime import datetime

TODAY = "2026-12-19"
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = "backup_repair_" + stamp
os.makedirs(backup, exist_ok=True)
for p in ["data/elo.json","data/history.json","data/pending.json","data/learning_stats.json","data/matches.json","data/sigma_matches.json"]:
    if os.path.exists(p):
        shutil.copy2(p, os.path.join(backup, os.path.basename(p)))
print("BACKUP:", backup)

def load(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print("LOAD ERROR", p, e)
        return None

def write(p, obj):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    print("WROTE", p, os.path.getsize(p), "bytes")

def sample(name, x):
    print("\n===", name, type(x).__name__, "len=", len(x) if hasattr(x, "__len__") else "-")
    if isinstance(x, dict):
        print("keys:", list(x.keys())[:15])
    if isinstance(x, list) and x and isinstance(x[0], dict):
        print("first keys:", list(x[0].keys())[:20])

def num(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        try:
            return float(x)
        except:
            return None
    return None

META = {"version","date","count","updated","updated_at","last_learned","history_count","teams_learned","avg_home","avg_away","gold_count","gold_rate"}
def extract_elo(x):
    elo = {}
    if isinstance(x, dict):
        for k, v in x.items():
            if k in META:
                continue
            n = num(v)
            if n is not None and len(str(k)) > 1:
                elo[str(k)] = n
            elif isinstance(v, dict):
                name = v.get("team") or v.get("name") or v.get("club") or k
                for kk in ["elo","rating","score","points","value","strength"]:
                    n = num(v.get(kk))
                    if n is not None and name not in META:
                        elo[str(name)] = n
                        break
        if len(elo) < 10:
            for v in x.values():
                if isinstance(v, (dict, list)):
                    elo.update(extract_elo(v))
    elif isinstance(x, list):
        for item in x:
            if isinstance(item, dict):
                name = item.get("team") or item.get("name") or item.get("club") or item.get("team_name")
                for kk in ["elo","rating","score","points","value","strength"]:
                    n = num(item.get(kk))
                    if name and n is not None:
                        elo[str(name)] = n
                        break
    return elo

def get_list(raw):
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for k in ["matches","fixtures","predictions","history","results","data","items","response"]:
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

def item_date(item):
    if not isinstance(item, dict):
        return ""
    for k in ["date","match_date","fixture_date","kickoff","kickoff_date","datetime","match_time","time"]:
        v = item.get(k)
        if isinstance(v, str):
            m = re.search(r"(20\d\d-\d{2}-\d{2})", v)
            if m:
                return m.group(1)
    for k, v in item.items():
        if isinstance(v, str) and any(t in k.lower() for t in ["date","kickoff","time"]):
            m = re.search(r"(20\d\d-\d{2}-\d{2})", v)
            if m:
                return m.group(1)
    return ""

def score_pair(item):
    if not isinstance(item, dict):
        return None
    pairs = [("home_score","away_score"),("goals_home","goals_away"),("home_goals","away_goals"),("score_home","score_away"),("ft_home","ft_away")]
    for hk, ak in pairs:
        h, a = num(item.get(hk)), num(item.get(ak))
        if h is not None and a is not None:
            return int(h), int(a)
    for k in ["score","ft_score","full_time_score","final_score","result_score"]:
        v = item.get(k)
        if isinstance(v, str):
            m = re.search(r"(\d+)\s*-\s*(\d+)", v)
            if m:
                return int(m.group(1)), int(m.group(2))
    return None

def team_name(v):
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, dict):
        return str(v.get("name") or v.get("team") or v.get("club") or "").strip()
    return ""

def teams_of(item):
    out = []
    if isinstance(item, dict):
        for k in ["home","away","home_team","away_team","team_home","team_away","homeTeam","awayTeam"]:
            n = team_name(item.get(k))
            if n:
                out.append(n)
    return out

def dedupe_key(item):
    if isinstance(item, dict):
        t = teams_of(item)
        d = item_date(item)
        if len(t) >= 2:
            return d + "|" + t[0].lower() + "|" + t[1].lower()
    return json.dumps(item, ensure_ascii=False, sort_keys=True)

def is_fake(item):
    if isinstance(item, dict):
        for k, v in item.items():
            if k.lower() in ["source","status","type","note","verified"] and isinstance(v, str):
                if re.search(r"fake|dummy|test", v, re.I):
                    return True
    return False

ratings = load("data/ratings.json")
sample("ratings", ratings)
elo = extract_elo(ratings)
print("ELO TEAMS:", len(elo))
print("ELO TOP:", sorted(elo.items(), key=lambda x: x[1], reverse=True)[:5])
if len(elo) >= 10:
    write("data/elo.json", dict(sorted(elo.items(), key=lambda x: x[1], reverse=True)))
else:
    print("STOP: elo structure unknown, elo.json not changed")

hist_raw = load("data/history_api_football.json")
sample("history_api_football", hist_raw)
hist_list = get_list(hist_raw)
print("HISTORY RAW LIST:", len(hist_list))
if hist_list and isinstance(hist_list[0], dict):
    print("history first keys:", list(hist_list[0].keys())[:20])

clean, seen, excluded = [], set(), 0
for item in hist_list:
    if is_fake(item):
        excluded += 1
        continue
    k = dedupe_key(item)
    if k in seen:
        continue
    seen.add(k)
    clean.append(item)
print("HISTORY CLEAN:", len(clean), "EXCLUDED FAKE/TEST:", excluded)

all_current = []
for p in ["data/matches.json", "data/sigma_matches.json"]:
    raw = load(p)
    sample(p, raw)
    lst = get_list(raw)
    print(p, "list:", len(lst))
    all_current.extend(lst)

pending, finished, past_no_score, seen2 = [], [], 0, set()
for item in all_current:
    k = dedupe_key(item)
    if k in seen2:
        continue
    seen2.add(k)
    d = item_date(item)
    if d and d < TODAY and score_pair(item):
        finished.append(item)
    elif not d or d >= TODAY:
        pending.append(item)
    else:
        past_no_score += 1
print("PENDING:", len(pending), "FINISHED MOVED:", len(finished), "PAST NO SCORE:", past_no_score)

added = 0
for item in finished:
    if is_fake(item):
        continue
    k = dedupe_key(item)
    if k not in seen:
        seen.add(k)
        clean.append(item)
        added += 1
print("FINISHED ADDED TO HISTORY:", added)

if len(clean) >= 10:
    write("data/history.json", clean)
    write("data/pending.json", pending)
    write("data/finished_moved.json", finished)

    teams, hg, ag, scored = set(), 0, 0, 0
    for item in clean:
        for t in teams_of(item):
            teams.add(t)
        sp = score_pair(item)
        if sp:
            hg += sp[0]
            ag += sp[1]
            scored += 1
    stats = load("data/learning_stats.json") or {}
    stats["previous_last_learned"] = stats.get("last_learned")
    stats["history_count"] = len(clean)
    stats["teams_learned_repair"] = len(teams)
    if len(teams) > (num(stats.get("teams_learned")) or 0):
        stats["teams_learned"] = len(teams)
    if scored:
        stats["avg_home"] = round(hg / scored, 3)
        stats["avg_away"] = round(ag / scored, 3)
        stats["scored_matches_repair"] = scored
    stats["repaired_at"] = datetime.now().isoformat(timespec="seconds")
    stats["last_learned"] = stats["repaired_at"]
    stats["repair_source"] = "history_api_football + finished matches, fake excluded"
    write("data/learning_stats.json", stats)
    print("LEARNING:", stats)
else:
    print("STOP: history structure unknown, history files not changed")

log_raw = load("data/sigma_prediction_log.json")
sample("sigma_prediction_log", log_raw)
print("PREDICTION LOG LIST:", len(get_list(log_raw)))
print("\nDONE - NO DELETE - NO PUSH")
