import pathlib,re
p=pathlib.Path('index.html')
t=p.read_text(encoding='utf-8')
parts=list(re.finditer(r'<script.*?>.*?</script>', t, flags=re.DOTALL|re.IGNORECASE))
rem=0
out=t
for m in reversed(parts):
 blk=m.group(0)
 if 'setInterval' in blk:
  out=out[:m.start()]+out[m.end():]
  rem+=1
lines=[ln for ln in out.splitlines() if 'setInterval' not in ln]
out2='\n'.join(lines)
p.write_text(out2,encoding='utf-8')
print('REMOVED_BLOCKS',rem)
print('HAS_INTERVAL', 'setInterval' in out2)
print('HAS_FETCH', 'fetch' in out2)
print('HAS_MATCHES', 'matches.json' in out2)
print('LEN',len(out2))
