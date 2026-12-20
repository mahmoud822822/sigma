import pathlib
p=pathlib.Path('index.html')
t=p.read_text(encoding='utf-8')
if 'notranslate' not in t.lower():
 t=t.replace('<head>', '<head>\n<meta name="google" content="notranslate">', 1)
if 'translate=' not in t.lower():
 t=t.replace('<html', '<html translate="no"', 1)
if 'class="notranslate"' not in t:
 t=t.replace('<body', '<body class="notranslate"', 1)
p.write_text(t,encoding='utf-8')
print('HAS_NOTRANSLATE', 'notranslate' in t.lower())
print('HAS_FETCH', 'fetch' in t)
print('LEN', len(t))
