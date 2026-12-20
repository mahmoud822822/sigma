import json, pathlib, os, urllib.request, urllib.parse, re
pend_p = pathlib.Path('data/pending.json')
hist_p = pathlib.Path('data/history.json')
pending = json.loads(pend_p.read_text(encoding='utf-8'))
token = os.environ.get('FOOTBALL_DATA_TOKEN','').strip()
if not token:
    print('NO TOKEN - run: read -s FD_TOKEN then export FOOTBALL_DATA_TOKEN=$FD_TOKEN')
    raise SystemExit(1)
def norm(s):
    s = (s or '').lower()
    s = re.sub(r'[^a-z0-9 ]',' ',s)
    s = s.replace('fc','').replace('afc','').replace('ec','').replace('ca','').replace('cr','').replace('se','').replace('sc','')
    return ' '.join(s.split())
# جيب ماتشات 02 لـ 04 ديسمبر من football-data
url = 'https://api.football-data.org/v4/matches?dateFrom=2026-12-02&dateTo=2026-12-04&competitions=PL,ELC,BSA,DED'
req = urllib.request.Request(url, headers={'X-Auth-Token': token})
try:
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode('utf-8'))
except Exception as e:
    print('API ERROR', e)
    raise SystemExit(1)
fetched = data.get('matches', [])
print('FETCHED FROM API', len(fetched))
# فهرس بالاسم والتاريخ
idx = {}
for m in fetched:
    d = str(m.get('utcDate',''))[:10]
    h = norm(m.get('homeTeam',{}).get('name',''))
    a = norm(m.get('awayTeam',{}).get('name',''))
    idx[(d,h,a)] = m
    idx[(d,a,h)] = m
hist = json.loads(hist_p.read_text(encoding='utf-8'))
hlist = hist if isinstance(hist, list) else hist.get('history', hist.get('matches', []))
still=[]
moved=0
for pm in pending:
    d = str(pm.get('date',''))[:10]
    h = norm(pm.get('team1',''))
    a = norm(pm.get('team2',''))
    found = None
    # مطابقة مرنة: دور على أي ماتش بنفس التاريخ وفيه كلمة من اسم كل فريق
    for (fd,fh,fa), fm in idx.items():
        if fd!=d: continue
        # لازم أول كلمة من كل فريق تكون موجودة
        hw = h.split()[0] if h.split() else ''
        aw = a.split()[0] if a.split() else ''
        if hw and aw and hw in fh and aw in fa:
            found = fm
            break
        if hw and aw and hw in fa and aw in fh:
            found = fm
            break
    if found and found.get('status')=='FINISHED':
        sc = found.get('score',{}).get('fullTime',{})
        hg = sc.get('home'); ag = sc.get('away')
        if hg is not None and ag is not None:
            nm = dict(pm)
            nm['home_goals']=hg
            nm['away_goals']=ag
            nm['status']='FINISHED'
            nm['source']='football-data.org v4'
            # امنع التكرار
            key = (nm.get('team1'), nm.get('team2'), d)
            if key not in [(x.get('team1'),x.get('team2'),str(x.get('date',''))[:10]) for x in hlist]:
                hlist.append(nm)
            moved+=1
            print('MOVED REAL', d, pm.get('team1'), hg, '-', ag, pm.get('team2'))
            continue
    print('STILL PENDING NEED_SOURCE', d, pm.get('team1'), 'VS', pm.get('team2'))
    still.append(pm)
print('MOVED', moved, 'STILL', len(still))
# حفظ
if isinstance(hist, list):
    hist_p.write_text(json.dumps(hlist, ensure_ascii=False, indent=2), encoding='utf-8')
else:
    if 'history' in hist: hist['history']=hlist
    elif 'matches' in hist: hist['matches']=hlist
    hist_p.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding='utf-8')
pend_p.write_text(json.dumps(still, ensure_ascii=False, indent=2), encoding='utf-8')
print('DONE')
