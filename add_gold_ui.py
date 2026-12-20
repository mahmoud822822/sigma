import pathlib
p = pathlib.Path('index.html')
t = p.read_text(encoding='utf-8')
# 1. CSS للانتقالات والزراير والذهبي
css = """
<style>
#gold-bar{position:sticky;top:0;z-index:20;display:flex;gap:8px;overflow-x:auto;padding:10px;background:#111}
.chip{white-space:nowrap;padding:8px 14px;border-radius:20px;background:#222;color:#fff;border:1px solid #333;cursor:pointer}
.chip.active{background:gold;color:#111;border-color:gold;font-weight:bold}
.card{transition:opacity .25s ease,transform .25s ease}
.card.hide{opacity:0;transform:scale(.98);display:none}
.gold-badge{background:gold;color:#111;font-weight:bold;padding:4px 10px;border-radius:12px;display:inline-block}
.card.gold{border:2px solid gold}
.btn{padding:8px 12px;border-radius:10px;background:#222;color:#fff;border:1px solid #333;cursor:pointer}
.btn-gold{background:gold;color:#111;font-weight:bold}
</style>
"""
if 'gold-bar' not in t:
 t = t.replace('</head>', css + '</head>', 1)
 bar = """<div id="gold-bar" class="notranslate"><button class="chip active" data-filter="all">الكل</button><button class="chip" data-filter="today">اليوم</button><button class="chip" data-filter="tomorrow">بكرة</button><button class="chip" data-filter="gold">⭐ الذهبي فقط</button><button class="chip" data-filter="goals">الأهداف</button><button class="chip" data-filter="corners">الركنيات</button><button class="btn" id="btn-more">عرض المزيد</button><button class="btn" id="btn-clear">مسح الفلاتر</button></div><div id="gold-section"></div>"""
 # حط الشريط بعد body
 import re
 m = re.search(r'<body[^>]*>', t)
 if m: t = t[:m.end()] + bar + t[m.end():]
# 2. JS للذهبي والاختصارات
js = """
<script>
function getGold(pr){
 if(!pr || pr.status!=='OK') return null;
 if(pr.p1>0.65) return {label:'فوز الأرض', p:pr.p1};
 if(pr.p2>0.65) return {label:'فوز الضيف', p:pr.p2};
 if(pr.over25>0.70) return {label:'Over 2.5', p:pr.over25};
 if(pr.btts>0.68) return {label:'الفريقين يسجلوا', p:pr.btts};
 if(pr.p1+pr.px>0.80) return {label:'1X', p:pr.p1+pr.px};
 return null;
}
document.addEventListener('click', function(e){
 var c = e.target.closest('.chip');
 if(!c) return;
 document.querySelectorAll('.chip').forEach(function(x){x.classList.remove('active')});
 c.classList.add('active');
 window.__goldFilter = c.dataset.filter;
 if(window.applyGoldFilter) window.applyGoldFilter(c.dataset.filter);
});
document.addEventListener('keydown', function(e){
 if(e.key.toLowerCase()==='g'){ document.querySelector('[data-filter="gold"]').click(); }
 if(e.key.toLowerCase()==='a'){ document.querySelector('[data-filter="all"]').click(); }
 if(e.key.toLowerCase()==='t'){ document.querySelector('[data-filter="today"]').click(); }
});
</script>
"""
if 'getGold' not in t:
 t = t.replace('</body>', js + '</body>', 1)
p.write_text(t, encoding='utf-8')
print('HAS_GOLD_BAR', 'gold-bar' in t)
print('HAS_GOLD_JS', 'getGold' in t)
print('HAS_NOTRANSLATE', 'notranslate' in t.lower())
print('LEN', len(t))
