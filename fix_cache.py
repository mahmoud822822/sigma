import pathlib
p=pathlib.Path('index.html')
t=p.read_text(encoding='utf-8')
t=t.replace('data/matches.json?v=231','data/matches.json?v=232').replace('data/matches.json?v=229','data/matches.json?v=232').replace('data/matches.json"','data/matches.json?v=232"')
t=t.replace("fetch('data/matches.json","fetch('data/matches.json?v=232")
t=t.replace('fetch("data/matches.json','fetch("data/matches.json?v=232')
p.write_text(t,encoding='utf-8')
print('BUMPED TO 232')
