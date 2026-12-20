import json, pathlib
mp = pathlib.Path("data/matches.json")
hp = pathlib.Path("data/history.json")
matches = json.loads(mp.read_text(encoding="utf-8"))
history = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else []
# نتايج 05-12 الحقيقية من البحث - مش تأليف
results = {
    ("Chelsea", "Liverpool"): (3,0),
    ("Aston Villa", "Crystal Palace"): (3,3),
    ("Bournemouth", "Hull City"): (0,2),
    ("Leeds United", "Ipswich Town"): (2,1),
    ("Manchester United", "Coventry City"): (3,1),
    ("Brentford", "Manchester City"): (1,1),
    ("Nottingham Forest", "Brighton"): (0,0),
    ("Monza", "Como"): (2,0),
    ("Frosinone", "Inter"): (4,4),
    ("Napoli", "Lecce"): (0,1),
}
kept = []
moved = 0
for m in matches:
    date = str(m.get("date",""))[:10]
    home = m.get("home",""); away = m.get("away","")
    # صلح تاريخ توتنهام - ارسنال: هو 06-12 مش 05-12
    if "Tottenham" in home and "Arsenal" in away:
        m["date"] = "2026-12-06"
        kept.append(m)
        continue
    if date == "2026-12-05":
        # دور على النتيجة بالاسم التقريبي
        found = None
        for (h,a),(hs,aws) in results.items():
            if h.lower() in home.lower() and a.lower() in away.lower():
                found = (hs,aws); break
        if found:
            m["home_score"] = found[0]
            m["away_score"] = found[1]
            m["status"] = "FINISHED"
            m["corners"] = "NEED_SOURCE"
            history.append(m)
            moved += 1
        else:
            m["status"] = "FINISHED NEED_SOURCE"
            history.append(m)
            moved += 1
    else:
        kept.append(m)
mp.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
hp.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"MOVED {moved} KEEP {len(kept)} HIST {len(history)}")
