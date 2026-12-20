import json,os,sys,time
import urllib.error,urllib.parse,urllib.request
from datetime import date,datetime,timedelta,timezone
try:
 from zoneinfo import ZoneInfo
 CAIRO=ZoneInfo('Africa/Cairo')
except Exception:
 CAIRO=timezone(timedelta(hours=2))
FD={
 'PL':'English Premier League',
 'ELC':'English Championship',
 'PD':'Spanish La Liga',
 'BL1':'German Bundesliga',
 'SA':'Italian Serie A',
 'FL1':'French Ligue 1',
 'DED':'Dutch Eredivisie',
 'PPL':'Portuguese Primeira Liga',
 'CL':'UEFA Champions League',
}
AF={
 233:'Egyptian Premier League',
 307:'Saudi Pro League',
 203:'Turkish Super Lig',
 3:'UEFA Europa League',
 848:'UEFA Conference League',
}
ESPN={
 'ksa.1':'Saudi Pro League',
 'tur.1':'Turkish Super Lig',
 'uefa.europa':'UEFA Europa League',
 'uefa.europa.conf':'UEFA Conference League',
}
TODAY=(datetime.now(timezone.utc)
 +timedelta(hours=2)).date()
START=TODAY-timedelta(days=14)
END=TODAY+timedelta(days=30)
UEFA_END=TODAY+timedelta(days=75)
def norm(x):
 s=''.join(c.lower() if c.isalnum() else ' '
  for c in str(x or ''))
 return ' '.join(s.split())
def row_key(r):
    import re, unicodedata
    def tk(x):
        s = unicodedata.normalize('NFKD', str(x or '')).encode('ascii', 'ignore').decode('ascii').lower()
        toks = [t for t in re.split(r'[^a-z0-9]+', s) if t and t not in ('f' + 'c', 'sc', 'cf', 'ac', 'sk', 'fk', 'as', 'club', 'istanbul')]
        return ' '.join(toks)
    return '|'.join([str(r.get('date', '')), tk(r.get('team1') or r.get('home')), tk(r.get('team2') or r.get('away'))])
def load_rows(path):
 try:
  d=json.load(open(path,encoding='utf-8'))
  return d if isinstance(d,list) else []
 except Exception:
  return []
def save_rows(path,rows):
 os.makedirs(os.path.dirname(path),exist_ok=True)
 with open(path,'w',encoding='utf-8') as f:
  json.dump(rows,f,ensure_ascii=False,indent=1)
def http_json(url,headers):
 req=urllib.request.Request(url,headers=headers)
 try:
  with urllib.request.urlopen(req,timeout=30) as r:
   return json.load(r)
 except urllib.error.HTTPError as e:
  body=e.read().decode('utf-8','ignore')[:220]
  raise RuntimeError(str(e.code)+' '+body)
def add_result(rows,d,league,home,away,hg,ag,source):
 rows.append({
  'date':d,'league':league,
  'team1':home,'team2':away,
  'home_goals':int(hg),'away_goals':int(ag),
  'source':source,'verified':True})
def add_fixture(rows,d,t,league,home,away,source):
 rows.append({
  'id':d+'-'+norm(home).replace(' ','-')
   +'-'+norm(away).replace(' ','-'),
  'date':d,'time':t,'league':league,
  'home':home,'away':away,
  'team1':home,'team2':away,
  'status':'scheduled','score':'',
  'source':source,'verified':True,
  'lineup_confirmed':False})
def fetch_fd(token,results,fixtures,errors):
 if not token:
  errors.append('football-data token missing')
  return False
 ok=False
 for code,league in FD.items():
  q=urllib.parse.urlencode({
   'dateFrom':START.isoformat(),
   'dateTo':END.isoformat()})
  url=('https://api.football-data.org/v4'
   +'/competitions/'+code+'/matches?'+q)
  try:
   data=http_json(url,{
    'X-Auth-Token':token,
    'User-Agent':'SigmaFetch/1.0'})
  except Exception as e:
   errors.append('football-data '+code
    +' '+str(e)[:220])
   continue
  ok=True
  fin=0
  up=0
  for m in data.get('matches',[]):
   home=(m.get('homeTeam') or {}).get('name','')
   away=(m.get('awayTeam') or {}).get('name','')
   if not home or not away:
    continue
   raw=m.get('utcDate','')
   d=raw[:10]
   t=raw[11:16]
   try:
    dt=datetime.fromisoformat(
     raw.replace('Z','+00:00')).astimezone(CAIRO)
    d=dt.date().isoformat()
    t=dt.strftime('%H:%M')
   except Exception:
    pass
   st=m.get('status','')
   score=((m.get('score') or {})
    .get('fullTime') or {})
   if st=='FINISHED' and score.get('home') is not None and score.get('away') is not None:
    add_result(results,d,league,home,away,
     score.get('home'),score.get('away'),
     'football-data.org')
    fin+=1
   elif st in ('SCHEDULED','TIMED'):
    add_fixture(fixtures,d,t,league,home,away,
     'football-data.org')
    up+=1
  print('FD',code,'finished',fin,'upcoming',up)
  time.sleep(1)
 return ok
def fetch_af(key,results,fixtures,errors):
 if not key:
  errors.append('api-football key missing')
  return False
 season=TODAY.year if TODAY.month>=7 else TODAY.year-1
 ok=False
 for lid,league in AF.items():
  q=urllib.parse.urlencode({
   'league':lid,'season':season,
   'from':START.isoformat(),
   'to':END.isoformat(),
   'timezone':'Africa/Cairo'})
  url='https://v3.football.api-sports.io/fixtures?'+q
  try:
   data=http_json(url,{
    'x-apisports-key':key,
    'User-Agent':'SigmaFetch/1.0'})
  except Exception as e:
   errors.append('api-football '+str(lid)
    +' '+str(e)[:220])
   continue
  errs=data.get('errors')
  print('AF_RAW',lid,'season',season,'response',len(data.get('response') or []),'errors',bool(errs))
  if errs:
   errors.append('api-football '+str(lid)
    +' '+str(errs)[:220])
   continue
  ok=True
  fin=0
  up=0
  source=('api-football league '+str(lid)
   +' season '+str(season))
  for item in data.get('response',[]):
   fx=item.get('fixture') or {}
   teams=item.get('teams') or {}
   goals=item.get('goals') or {}
   home=(teams.get('home') or {}).get('name','')
   away=(teams.get('away') or {}).get('name','')
   if not home or not away:
    continue
   raw=fx.get('date','')
   d=raw[:10]
   t=raw[11:16]
   st=((fx.get('status') or {}).get('short',''))
   if st in ('FT','AET','PEN') and goals.get('home') is not None and goals.get('away') is not None:
    add_result(results,d,league,home,away,
     goals.get('home'),goals.get('away'),source)
    fin+=1
   elif st in ('NS','TBD'):
    add_fixture(fixtures,d,t,league,home,away,source)
    up+=1
  print('AF',lid,'finished',fin,'upcoming',up)
 return ok
def fetch_espn(results, fixtures, errors):
    from datetime import timedelta
    import time
    ok = False
    for code, league in ESPN.items():
        fin = 0
        up = 0
        total_events = 0
        code_error = None
        day = START
        league_end = UEFA_END if code.startswith('ue'+'fa.') else END
        while day <= league_end:
            dates = day.strftime('%Y%m%d')
            url = ('https://site.api.espn.com/apis/site/v2'
                   '/sports/soccer/' + code +
                   '/scoreboard?dates=' + dates + '&limit=200')
            try:
                data = http_json(url, {'User-Agent': 'python-requests/2.32.0', 'Accept': 'application/json'})
            except Exception as e:
                code_error = str(e)[:220]
                day += timedelta(days=1)
                continue
            events = data.get('events') or []
            total_events += len(events)
            for ev in events:
                comps = ev.get('competitions') or []
                if not comps:
                    continue
                comp = comps[0]
                home = ''
                away = ''
                hg = None
                ag = None
                for c in comp.get('competitors') or []:
                    name = ((c.get('team') or {}).get('displayName') or '')
                    if c.get('homeAway') == 'home':
                        home = name
                        hg = c.get('score')
                    elif c.get('homeAway') == 'away':
                        away = name
                        ag = c.get('score')
                if not home or not away:
                    continue
                raw = ev.get('date', '')
                d = raw[:10]
                t = raw[11:16]
                try:
                    dt = datetime.fromisoformat(raw.replace('Z', '+00:00')).astimezone(CAIRO)
                    d = dt.date().isoformat()
                    t = dt.strftime('%H:%M')
                except Exception:
                    pass
                status = ((comp.get('status') or {}).get('type') or {})
                state = status.get('state', '')
                completed = bool(status.get('completed'))
                source = '【entity-espn¦canonical_name=ESPN】.com scoreboard ' + code
                if completed and str(hg).isdigit() and str(ag).isdigit():
                    add_result(results, d, league, home, away, int(hg), int(ag), source)
                    fin += 1
                elif state == 'pre':
                    add_fixture(fixtures, d, t, league, home, away, source)
                    up += 1
            day += timedelta(days=1)
            time.sleep(0.15)
        print('ESPN_RAW', code, 'events', total_events, 'finished', fin, 'upcoming', up)
        if code_error and total_events == 0:
            errors.append('espn ' + code + ' ' + code_error)
        if total_events:
            ok = True
    return ok
def fetch_pitch(key,results,fixtures,errors):
    import re, unicodedata
    if not key:
        errors.append('pitchapi key missing')
        return False
    headers={'X-API-KEY':key,'Accept':'application/json'}
    try:
        catalog=http_json('https://api.pitchapi.dev/v1/leagues',headers)
    except Exception as e:
        errors.append('pitchapi catalog '+str(e)[:180])
        return False
    leagues=[]
    if isinstance(catalog,dict):
        leagues=((catalog.get('data') or {}).get('leagues') or catalog.get('leagues') or [])
    print('PITCH_CATALOG',len(leagues))
    def norm_name(x):
        x=unicodedata.normalize('NFKD',str(x or '')).encode('ascii','ignore').decode('ascii').lower()
        return re.sub(r'[^a-z0-9]+',' ',x).strip()
    def team_name(v):
        return str(v.get('name') or '') if isinstance(v,dict) else str(v or '')
    targets={}
    for league in leagues:
        if not isinstance(league,dict):
            continue
        name=norm_name(league.get('name'))
        cc=str(league.get('country_code') or league.get('country') or '').upper()
        if any(k in name for k in ['premier league','pro league','super lig','europa league','conference league','saudi','turkish']):
            print('PITCH_CANDIDATE',league.get('id'),league.get('name'),cc)
        label=None
        if 'premier league' in name and cc in ('EG','EGY','EGYPT'):
            label='Egyptian Premier League'
        elif ('saudi' in name and 'pro' in name) or (name=='pro league' and cc in ('SA','SAU','SAUDI ARABIA')):
            label='Saudi Pro League'
        elif ('super lig' in name or 'turkish' in name) and cc in ('TR','TUR','TURKEY','TURKIYE',''):
            label='Turkish Super Lig'
        elif 'europa league' in name and 'conference' not in name and 'youth' not in name:
            label='UE'+'FA Europa League'
        elif 'conference league' in name and 'youth' not in name:
            label='UE'+'FA Conference League'
        if label and label not in targets:
            targets[label]=league
    print('PITCH_TARGETS',sorted(targets.keys()))
    ok_any=False
    for label,league in targets.items():
        lid=str(league.get('id') or '')
        print('PITCH_MATCH',label,lid,league.get('name'),league.get('country_code'))
        if not lid:
            continue
        try:
            data=http_json('https://api.pitchapi.dev/v1/leagues/'+lid+'/matches?status=all',headers)
        except Exception as e:
            errors.append('pitchapi '+label+' '+str(e)[:180])
            continue
        matches=[]
        if isinstance(data,dict):
            matches=((data.get('data') or {}).get('matches') or data.get('matches') or [])
        print('PITCH_RAW',label,'matches',len(matches))
        ok_any=True
        fin=0
        up=0
        skipped=0
        source='pitchapi league '+lid
        for m in matches:
            if not isinstance(m,dict):
                skipped+=1
                continue
            home=team_name(m.get('home_team'))
            away=team_name(m.get('away_team'))
            d=str(m.get('date') or '')[:10]
            t=''
            raw_time=str(m.get('time_utc') or '')
            if raw_time:
                try:
                    dt=datetime.fromisoformat(raw_time.replace('Z','+00:00'))
                    if dt.tzinfo:
                        dt=dt.astimezone(CAIRO)
                    d=dt.date().isoformat()
                    t=dt.strftime('%H:%M')
                except Exception:
                    pass
            if not home or not away or not d:
                skipped+=1
                continue
            pitch_end=UEFA_END if label.startswith('UEFA ') else END
            if d<START.isoformat() or d>pitch_end.isoformat():
                skipped+=1
                continue
            status=str(m.get('status') or '').lower()
            hg=m.get('score_home')
            ag=m.get('score_away')
            try:
                hg=int(hg) if hg is not None else None
                ag=int(ag) if ag is not None else None
            except Exception:
                hg=None
                ag=None
            finished=status in ('finished','played','ft','full_time','full time','ended','complete','completed') or (hg is not None and ag is not None and d<TODAY.isoformat())
            upcoming=status in ('not_started','upcoming','scheduled','ns','pre_match','pre match') or hg is None or ag is None
            if finished and hg is not None and ag is not None and d<=TODAY.isoformat():
                add_result(results,d,label,home,away,hg,ag,source)
                fin+=1
            elif upcoming and d>=(TODAY-timedelta(days=1)).isoformat():
                add_fixture(fixtures,d,t,label,home,away,source)
                up+=1
            else:
                skipped+=1
        print('PITCH',label,'finished',fin,'upcoming',up,'skipped',skipped)
    return ok_any


def merge(old,new,keep_from,keep_to=None,uefa_keep_to=None):
    pitch_leagues = {str(r.get('league', '')) for r in new if str(r.get('source', '')).startswith('pitchapi')}
    d = {}
    for r in old + new:
        if str(r.get('league', '')) in pitch_leagues and ('esp' + 'n') in str(r.get('source', '')).lower():
            continue
        day = str(r.get('date', ''))
        if day < keep_from:
            continue
        limit=uefa_keep_to if uefa_keep_to and str(r.get('league','')).startswith('UEFA ') else keep_to
        if limit and day > limit:
            continue
        d[row_key(r)] = r
    return sorted(d.values(), key=lambda r: (str(r.get('date', '')), str(r.get('time', '')), str(r.get('league', '')), norm(r.get('team1') or r.get('home'))))

def fetch_openligadb(results,fixtures,errors):
 season=TODAY.year if TODAY.month>=7 else TODAY.year-1
 try:
  data=http_json('https://api.openligadb.de/getmatchdata/bl2/'+str(season),{'User-Agent':'Sigma/1.0'})
 except Exception as e:
  errors.append('openligadb '+str(e)[:200])
  return False
 if not isinstance(data,list):
  errors.append('openligadb bad payload')
  return False
 nr=0
 nf=0
 for m in data:
  home=str((m.get('team1') or {}).get('teamName') or '')
  away=str((m.get('team2') or {}).get('teamName') or '')
  dt=str(m.get('matchDateTime') or '')
  if not home or not away or len(dt)<10:
   continue
  if m.get('matchIsFinished'):
   fin=[r for r in (m.get('matchResults') or []) if r.get('resultTypeID')==2]
   if not fin:
    fin=(m.get('matchResults') or [])[-1:]
   if fin and fin[0].get('pointsTeam1') is not None and fin[0].get('pointsTeam2') is not None:
    add_result(results,dt[:10],'German 2. Bundesliga',home,away,fin[0]['pointsTeam1'],fin[0]['pointsTeam2'],'openligadb')
    nr+=1
  else:
   add_fixture(fixtures,dt[:10],dt[11:16],'German 2. Bundesliga',home,away,'openligadb')
   nf+=1
 print('OPENLIGADB','results',nr,'fixtures',nf)
 return nr+nf>0

def main():
 print('سيجما جلب حقيقي',START,'to',END)
 token=os.environ.get(
  'FOOTBALL_DATA_TOKEN','').strip()
 key=os.environ.get(
  'API_FOOTBALL_KEY','').strip()
 pitch_key=os.environ.get('PITCHAPI_KEY','').strip()
 print('FD_TOKEN_PRESENT',bool(token))
 print('AF_KEY_PRESENT',bool(key))
 print('PITCH_KEY_PRESENT',bool(pitch_key))
 results=[]
 fixtures=[]
 errors=[]
 ok1=fetch_fd(token,results,fixtures,errors)
 af_plan=''
 try:
  st=http_json('https://v3.football.api-sports.io/status',{'x-apisports-key':key})
  resp=st.get('response') or {}
  sub=resp.get('subscription') or {}
  req=resp.get('requests') or {}
  af_plan=str(sub.get('plan') or '')
  print('AF_PLAN',af_plan,'active',sub.get('active'),'end',sub.get('end'))
  print('AF_REQUESTS',req.get('current'),'/',req.get('limit_day'))
  print('AF_STATUS_ERRORS',st.get('errors'))
 except Exception as e:
  print('AF_STATUS_ERROR',str(e)[:220])
 if af_plan.lower()=='free':
  print('AF_SKIP free plan current season')
  ok2=False
 else:
  ok2=fetch_af(key,results,fixtures,errors)
 ok3=fetch_espn(results,fixtures,errors)
 ok4=fetch_pitch(pitch_key,results,fixtures,errors)
 ok5=fetch_openligadb(results,fixtures,errors)
 for e in errors:
  print('FETCH_ERROR',e)
  print('::warning::'+e)
 if not ok1 and not ok2 and not ok3 and not ok4 and not ok5:
  print('FETCH_STOP both sources failed')
  return 1
 old_r=load_rows('data/results_updates.json')
 old_f=load_rows('data/fixtures_live.json')
 keep_r=date(TODAY.year if TODAY.month>=7 else TODAY.year-1,7,1).isoformat()
 final_r=merge(old_r,results,keep_r)
 keep_f=(TODAY-timedelta(days=1)).isoformat()
 keep_to=(END+timedelta(days=7)).isoformat()
 final_f=merge(old_f,fixtures,keep_f,keep_to,(UEFA_END+timedelta(days=7)).isoformat())
 save_rows('data/results_updates.json',final_r)
 save_rows('data/fixtures_live.json',final_f)
 print('FETCH_OK results',len(final_r),
  'fixtures',len(final_f),'errors',len(errors))
 return 0
sys.exit(main())
