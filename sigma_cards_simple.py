import json, collections, re, unicodedata, math
from datetime import date

d = json.load(open("data/predictions_2027_clean.json", encoding="utf-8"))
ms = d["matches"]

def norm(s):
    s = str(s).lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.replace("man city", "manchester city").replace("man utd", "manchester united")
    s = s.replace("fc bayern munchen", "bayern munich").replace("bayern munchen", "bayern munich")
    s = re.sub(r"[^0-9a-z]+", " ", s)
    stop = {"fc", "afc", "cf", "cfc", "sc", "club", "sv", "tsg", "fsv", "vfl", "ac", "as", "ss", "us", "acf", "calcio", "1913", "1"}
    s = " ".join(x for x in s.split() if x not in stop)
    alias = {
        "newcastle united": "newcastle",
        "tottenham hotspur": "tottenham",
        "brighton hove albion": "brighton",
        "west ham united": "west ham",
        "leeds united": "leeds",
        "wolverhampton wanderers": "wolverhampton",
        "wolves": "wolverhampton",
    }
    return alias.get(s, s)

def priority(m):
    p = 0
    if m.get("source_tier") != "NEED_SOURCE": p += 50
    f = m.get("source_file", "")
    if f.endswith("all_matches_v3.json"): p += 40
    elif f.endswith("pending.json"): p += 35
    elif f.endswith("sigma_bulk_predictions.json"): p += 30
    elif f.endswith("matches.json"): p += 10
    return p

for m in ms:
    m["_league"] = m.get("league_clean", "").strip()
    m["_nh"] = norm(m.get("home", ""))
    m["_na"] = norm(m.get("away", ""))
    m["_d"] = date.fromisoformat(m["date"])

kept, dups = [], []
for m in sorted(ms, key=lambda x: -priority(x)):
    dup = None
    for k in kept:
        if k["_league"] == m["_league"] and k["_nh"] == m["_nh"] and k["_na"] == m["_na"] and abs((m["_d"] - k["_d"]).days) <= 2:
            dup = k
            break
    if dup:
        dups.append(m)
    else:
        kept.append(m)
kept.sort(key=lambda x: (x["date"], x["_league"], x["home"]))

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

def prob(v):
    try:
        x = float(v)
    except:
        return None
    if x > 1: x = x / 100
    return max(0, min(1, x))

def num(v):
    try: return float(v)
    except: return None

elo = {}
try:
    raw = json.load(open("data/elo.json", encoding="utf-8"))
    def add_elo(k, v):
        if isinstance(v, (int, float)):
            elo[norm(k)] = float(v)
        elif isinstance(v, dict):
            for key in ["rating", "elo", "value", "score"]:
                if isinstance(v.get(key), (int, float)):
                    elo[norm(k)] = float(v[key])
                    break
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, dict) and k in ["ratings", "teams", "elo"]:
                for kk, vv in v.items(): add_elo(kk, vv)
            else:
                add_elo(k, v)
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                name = item.get("team") or item.get("name")
                if name: add_elo(name, item)
except:
    pass

cards = []
for m in kept:
    home, away = m.get("home", ""), m.get("away", "")
    tier = m.get("source_tier", "NEED_SOURCE")
    xg = num(getf(m, ["expectedGoals", "expected_goals", "xg_total", "total_xg", "expected_total_goals"]))
    if xg is None:
        xgh = num(getf(m, ["xG_home", "xg_home", "expected_home_goals"]))
        xga = num(getf(m, ["xG_away", "xg_away", "expected_away_goals"]))
        if xgh is not None and xga is not None:
            xg = xgh + xga
    corners = num(getf(m, ["corners", "expectedCorners", "expected_corners", "corner_total"]))
    eh, ea = elo.get(norm(home)), elo.get(norm(away))
    lineup = bool(getf(m, ["lineup_confirmed", "confirmed_lineup", "lineups_confirmed"]))

    cand = []
    ph = prob(getf(m, ["prob_home", "home_prob", "p_home", "prob_1", "homeWin", "home_win", "1", "home"]))
    pd = prob(getf(m, ["prob_draw", "draw_prob", "p_draw", "prob_x", "draw", "x"]))
    pa = prob(getf(m, ["prob_away", "away_prob", "p_away", "prob_2", "awayWin", "away_win", "2", "away"]))
    o15 = prob(getf(m, ["over15", "over_15", "prob_over15", "over1_5"]))
    o25 = prob(getf(m, ["over25", "over_25", "prob_over25", "over2_5"]))
    u35 = prob(getf(m, ["under35", "under_35", "prob_under35", "under3_5"]))
    btts = prob(getf(m, ["btts", "prob_btts", "both_teams_score"]))
    if ph is not None: cand.append((f"فوز {home}", ph, 0))
    if pd is not None: cand.append(("تعادل", pd, 0))
    if pa is not None: cand.append((f"فوز {away}", pa, 0))
    if o15 is None and xg is not None and xg >= 2.8:
        o15 = 1 - math.exp(-xg) * (1 + xg)
    if u35 is None and xg is not None and xg <= 1.8:
        u35 = sum(math.exp(-xg) * xg**k / math.factorial(k) for k in range(4))
    if o15 is not None: cand.append(("Over 1.5 أهداف", o15, 0.02))
    if o25 is not None: cand.append(("Over 2.5 أهداف", o25, 0))
    if u35 is not None: cand.append(("Under 3.5 أهداف", u35, 0.02))
    if btts is not None: cand.append(("الفريقين يسجلوا", btts, 0))

    pick = getf(m, ["pick", "best_bet", "bet", "selection"])
    conf = prob(getf(m, ["confidence", "prob", "probability"]))
    if pick and conf is not None:
        cand.append((str(pick), conf, 0.01))
    if not cand and eh is not None and ea is not None:
        diff = eh - ea
        p = 1 / (1 + 10 ** (-abs(diff) / 400))
        cand.append((f"فوز {home if diff >= 0 else away}", p, 0))

    if cand:
        bet, bp, _ = max(cand, key=lambda x: x[1] + x[2])
    else:
        bet, bp = "لا اختيار", None

    reasons = []
    if tier == "NEED_SOURCE":
        reasons.append("المصدر غير موثق، فده مش رهان")
    else:
        reasons.append("المصدر مسمى: " + tier.replace("SOURCE_NAMED_", ""))
    if eh is not None and ea is not None:
        strong = home if eh >= ea else away
        reasons.append(f"Elo أعلى عند {strong} بفرق {abs(int(eh - ea))} نقطة")
    if xg is not None:
        if xg >= 2.8:
            reasons.append(f"الأهداف المتوقعة {xg:.2f}، فالآمن Over 1.5 بدل Over 2.5")
        elif xg <= 1.8:
            reasons.append(f"الأهداف المتوقعة {xg:.2f}، الماتش مقفول نسبيا فUnder 3.5 أأمن")
        else:
            reasons.append(f"الأهداف المتوقعة {xg:.2f}")
    if bp is not None:
        reasons.append(f"احتمال الاختيار {bp * 100:.1f}%، وحد الأمان عندنا 85%")
    if corners is not None:
        reasons.append(f"الركنيات المتوقعة {corners:.1f}")
    old_reason = getf(m, ["opinion_ar", "opinion", "reason", "evidenceAr", "evidenceEn"])
    if isinstance(old_reason, str) and 5 < len(old_reason) < 180:
        reasons.append(old_reason)

    risks = []
    if tier == "NEED_SOURCE": risks.append("المصدر غير موثق")
    if bp is None: risks.append("لا توجد احتمالات كافية")
    elif bp < 0.85: risks.append("النسبة أقل من 85%")
    if not lineup: risks.append("التشكيل غير مؤكد")

    if tier == "NEED_SOURCE" or bp is None or bp < 0.65:
        status, cls = "ABSTAIN - لا رهان", "abstain"
    elif bp >= 0.85 and lineup:
        status, cls = "آمن", "safe"
    else:
        status, cls = "مراجعة", "review"

    cards.append({
        "date": m["date"], "time": m.get("time", ""), "league": m["_league"],
        "home": home, "away": away, "bet": bet,
        "prob": round(bp * 100, 1) if bp is not None else None,
        "status": status, "cls": cls, "reasons": reasons[:4],
        "risk": "، ".join(risks) if risks else "لا خطر واضح",
        "source": tier,
    })

out = {"count": len(cards), "duplicates_marked": len(dups), "cards": cards}
with open("data/cards_simple.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

html = """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sigma Cards</title>
<style>
body{font-family:system-ui;background:#0b1020;color:#fff;margin:0;padding:14px}
h1{font-size:24px;margin:4px 0 12px}.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
button,input{font-size:16px;border-radius:12px;border:0;padding:10px 14px}
button{background:#1d2a4d;color:#fff}button.on{background:#00a86b}
input{flex:1;min-width:160px}.card{background:#151d33;border-radius:18px;padding:16px;margin:12px 0}
.meta{color:#aeb9d4;font-size:14px}.teams{font-size:21px;font-weight:800;line-height:1.5;margin:8px 0}
.bet{font-size:19px;font-weight:800;padding:12px;border-radius:14px;background:#22345f}
.safe .bet{background:#075e3a}.review .bet{background:#7a5200}.abstain .bet{background:#3a3f4d}
ul{margin:10px 0;padding-right:20px;line-height:1.8}.risk{color:#ffd166;line-height:1.7}
</style>
<h1>كروت سيجما البسيطة</h1>
<div class="bar">
<button onclick="setDays(0,this)">النهارده</button>
<button onclick="setDays(1,this)">بكره</button>
<button class="on" onclick="setDays(7,this)">7 أيام</button>
<button onclick="setDays(30,this)">30 يوم</button>
<button onclick="setDays(9999,this)">الكل</button>
<input id="q" placeholder="ابحث عن فريق أو دوري" oninput="render()">
</div>
<div id="count"></div><div id="app"></div>
<script>
const CARDS=__DATA__;let days=7;
function esc(s){return String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function setDays(n,b){days=n;document.querySelectorAll('button').forEach(x=>x.classList.remove('on'));b.classList.add('on');render()}
function render(){
 const q=document.getElementById('q').value.trim().toLowerCase();
 const today=new Date();today.setHours(0,0,0,0);
 const rows=CARDS.filter(c=>{
   const d=new Date(c.date+'T00:00:00');const diff=Math.round((d-today)/86400000);
   const text=(c.home+' '+c.away+' '+c.league+' '+c.bet).toLowerCase();
   return diff>=0&&diff<=days&&(!q||text.includes(q));
 });
 document.getElementById('count').textContent='عدد الكروت: '+rows.length;
 document.getElementById('app').innerHTML=rows.map(c=>`
 <div class="card ${c.cls}">
  <div class="meta">${esc(c.date)} ${esc(c.time)} | ${esc(c.league)}</div>
  <div class="teams">${esc(c.home)}<br>ضد ${esc(c.away)}</div>
  <div class="bet">${esc(c.bet)}${c.prob!==null?' - '+c.prob+'%':''}<br>${esc(c.status)}</div>
  <b>ليه؟</b><ul>${c.reasons.map(r=>'<li>'+esc(r)+'</li>').join('')}</ul>
  <div class="risk"><b>الخطر:</b> ${esc(c.risk)}</div>
 </div>`).join('');
}
render();
</script></html>"""
html = html.replace("__DATA__", json.dumps(cards, ensure_ascii=False))
with open("sigma_cards.html", "w", encoding="utf-8") as f:
    f.write(html)

print("TOTAL", len(ms), "AFTER_DEDUPE", len(cards), "DUPLICATES_MARKED", len(dups))
print("STATUS", dict(collections.Counter(c["status"] for c in cards)))
print("\nSAMPLE CARDS")
for c in cards[:5]:
    print(c["date"], c["league"], c["home"], "vs", c["away"])
    print(" ", c["bet"], c["prob"], c["status"])
    print("  ليه:", " | ".join(c["reasons"]))
    print("  الخطر:", c["risk"])
print("DONE - sigma_cards.html - NO DELETE - NO PUSH")
