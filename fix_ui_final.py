import pathlib
p=pathlib.Path('index.html')
t=p.read_text(encoding='utf-8')
js="<script>\n"
js+="setInterval(()=>{\n"
js+="let cards=[...document.querySelectorAll('div')].filter(d=>d.textContent.includes('VS'));\n"
js+="let el=[...document.querySelectorAll('*')].find(e=>e.textContent.includes('\\u0639\\u062f\\u062f'));\n"
js+="if(el&&cards.length>0){el.textContent='\\u0639\\u062f\\u062f \\u0627\\u0644\\u0645\\u0627\\u062a\\u0634\\u0627\\u062a: '+cards.length;}\n"
js+="},1000);\n"
js+="document.addEventListener('DOMContentLoaded',()=>{\n"
js+="let sel=document.querySelector('select');\n"
js+="if(sel){let opts=[...sel.options];let first=opts.shift();opts.sort((a,b)=>a.text.localeCompare(b.text));sel.innerHTML='';sel.appendChild(first);opts.forEach(o=>sel.appendChild(o));}\n"
js+="});\n"
js+="</script>\n"
if 'setInterval' not in t:
 t=t.replace('</body>',js+'</body>')
 p.write_text(t,encoding='utf-8')
 print('patched')
else:
 print('already patched')
