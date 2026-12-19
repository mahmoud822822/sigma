import json,pathlib,math
from collections import defaultdict
mp=pathlib.Path("data/matches.json"); hp=pathlib.Path("data/history.json")
raw=json.loads(mp.read_text(encoding="utf-8"))
ms=raw.get("matches") if isinstance(raw,dict) else raw
hist=json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else []
if isinstance(hist,dict): hist=hist.get("matches") or []
from datetime import datetime,timezone,timedelta; today=(datetime.now(timezone.utc)+timedelta(hours=2)).date().isoformat(); kept=[]; moved=0
for m in ms:
 d=str(m.get("date") or "")[:10] if isinstance(m,dict) else ""
 if isinstance(m,dict) and d and d<today:
  m["status"]="FINISHED NEED_SOURCE" if m.get("home_score") is None else "FINISHED"
  hist.append(m); moved+=1
 else: kept.append(m)
ms=kept
print(f"AUTO MOVED {moved} KEEP {len(ms)} HIST {len(hist)}")
th_s=defaultdict(list); th_c=defaultdict(list); ta_s=defaultdict(list); ta_c=defaultdict(list); th=0; ta=0; n=0
for m in hist:
 if not isinstance(m,dict): continue
 hs=m.get("home_score"); aw=m.get("away_score")
 if hs is None or aw is None: continue
 h=str(m.get("home") or ""); a=str(m.get("away") or "")
 th_s[h].append(hs); th_c[h].append(aw); ta_s[a].append(aw); ta_c[a].append(hs); th+=hs; ta+=aw; n+=1
avg_h=th/max(1,n) if th>0 else 1.35
avg_a=ta/max(1,n) if ta>0 else 1.15
if avg_h==0: avg_h=1.35
if avg_a==0: avg_a=1.15
def avg(l,f): return sum(l)/len(l) if l else f
def poi(l,k): return math.exp(-l)*(l**k)/math.factorial(k)
for m in ms:
 if not isinstance(m,dict): continue
 h=str(m.get("home") or ""); a=str(m.get("away") or "")
 avg_h = avg_h or 1
avg_a = avg_a or 1
lam_h=max(0.15,avg_h*(avg(th_s.get(h,[]),avg_h)/avg_h)*(avg(ta_c.get(a,[]),avg_h)/avg_h))
lam_a=max(0.15,avg_a*(avg(ta_s.get(a,[]),avg_a)/avg_a)*(avg(th_c.get(h,[]),avg_a)/avg_a))
ph=[poi(avg_h = avg_h or 1
avg_a = avg_a or 1
lam_h,k) for k in range(7)]; pa=[poi(lam_a,k) for k in range(7)]
 p_hw=sum(ph[i]*pa[j] for i in range(7) for j in range(7) if i>j); p_dr=sum(ph[i]*pa[i] for i in range(7)); p_aw=sum(ph[i]*pa[j] for i in range(7) for j in range(7) if i<j); s=p_hw+p_dr+p_aw; p_hw/=s; p_dr/=s; p_aw/=s
 m["home_win"]=round(p_hw*100,1); m["draw"]=round(p_dr*100,1); m["away_win"]=round(p_aw*100,1); m["btts"]=round((1-ph[0]-pa[0]+ph[0]*pa[0])*100,1); m["over25"]=round((1-sum(ph[i]*pa[j] for i in range(7) for j in range(7) if i+j<=2))*100,1); m["confidence"]=round(max(p_hw,p_dr,p_aw)*100,1); m["p_home_1"]=round(ph[1]*100,1); m["p_home_2"]=round(ph[2]*100,1); m["p_away_1"]=round(pa[1]*100,1); m["p_away_2"]=round(pa[2]*100,1); m["corners"]="NEED_SOURCE"
if isinstance(raw,dict): raw["matches"]=ms; mp.write_text(json.dumps(raw,ensure_ascii=False,indent=2),encoding="utf-8")
else: mp.write_text(json.dumps(ms,ensure_ascii=False,indent=2),encoding="utf-8")
hp.write_text(json.dumps(hist,ensure_ascii=False,indent=2),encoding="utf-8")
print(f"VERIFY DRAW0={sum(1 for m in ms if m.get('draw')==0)} BTTS0={sum(1 for m in ms if m.get('btts')==0)} CONF={len(set(str(m.get('confidence')) for m in ms))} DONE")
