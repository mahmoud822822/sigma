import pathlib
p=pathlib.Path('index.html')
lines=p.read_text(encoding='utf-8').splitlines()
for i,ln in enumerate(lines,1):
 low=ln.lower()
 if any(k in low for k in ['setinterval','settimeout','reload','refresh','fetch(','innerhtml','animation','keyframes']):
  print(i, ln.strip()[:220])
print('TOTAL_LINES', len(lines))
