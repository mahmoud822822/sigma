import json, pathlib, math
hist_p = pathlib.Path('data/history.json')
agents_p = pathlib.Path('data/agents.json')
def load(p):
    d=json.loads(p.read_text(encoding='utf-8'))
    return d if isinstance(d,list) else d.get('history', d.get('matches',[]))
hist=load(hist_p)
agents=json.loads(agents_p.read_text(encoding='utf-8'))
teams=agents.get('teams',{})
def pois(lam,k):
    import math
    return math.exp(-lam)*(lam**k)/math.factorial(k) if lam>0 else (1.0 if k==0 else 0.0)
gold_total=0; gold_win=0
for m in hist:
    hg=m.get('home_goals'); ag=m.get('away_goals')
    if hg is None or ag is None: continue
    t1=m.get('team1'); t2=m.get('team2')
    s1=teams.get(t1); s2=teams.get(t2)
    if not s1 or not s2: continue
    lam_h=max(0.2,(s1['attack']/1.52)*(s2['defense']/1.20)*1.52)
    lam_a=max(0.2,(s2['attack']/1.20)*(s1['defense']/1.52)*1.20)
    home=sum(pois(lam_h,i)*pois(lam_a,j) for i in range(11) for j in range(11) if i>j)
    away=sum(pois(lam_h,i)*pois(lam_a,j) for i in range(11) for j in range(11) if i<j)
    if home>0.70 or away>0.70:
        gold_total+=1
        if home>0.70 and hg>ag: gold_win+=1
        if away>0.70 and ag>hg: gold_win+=1
print('GOLD LEARNED FIXED', gold_total, gold_win, round(gold_win/max(1,gold_total)*100,1))
agents['gold_agent']={'gold_total':gold_total,'gold_win':gold_win,'gold_rate':round(gold_win/max(1,gold_total)*100,1),'learned_from':'history re-evaluated with gold rule'}
agents_p.write_text(json.dumps(agents,ensure_ascii=False,indent=2),encoding='utf-8')
print('DONE')
