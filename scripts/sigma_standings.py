#!/usr/bin/env python3
import collections, datetime, json, os, re, sys, unicodedata
import urllib.error, urllib.request

CARDS = 'data/cards_simple.json'
OUT = 'data/standings.json'
LEAGUES = {
    'English Premier League': ('eng.1', 18),
    'English Championship': ('eng.2', 22),
    'Spanish La Liga': ('esp.1', 18),
    'Italian Serie A': ('ita.1', 18),
    'German Bundesliga': ('ger.1', 16),
    'German 2. Bundesliga': ('ger.2', 16),
    'French Ligue 1': ('fra.1', 16),
    'Dutch Eredivisie': ('ned.1', 16),
    'Portuguese Primeira Liga': ('por.1', 16),
    'Turkish Super Lig': ('tur.1', 16),
    'Saudi Pro League': ('ksa.1', 16),
    'Egyptian Premier League': ('egy.1', 18),
    'UEFA Champions League': ('uefa.champions', 34),
    'UEFA Europa League': ('uefa.europa', 34),
}
ALIASES = {
    'man utd': 'manchester united', 'man united': 'manchester united',
    'spurs': 'tottenham hotspur', 'tottenham': 'tottenham hotspur',
    'brighton': 'brighton and hove albion',
    'brighton hove albion': 'brighton and hove albion',
    'wolves': 'wolverhampton wanderers',
    'newcastle': 'newcastle united', 'west ham': 'west ham united',
    'leeds': 'leeds united', 'sheffield utd': 'sheffield united',
    'qpr': 'queens park rangers',
    'inter': 'inter milan', 'internazionale': 'inter milan',
    'milan': 'ac milan', 'roma': 'as roma', 'napoli': 'ssc napoli',
    'atletico': 'atletico madrid', 'betis': 'real betis',
    'sociedad': 'real sociedad',
    'psg': 'paris saint germain', 'paris sg': 'paris saint germain',
    'marseille': 'olympique marseille', 'lyon': 'olympique lyon',
    'monaco': 'as monaco',
    'bayern': 'bayern munich', 'dortmund': 'borussia dortmund',
    'gladbach': 'borussia monchengladbach',
    'monchengladbach': 'borussia monchengladbach',
    'leverkusen': 'bayer leverkusen',
    'frankfurt': 'eintracht frankfurt', 'stuttgart': 'vfb stuttgart',
    'wolfsburg': 'vfl wolfsburg', 'freiburg': 'sc freiburg',
    'mainz': 'fsv mainz', 'cologne': 'koln',
    'psv': 'psv eindhoven', 'az': 'az alkmaar',
    'sporting': 'sporting cp', 'porto': 'porto', 'benfica': 'sl benfica',
    'al ahly': 'al ahly', 'al-ahly': 'al ahly',
    'al ahli jeddah': 'al ahli saudi', 'al ahli': 'al ahli saudi',
}

ALIASES.update({
    'deportivo alaves': 'alaves',
    'espanyol de barcelona': 'espanyol',
    'internazionale milano': 'inter milan',
    'bayern munchen': 'bayern munich',
    'hamburger': 'hamburg',
    'hertha': 'hertha berlin',
    'olympique lyonnais': 'olympique lyon',
    'stade brestois 29': 'brest', 'stade brestois': 'brest',
    'nacional madeira': 'nacional',
    'sport lisboa e benfica': 'sl benfica', 'benfica': 'sl benfica',
    'sporting clube de portugal': 'sporting cp',
    'vitoria': 'vitoria guimaraes',
    'aek': 'aek athens',
    'slavia praha': 'slavia prague',
    'rennes': 'stade rennais',
    'hapoel be er sheva': 'hapoel beer sheva',
})
# BUILD77 aliases
ALIASES.update({
    'vitoria de guimaraes': 'vitoria guimaraes',
    'amed sportif': 'amed sfk',
    'hapoel be er': 'hapoel beer sheva',
})
ALIASES.update({'erzurumspor': 'erzurum bb'})
def rows_of(d):
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        lists = [v for v in d.values() if isinstance(v, list)]
        return max(lists, key=len) if lists else []
    return []
def norm(s):
    s = str(s or '').translate(str.maketrans({'ı':'i','ø':'o','Ø':'O','ł':'l','Ł':'L','đ':'d','æ':'ae','œ':'oe','ß':'ss','þ':'th','ð':'d'}))
    s = unicodedata.normalize('NFKD', s)
    s = s.encode('ascii', 'ignore').decode().lower().replace('&', ' and ')
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    words = [w for w in s.split() if w not in ('fc','cf','afc','fk','sk','sv','bsc','sc','cd','rcd','pae','the')]
    return ' '.join(words)
def canon(s):
    n = norm(s)
    return ALIASES.get(n, n)
def canonical_league(key):
    if key in LEAGUES:
        return key
    s = str(key or '').lower()
    checks = [
        ('egyptian', 'Egyptian Premier League'),
        ('saudi', 'Saudi Pro League'),
        ('turkish', 'Turkish Super Lig'),
        ('champions', 'UEFA Champions League'),
        ('europa', 'UEFA Europa League'),
        ('championship', 'English Championship'),
        ('premier league', 'English Premier League'),
        ('la liga', 'Spanish La Liga'),
        ('serie a', 'Italian Serie A'),
        ('2. bundesliga', 'German 2. Bundesliga'),
        ('bundesliga', 'German Bundesliga'),
        ('ligue 1', 'French Ligue 1'),
        ('eredivisie', 'Dutch Eredivisie'),
        ('primeira', 'Portuguese Primeira Liga'),
    ]
    for needle, league in checks:
        if needle in s:
            return league
    return None
def fetch_json(url, headers=None):
    h = {'User-Agent': 'Sigma/1.0'}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)
def num(v):
    try:
        return int(float(v))
    except Exception:
        return None
def collect_entries(obj, out):
    if isinstance(obj, dict):
        st = obj.get('standings')
        if isinstance(st, dict) and isinstance(st.get('entries'), list):
            out.extend(st['entries'])
        for v in obj.values():
            collect_entries(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_entries(v, out)
def parse_espn(payload):
    entries = []
    collect_entries(payload, entries)
    rows = []
    seen = set()
    for i, e in enumerate(entries):
        team = e.get('team') or {}
        name = team.get('displayName') or team.get('name') or team.get('shortDisplayName')
        if not name or canon(name) in seen:
            continue
        seen.add(canon(name))
        stats = {}
        for x in e.get('stats') or []:
            if isinstance(x, dict) and x.get('name'):
                stats[x['name']] = x.get('value', x.get('displayValue'))
        gf = num(stats.get('pointsFor', stats.get('goalsFor')))
        ga = num(stats.get('pointsAgainst', stats.get('goalsAgainst')))
        logos = team.get('logos') or []
        badge = next((x.get('href') for x in logos
                      if isinstance(x, dict) and x.get('href')), None)
        rows.append({
            'rank': num(stats.get('rank', stats.get('position'))) or len(rows) + 1,
            'team': name,
            'badge': badge,
            'played': num(stats.get('gamesPlayed', stats.get('played'))),
            'wins': num(stats.get('wins', stats.get('won'))),
            'draws': num(stats.get('ties', stats.get('draws'))),
            'losses': num(stats.get('losses')),
            'gf': gf, 'ga': ga,
            'gd': num(stats.get('pointDifferential', stats.get('goalDifference'))),
            'points': num(stats.get('points')),
        })
    return sorted(rows, key=lambda r: r['rank'])
def parse_openliga(payload):
    rows = []
    for i, e in enumerate(payload or []):
        rows.append({
            'rank': i + 1,
            'team': e.get('teamName') or e.get('shortName'),
            'played': num(e.get('matches')),
            'wins': num(e.get('won')),
            'draws': num(e.get('draw')),
            'losses': num(e.get('lost')),
            'gf': num(e.get('goals')),
            'ga': num(e.get('opponentGoals')),
            'gd': num(e.get('goalDiff')),
            'points': num(e.get('points')),
        })
    return rows
def valid(rows, expected_min):
    return (len(rows) >= expected_min and
            all(r.get('team') and r.get('rank') is not None and
                r.get('played') is not None and r.get('wins') is not None and
                0 <= r['wins'] <= r['played'] for r in rows) and
            max(r['played'] for r in rows) > 0)
def match_team(team, rows):
    c = canon(team)
    exact = [r for r in rows if canon(r['team']) == c]
    if len(exact) == 1:
        return exact[0]
    ct = set(c.split())
    cand = []
    for r in rows:
        rt = set(canon(r['team']).split())
        if ct and rt and (ct <= rt or rt <= ct):
            cand.append(r)
    return cand[0] if len(cand) == 1 else None

PITCH_IDS = {
    'Egyptian Premier League': 'l_46aZMC',
    'Saudi Pro League': 'l_0Lpz1f',
    'Turkish Super Lig': 'l_0S1uaf',
    'UEFA Europa League': 'l_38d9HA',
}
def pitch_table(league, season):
    key = next((os.environ.get(n) for n in
                ('PITCHAPI_KEY', 'PITCH_API_KEY', 'PITCHAPI_API_KEY',
                 'PITCH_KEY') if os.environ.get(n)), None)
    if not key:
        raise ValueError('pitchapi key missing in env')
    url = ('https://api.pitchapi.dev/v1/leagues/%s/matches'
           '?season=%s/%s&status=all' % (PITCH_IDS[league], season, season + 1))
    payload = fetch_json(url, {'X-API-Key': key})
    matches = ((payload.get('data') or {}).get('matches')
               or payload.get('matches') or [])
    table, played = {}, 0
    for m in matches:
        sh, sa = m.get('score_home'), m.get('score_away')
        status = str(m.get('status') or '').lower()
        if sh is None or sa is None or status in (
                'scheduled', 'upcoming', 'postponed', 'cancelled', 'live'):
            continue
        home_team = m.get('home_team') or {}
        away_team = m.get('away_team') or {}
        home = home_team.get('name')
        away = away_team.get('name')
        if not home or not away:
            continue
        played += 1
        badges = {}
        for team_name, team_obj in ((home, home_team), (away, away_team)):
            badges[team_name] = next(
                (team_obj.get(k) for k in
                 ('image_url', 'logo_url', 'logo', 'badge_url', 'badge',
                  'crest_url', 'crest', 'image', 'photo', 'emblem', 'icon')
                 if isinstance(team_obj.get(k), str)
                 and team_obj.get(k).startswith('http')), None)
        for name, gf, ga in ((home, sh, sa), (away, sa, sh)):
            r = table.setdefault(name, {
                'team': name, 'played': 0, 'wins': 0, 'draws': 0,
                'losses': 0, 'gf': 0, 'ga': 0, 'gd': 0, 'points': 0,
                'badge': None})
            if badges.get(name) and not r.get('badge'):
                r['badge'] = badges[name]
            r['played'] += 1
            r['gf'] += gf
            r['ga'] += ga
            if gf > ga:
                r['wins'] += 1
                r['points'] += 3
            elif gf == ga:
                r['draws'] += 1
                r['points'] += 1
            else:
                r['losses'] += 1
    rows = sorted(table.values(),
                  key=lambda r: (-r['points'], -(r['gf'] - r['ga']),
                                 -r['gf'], r['team']))
    for i, r in enumerate(rows):
        r['rank'] = i + 1
        r['gd'] = r['gf'] - r['ga']
    if played < 30:
        raise ValueError('pitch played too few %s' % played)
    return rows
def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    season = now.year if now.month >= 7 else now.year - 1
    cards = rows_of(json.load(open(CARDS, encoding='utf-8')))
    card_teams = collections.defaultdict(set)
    for r in cards:
        league = canonical_league(r.get('league_key') or r.get('league'))
        if league:
            card_teams[league].update([r.get('home'), r.get('away')])
    old = {}
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding='utf-8')).get('leagues') or {}
        except Exception:
            old = {}
    leagues, errors = {}, []
    for league, (code, expected_min) in LEAGUES.items():
        rows, source = [], None
        url = ('https://site.api.espn.com/apis/v2/sports/soccer/%s/standings?season=%s'
               % (code, season))
        try:
            rows = parse_espn(fetch_json(url))
            source = 'espn:' + code
            if not valid(rows, expected_min):
                raise ValueError('invalid rows=%s' % len(rows))
        except Exception as e:
            errors.append('%s espn %s' % (league, str(e)[:140]))
            rows = []
        if not rows and league == 'German 2. Bundesliga':
            try:
                rows = parse_openliga(fetch_json(
                    'https://api.openligadb.de/getbltable/bl2/%s' % season))
                source = 'openligadb:bl2'
                if not valid(rows, expected_min):
                    raise ValueError('invalid rows=%s' % len(rows))
            except Exception as e:
                errors.append('%s openligadb %s' % (league, str(e)[:140]))
                rows = []
        if not rows and league in PITCH_IDS:
            try:
                rows = pitch_table(league, season)
                source = 'pitchapi-computed:' + PITCH_IDS[league]
                if not valid(rows, expected_min):
                    raise ValueError('invalid rows=%s' % len(rows))
            except Exception as e:
                errors.append('%s pitchapi %s' % (league, str(e)[:140]))
                rows = []
        if rows:
            leagues[league] = {
                'source': source, 'season': season,
                'fetched_at': now.isoformat(), 'stale': False,
                'teams': rows,
            }
        elif league in old:
            kept = dict(old[league])
            kept['stale'] = True
            leagues[league] = kept
        teams = sorted(t for t in card_teams.get(league, []) if t)
        unmatched = [t for t in teams
                     if not leagues.get(league) or
                     not match_team(t, leagues[league]['teams'])]
        played = [r['played'] for r in leagues.get(league, {}).get('teams', [])]
        print('BUILD75', league, 'source',
              leagues.get(league, {}).get('source'),
              'entries', len(leagues.get(league, {}).get('teams', [])),
              'played', (min(played), max(played)) if played else '',
              'coverage', '%s/%s' % (len(teams) - len(unmatched), len(teams)),
              'unmatched', unmatched[:12])
    for e in errors:
        print('BUILD75_ERROR', e)
    if not leagues:
        print('BUILD75_FAIL_NO_LEAGUES')
        return 1
    data = {'generated_at': now.isoformat(), 'season': season,
            'leagues': leagues, 'errors': errors}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print('BUILD75_DONE leagues', len(leagues), 'errors', len(errors),
          'out', OUT)
    return 0
if __name__ == '__main__':
    sys.exit(main())
