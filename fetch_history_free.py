import os, json, urllib.request, urllib.parse, pathlib
KEY = os.environ.get('API_FOOTBALL_KEY','').strip()
LEAGUES = [(233,'Egyptian Premier League'), (307,'Saudi Pro League'), (128,'Argentine Primera Division'), (3,'UEFA Europa League'), (848,'UEFA Conference League')]
for lid, lname in LEAGUES:
    for season in [2023, 2024]:
        qs = urllib.parse.urlencode({'league': lid, 'season': season})
        url = f"https://v3.football.api-sports.io/fixtures?{qs}"
        req = urllib.request.Request(url, headers={'x-apisports-key': KEY})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read().decode('utf-8'))
            print('OK', lname, season, 'results', j.get('results'), 'errors', j.get('errors'))
        except Exception as e:
            print('FAIL', lname, season, e)
