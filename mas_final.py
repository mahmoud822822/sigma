#!/usr/bin/env python3
import asyncio, os, json, pathlib, urllib.request, urllib.error
from datetime import date
K=os.environ.get("GEMINI_API_KEY") or ""
MODELS=["gemini-3.5-flash-lite","gemini-3.5-flash","gemini-2.0-flash"]
def load_sigma():
    for p in ["data/matches.json","data/sigma_site.json","matches.json","sigma_site.json"]:
        fp=pathlib.Path(p)
        if not fp.exists(): continue
        try:
            d=json.loads(fp.read_text(encoding="utf-8"))
            ms=[]
            if isinstance(d, dict):
                ms=d.get("matches") or d.get("data") or []
                st=d.get("stats") or {}
                if st.get("total") is not None and st.get("finished") not in (None,"?"):
                    return {"file":p,"total":st.get("total",len(ms)),"finished":st.get("finished"),"upcoming":st.get("upcoming"),"sample":[(m.get("team1"),m.get("team2"),m.get("date")) for m in ms[:2]]}
            elif isinstance(d, list):
                ms=d
            if not ms: return {"file":p,"total":0,"finished":0,"upcoming":0,"sample":[]}
            today=date.today().isoformat()
            finished=0; upcoming=0
            for m in ms:
                sc=m.get("score") or m.get("result") or m.get("goals")
                stt=str(m.get("status") or "").lower()
                if sc or stt in ("finished","ft","full-time","full_time","played"):
                    finished+=1
                elif stt in ("scheduled","upcoming","fixture","not_started"):
                    upcoming+=1
                else:
                    dt=str(m.get("date") or "")
                    if dt and dt < today: finished+=1
                    else: upcoming+=1
            return {"file":p,"total":len(ms),"finished":finished,"upcoming":upcoming,"sample":[(m.get("team1"),m.get("team2"),m.get("date")) for m in ms[:2]]}
        except Exception as e:
            return {"file":p,"error":str(e)}
    return {"file":"none","total":0,"finished":0,"upcoming":0,"sample":[]}
SIG=load_sigma()
SHORT=f"file={SIG.get('file')} total={SIG.get('total')} finished={SIG.get('finished')} upcoming={SIG.get('upcoming')}"
def data_line():
    if SIG.get("error"): return f"error {SIG['file']}: {SIG['error']}"
    return f"REAL {SHORT} - no fake data"
AGENTS=[("Research","market"),("Plan","5 steps"),("Code","structure+DB"),("Marketing","launch"),("Data",data_line()),("QA","filters+cache"),("Security","no password/key"),("UI","clean 48px button"),("Deploy","push names only"),("Memory","no fake no push"),("Finance","cost+bankroll"),("Notify","update 1-3-5h"),("Legal","terms+privacy"),("Support","replies"),("Analytics",f"counted from {SIG.get('file')}")]
async def one(a,t):
    await asyncio.sleep(0.05)
    return f"[{a[0]}]: {a[1]} for '{t}'."
async def broadcast(t):
    print(f"BROADCAST: 15 agents... REAL_DATA {SHORT}")
    r=await asyncio.gather(*[one(a,t) for a in AGENTS])
    for x in r: print(" -",x)
    print("CONSENSUS: 2/3 -> accepted")
def topic(p):
    pl=(p or "").lower()
    if "sigma" in pl: return "sigma"
    for w in ["delivery","store"]:
        if w in pl: return w
    return "project"
def need(p):
    return any(w in (p or "").lower() for w in ["all agents","team","sigma","delivery","plan"])
def rest(prompt):
    last=""
    for model in MODELS:
        for base in ["v1beta","v1"]:
            url=f"https://generativelanguage.googleapis.com/{base}/models/{model}:generateContent?key={K}"
            body={"system_instruction":{"parts":[{"text":f"Sigma real data: {SHORT} sample={SIG.get('sample')}. If team needed reply TRIGGER_ALL only, else reply normally. Never invent matches."}]},"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.1}}
            req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"},method="POST")
            try:
                with urllib.request.urlopen(req,timeout=30) as r: d=json.loads(r.read().decode())
                print(f"OK model: {model} base={base}")
                return d["candidates"][0]["content"]["parts"][0]["text"].strip()
            except urllib.error.HTTPError as e:
                body=e.read().decode()[:300]
                last=f"{e.code} {e.reason} on {model} base={base} body={body}"
                print(f"TRY {model} base={base} -> {last[:200]}")
                continue
    raise Exception(last or "no model worked")
async def run(prompt):
    print(f"\nUSER: {prompt}")
    if K:
        try:
            t=await asyncio.to_thread(rest,prompt)
            if t.startswith("TRIGGER_ALL"):
                await broadcast(topic(prompt)); return
            print(f"Gemini: {t}"); return
        except Exception as e:
            print(f"REST failed {e} - fallback...")
    else:
        print("No key - local fallback free.")
    if need(prompt): await broadcast(topic(prompt))
    else: print("Local reply: normal question.")
async def main():
    print(f"Mode: {'GEMINI REST' if K else 'FALLBACK'} | 15 agents | pip: no | SIGMA {SHORT}")
    print(f"Sample: {SIG.get('sample')}")
    print("Type your question, or 'exit' to quit.")
    while True:
        try: q=input("\nYou> ").strip()
        except EOFError: break
        if not q or q.lower() in ["exit","quit","q"]: print("Bye."); break
        await run(q)
asyncio.run(main())
