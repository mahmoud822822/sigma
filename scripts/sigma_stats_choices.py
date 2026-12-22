import collections, csv, datetime, glob, io, json, math, re, time, unicodedata, urllib.request
DIVS = {'English Premier League':'E0','English Championship':'E1','German Bundesliga':'D1','German 2. Bundesliga':'D2','Italian Serie A':'I1','Spanish La Liga':'SP1','French Ligue 1':'F1','Dutch Eredivisie':'N1','Portuguese Primeira Liga':'P1','Turkish Super Lig':'T1'}
SEASONS = ['2122','2223','2324','2425','2526','2627']
ALIAS = {
 'brighton hove albion':'Brighton','coventry city':'Coventry','hull city':'Hull','ipswich town':'Ipswich','leeds united':'Leeds','manchester city':'Man City','manchester united':'Man United','newcastle united':'Newcastle','nottingham forest':"Nott'm Forest",'tottenham hotspur':'Tottenham',
 'birmingham city':'Birmingham','blackburn rovers':'Blackburn','bolton wanderers':'Bolton','cardiff city':'Cardiff','charlton athletic':'Charlton','derby county':'Derby','lincoln city':'Lincoln','norwich city':'Norwich','preston north end':'Preston','queens park rangers':'QPR','stoke city':'Stoke','swansea city':'Swansea','west bromwich albion':'West Brom','west ham united':'West Ham','wolverhampton wanderers':'Wolves',
 '1 koln':'FC Koln','1 fsv mainz 05':'Mainz','bayer 04 leverkusen':'Leverkusen','borussia dortmund':'Dortmund','borussia monchengladbach':"M'gladbach",'eintracht frankfurt':'Ein Frankfurt','hamburger sv':'Hamburg','sv 07 elversberg':'Elversberg','tsg 1899 hoffenheim':'Hoffenheim','vfb stuttgart':'Stuttgart',
 '1 heidenheim 1846':'Heidenheim','dsc arminia bielefeld':'Bielefeld','dynamo dresden':'Dresden','eintracht braunschweig':'Braunschweig','energie cottbus':'Cottbus','hannover 96':'Hannover','hertha bsc':'Hertha','sv darmstadt 98':'Darmstadt','spvgg greuther furth':'Greuther Furth','vfl bochum':'Bochum','vfl osnabruck':'Osnabruck','vfl wolfsburg':'Wolfsburg',
 'ac milan':'Milan','ac monza':'Monza','acf fiorentina':'Fiorentina','as roma':'Roma','atalanta bc':'Atalanta','bologna 1909':'Bologna','como 1907':'Como','internazionale milano':'Inter','genoa cfc':'Genoa','parma 1913':'Parma','ss lazio':'Lazio','ssc napoli':'Napoli','us lecce':'Lecce','us sassuolo':'Sassuolo',
 'athletic':'Ath Bilbao','ca osasuna':'Osasuna','atletico madrid':'Ath Madrid','deportivo alaves':'Alaves','levante ud':'Levante','rc celta vigo':'Celta','rc deportivo coruna':'La Coruna','rcd espanyol barcelona':'Espanol','rayo vallecano madrid':'Rayo Vallecano','real betis':'Betis','real racing santander':'Santander','real sociedad futbol':'Sociedad',
 'aj auxerre':'Auxerre','as monaco':'Monaco','angers sco':'Angers','es troyes ac':'Troyes','le havre ac':'Le Havre','lille osc':'Lille','ogc nice':'Nice','olympique lyonnais':'Lyon','olympique marseille':'Marseille','paris saint germain':'Paris SG','rc strasbourg alsace':'Strasbourg','racing lens':'Lens','stade brestois 29':'Brest','stade rennais 1901':'Rennes',
 'ado den haag':'Den Haag','az':'AZ Alkmaar','twente 65':'Twente','feyenoord rotterdam':'Feyenoord','fortuna sittard':'For Sittard','nec':['NEC Nijmegen','Nijmegen','NEC'],'pec zwolle':'Zwolle','psv':'PSV Eindhoven','sbv excelsior':'Excelsior','cambuur leeuwarden':'Cambuur','telstar 1963':'Telstar','willem ii tilburg':'Willem II',
 'cd nacional':'Nacional','cf estrela da amadora':'Estrela','cs maritimo':'Maritimo','casa pia ac':'Casa Pia','gd estoril praia':'Estoril','sport lisboa e benfica':['Benfica','Sp Lisbon'],'sporting clube braga':'Sp Braga','sporting clube portugal':'Sp Lisbon','vitoria guimaraes':'Guimaraes','vitoria':'Guimaraes',
 'amed sfk':'Amedspor','amed sportif':'Amedspor','basaksehir':['Buyuksehyr','Buyuksehir','Buyukseyr','Basaksehir'],'caykur rizespor':'Rizespor','erzurum bb':'Erzurumspor','istanbul basaksehir':['Buyuksehyr','Buyuksehir','Buyukseyr','Basaksehir'],'corum fk':'Corum','gaziantep fk':'Gaziantep','erzurumspor fk':'Erzurumspor','bayern munchen':'Bayern Munich','karlsruher':'Karlsruhe','kasimpasa':'Kasimpasa','goztepe':['Goztepe','Goztep']}
ALIAS.update({
    'sl benfica': 'Benfica',
    'besiktas jk': 'Besiktas',
    '1 magdeburg': 'Magdeburg',
    '1 nurnberg': 'Nurnberg',
    '1 kaiserslautern': 'Kaiserslautern',
    '1 union berlin': 'Union Berlin',
    'paderborn 07': 'Paderborn',
    'sv werder bremen': 'Werder Bremen',
    'cd santa clara': 'Santa Clara',
    'estrela da amadora': 'Estrela',
    'rayo vallecano madrid': 'Vallecano',
    'rayo vallecano': 'Vallecano',
    'nec': 'Nijmegen',
    'nec nijmegen': 'Nijmegen',
    'goztepe': 'Goztep',
})

def norm(x):
    x = unicodedata.normalize('NFKD', str(x or '').replace('ı','i').replace('İ','i')).encode('ascii','ignore').decode().lower()
    toks = [t for t in re.sub(r'[^a-z0-9 ]', ' ', x).split() if t not in ('fc','cf','sc','afc','club','de','la','the','calcio','balompie')]
    return ' '.join(toks)
def candidates(name):
    v = ALIAS.get(norm(name))
    if v is None: return []
    return v if isinstance(v, list) else [v]
def canon(name):
    c = candidates(name)
    return norm(c[0]) if c else norm(name)
def parse_date(s):
    for f in ('%d/%m/%Y','%d/%m/%y','%Y-%m-%d'):
        try: return datetime.datetime.strptime(str(s).strip(), f).date().isoformat()
        except Exception: pass
    return ''
def num(v):
    try: return float(v)
    except Exception: return None
history = []
for league, div in DIVS.items():
    for season in SEASONS:
        url = 'https://www.football-data.co.uk/mmz4281/' + season + '/' + div + '.csv'
        raw = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
                raw = urllib.request.urlopen(req, timeout=30).read().decode('utf-8-sig', 'ignore'); break
            except Exception as e:
                print('FETCH_RETRY', div, season, attempt + 1, e); time.sleep(2)
        if raw is None:
            print('FETCH_FAIL', div, season); continue
        rows = list(csv.DictReader(io.StringIO(raw))); kept = 0
        for r in rows:
            hc, ac = num(r.get('HC')), num(r.get('AC'))
            if hc is None or ac is None or not r.get('HomeTeam') or not r.get('AwayTeam'): continue
            history.append({'date':parse_date(r.get('Date')),'league_key':league,'div':div,'season':season,'home':r.get('HomeTeam'),'away':r.get('AwayTeam'),'home_corners':hc,'away_corners':ac,'home_yellow':num(r.get('HY')),'away_yellow':num(r.get('AY')),'home_red':num(r.get('HR')),'away_red':num(r.get('AR')),'source':'football-data.co.uk'})
            kept += 1
        print('FETCH_OK', div, season, 'rows', len(rows), 'corner_rows', kept)
assert len(history) > 4000, 'HISTORY_TOO_SMALL ' + str(len(history))
history.sort(key=lambda r: (r['date'], r['div'], r['home']))
with open('data/sigma_stats_history.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(history[0].keys())); w.writeheader(); w.writerows(history)
team_rows = collections.defaultdict(list)
for r in history:
    team_rows[(r['div'], r['home'])].append((r['date'], r['home_corners'], r['away_corners'], r['home_yellow'], r['away_yellow']))
    team_rows[(r['div'], r['away'])].append((r['date'], r['away_corners'], r['home_corners'], r['away_yellow'], r['home_yellow']))
def stats(div, name):
    names = candidates(name) + [name]
    fd_names = [t for (d, t) in team_rows if d == div]
    for cand in names:
        if (div, cand) in team_rows:
            rows = sorted(team_rows[(div, cand)], reverse=True)[:38]
            break
    else:
        exact = [t for t in fd_names if norm(t) == norm(name)]
        subset = [t for t in fd_names if set(norm(t).split()) and (set(norm(t).split()) <= set(norm(name).split()) or set(norm(name).split()) <= set(norm(t).split()))]
        pick = exact[0] if exact else (subset[0] if len(subset) == 1 else None)
        if not pick: return None
        rows = sorted(team_rows[(div, pick)], reverse=True)[:38]
    if len(rows) < 10: return None
    def avg(i):
        vals = [r[i] for r in rows if r[i] is not None]
        return sum(vals) / len(vals) if vals else None
    return {'n':len(rows),'cf':avg(1),'ca':avg(2),'yf':avg(3),'ya':avg(4)}
def pois_cdf(k, lam):
    return sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(k + 1))
def make(label, kind, prob, reason):
    p = round(max(1.0, min(99.0, prob)), 1)
    return {'label':label,'prob':p,'kind':kind,'reason':reason,'ai_score':p,
            'ai_verdict':'قوي' if p >= 75 else 'جيد' if p >= 60 else 'متوسط' if p >= 50 else 'ضعيف',
            'ai_risk':'منخفض' if p >= 70 else 'متوسط' if p >= 55 else 'مرتفع',
            'fair_odds':round(100 / p, 2)}
data = json.load(open('data/cards_simple.json', encoding='utf-8'))
if isinstance(data, list):
    cards = data; key = None
else:
    key = max((k for k, v in data.items() if isinstance(v, list)), key=lambda k: len(data[k]))
    cards = data[key]
rank = {'SOURCE_NAMED_PITCHAPI':5,'SOURCE_NAMED_FOOTBALL_DATA':4,'SOURCE_NAMED_OPENLIGADB':4,'SOURCE_NAMED_OPENFOOTBALL':3,'SOURCE_NAMED_ESPN':2,'SOURCE_NAMED_LIVE':1,'NEED_SOURCE':0}
best = {}
for i, r in enumerate(cards):
    k = (str(r.get('date'))[:10], str(r.get('league_key')), canon(r.get('home')), canon(r.get('away')))
    score = (rank.get(str(r.get('source')), 1), -i)
    if k not in best or score > best[k][0]: best[k] = (score, i, r)
deduped = [v[2] for v in sorted(best.values(), key=lambda v: v[1])]
print('DEDUPE', len(cards), '->', len(deduped))
cards = deduped
coverage = collections.Counter(); unmatched = collections.Counter()
for r in cards:
    league = str(r.get('league_key')); div = DIVS.get(league)
    r['choices'] = [c for c in (r.get('choices') or []) if c.get('kind') not in ('corners','cards')]
    if div:
        hs, aws = stats(div, r.get('home')), stats(div, r.get('away'))
        if not hs: unmatched[(league, str(r.get('home')))] += 1
        if not aws: unmatched[(league, str(r.get('away')))] += 1
        if hs and aws and None not in (hs['cf'], hs['ca'], aws['cf'], aws['ca'], hs['yf'], hs['ya'], aws['yf'], aws['ya']):
            lam_c = (hs['cf'] + aws['ca']) / 2 + (aws['cf'] + hs['ca']) / 2
            lam_y = (hs['yf'] + aws['ya']) / 2 + (aws['yf'] + hs['ya']) / 2
            rc = 'متوسط ركنيات %s %.2f وضدها %.2f، و%s %.2f وضدها %.2f من آخر %d و%d مباراة تاريخية في Football-Data.co.uk، والمجموع المتوقع %.2f.' % (r.get('home'), hs['cf'], hs['ca'], r.get('away'), aws['cf'], aws['ca'], hs['n'], aws['n'], lam_c)
            ry = 'متوسط إنذارات %s %.2f وضدها %.2f، و%s %.2f وضدها %.2f من آخر %d و%d مباراة تاريخية في Football-Data.co.uk، والمجموع المتوقع %.2f.' % (r.get('home'), hs['yf'], hs['ya'], r.get('away'), aws['yf'], aws['ya'], hs['n'], aws['n'], lam_y)
            r['choices'] += [
                make('ركنيات أكثر من 8.5', 'corners', 100 * (1 - pois_cdf(8, lam_c)), rc),
                make('ركنيات أكثر من 9.5', 'corners', 100 * (1 - pois_cdf(9, lam_c)), rc),
                make('ركنيات أقل من 11.5', 'corners', 100 * pois_cdf(11, lam_c), rc),
                make('إنذارات أكثر من 3.5', 'cards', 100 * (1 - pois_cdf(3, lam_y)), ry),
                make('إنذارات أكثر من 4.5', 'cards', 100 * (1 - pois_cdf(4, lam_y)), ry)]
            coverage[league] += 1
    r['choices'].sort(key=lambda c: -float(c.get('prob') or 0))
    if r['choices']:
        r['bet'] = r['choices'][0].get('label'); r['prob'] = r['choices'][0].get('prob'); r['kind'] = r['choices'][0].get('kind')
if key: data[key] = cards
else: data = cards
for _r in cards:
    _ch = _r.get('choices') or []
    if not _ch:
        continue
    try:
        _acc = globals().setdefault('_sigma_accuracy_cache', json.load(open('data/sigma_accuracy.json', encoding='utf-8')))
        _evidence_store = ((_acc.get('archive') or {}).get('by_kind_prob_bucket') or {})
    except Exception:
        _evidence_store = {}
    for _choice in _ch:
        _prob = float(_choice.get('prob') or 0)
        _bucket = min(90, int(_prob // 10 * 10))
        _ev = _evidence_store.get('%s|%s' % (_choice.get('kind'), _bucket)) or {}
        _n = max(0, int(_ev.get('n') or 0))
        _hits = int(_ev.get('hits') or 0)
        _choice['evidence_n'] = _n
        _choice['evidence_hits'] = _hits
        _choice['evidence_rate'] = round(_hits / _n, 4) if _n else None
        _choice['evidence_label'] = None
        if _n >= 30:
            _choice['confidence'] = round(((_hits + 30 * (_prob / 100)) / (_n + 30)) * 100, 1)
            _choice['confidence_source'] = 'archive_kind_bucket_shrunk'
            _choice['rank_score'] = round(0.65 * float(_choice.get('ai_score') or _prob) + 0.35 * _choice['confidence'], 1)
        else:
            _choice['confidence'] = _prob
            _choice['confidence_source'] = 'model_probability'
            _choice['rank_score'] = float(_choice.get('ai_score') or _prob)
    _base = [c for c in _ch if c.get('kind') not in ('corners', 'cards')] or _ch
    _main = max(_base, key=lambda c: (float(c.get('rank_score') or c.get('ai_score') or 0), float(c.get('confidence') or c.get('prob') or 0)))
    _safe = max(_ch, key=lambda c: (float(c.get('confidence') or c.get('prob') or 0), float(c.get('prob') or 0)))
    _opp = max(_ch, key=lambda c: (float(c.get('rank_score') or c.get('ai_score') or 0), float(c.get('confidence') or c.get('prob') or 0)))
    _r['bet'], _r['prob'], _r['kind'] = _main.get('label'), _main.get('prob'), _main.get('kind')
    _r['safest_label'], _r['safest_prob'], _r['safest_kind'] = _safe.get('label'), _safe.get('prob'), _safe.get('kind')
    _r['opportunity_label'], _r['opportunity_prob'] = _opp.get('label'), _opp.get('prob')
    _r['opportunity_kind'], _r['opportunity_ai_score'] = _opp.get('kind'), _opp.get('ai_score')
    _r['selection_version'] = 'roles_v1'
    for _prefix, _label_field in (('', 'bet'), ('safest_', 'safest_label'), ('opportunity_', 'opportunity_label')):
        _selected = next((x for x in _ch if x.get('label') == _r.get(_label_field)), None)
        if _selected:
            _r[_prefix + 'confidence'] = _selected.get('confidence')
            _r[_prefix + 'confidence_source'] = _selected.get('confidence_source')
            _r[_prefix + 'evidence_n'] = _selected.get('evidence_n')
            _r[_prefix + 'evidence_hits'] = _selected.get('evidence_hits')
            _r[_prefix + 'evidence_rate'] = _selected.get('evidence_rate')
            _r[_prefix + 'evidence_label'] = None
json.dump(data, open('data/cards_simple.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for path in sorted(glob.glob('*.html')):
    text = open(path, encoding='utf-8').read(); marker = 'const CARDS='; idx = text.find(marker)
    if idx < 0: continue
    start = idx + len(marker)
    try: obj, end = json.JSONDecoder().raw_decode(text[start:])
    except Exception as e: print('HTML_PARSE_FAIL', path, e); continue
    if isinstance(obj, list) and len(obj) > 100:
        text = text[:start] + json.dumps(cards, ensure_ascii=False, separators=(',', ':')) + text[start + end:]
        open(path, 'w', encoding='utf-8').write(text); print('HTML_UPDATED', path, len(obj), '->', len(cards))
print('STATS_OK history', len(history), 'cards', len(cards))
print('COVERAGE', dict(coverage), 'total', sum(coverage.values()))
print('UNMATCHED', dict(unmatched.most_common(30)))
print('SOURCES', dict(collections.Counter(str(r.get('source')) for r in cards)))
print('KINDS', dict(collections.Counter(str(c.get('kind')) for r in cards for c in r.get('choices') or [])))
