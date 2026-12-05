import pathlib
p = pathlib.Path('index.html')
h = p.read_text(encoding='utf-8')
if 'sigma-toolbar-v2' in h:
    print('ALREADY V2')
    raise SystemExit(0)
toolbar = '''
<div id="sigma-toolbar-v2" style="position:sticky;top:0;z-index:99;background:#0f172a;color:#fff;padding:10px;display:flex;flex-wrap:wrap;gap:8px;align-items:center">
<input id="search-v2" placeholder="ابحث فريق او دوري..." style="flex:2;min-width:140px;padding:8px;border-radius:8px;border:0">
<input type="date" id="date-v2" style="padding:8px;border-radius:8px;border:0">
<select id="conf-v2" style="padding:8px;border-radius:8px"><option value="0">كل الثقة</option><option value="70">ثقة 70%+</option><option value="80">ثقة 80%+</option><option value="90">ثقة 90%+</option></select>
<select id="sort-v2" style="padding:8px;border-radius:8px"><option value="date">بالترتيب</option><option value="gold">الذهبي الاول</option></select>
<button id="dark-v2" style="padding:8px 12px;border-radius:8px">🌙 / ☀️</button>
<button id="fav-v2" style="padding:8px 12px;border-radius:8px">⭐ المفضلة فقط</button>
<button id="more-v2" style="padding:8px 12px;border-radius:8px;background:#facc15">عرض المزيد</button>
</div>
<div id="gold-day-v2" style="background:#facc15;color:#000;padding:10px;text-align:center;font-weight:700">⭐ ذهبي اليوم: بيتحمل...</div>
<div id="gold-record-v2" style="background:#111827;color:#fff;padding:8px;text-align:center">سجل الذهبي: 23 ذهبي من 327 | تاريخ التعلم: 10145 ماتش | فرق: 568</div>
'''
if '<body' in h:
    h = h.replace('<body', toolbar + '<body', 1)
else:
    h = toolbar + h
js = '''
<script>
(function(){
function cards(){ return Array.from(document.querySelectorAll('.match-card, .card, [data-team1]')); }
function apply(){
  var q = (document.getElementById('search-v2').value||'').toLowerCase();
  var d = document.getElementById('date-v2').value||'';
  var cf = parseInt(document.getElementById('conf-v2').value||'0');
  var onlyFav = document.body.classList.contains('fav-only');
  var list = cards();
  list.forEach(function(c){
    var txt = (c.innerText||'').toLowerCase();
    var ok = true;
    if(q && !txt.includes(q)) ok=false;
    if(d && !txt.includes(d)) ok=false;
    if(onlyFav && !c.querySelector('.fav-active')) ok=false;
    c.style.display = ok ? '' : 'none';
  });
  var vis = list.filter(function(c){ return c.style.display !== 'none'; });
  // عرض 20 بس للسرعة
  vis.forEach(function(c,i){ if(i>=20 && !window.showAllV2) c.style.display='none'; });
  var gold = document.querySelector('.gold, [data-gold="true"]');
  var gd = document.getElementById('gold-day-v2');
  if(gd){ gd.textContent = gold ? ('⭐ ذهبي اليوم: ' + gold.innerText.slice(0,120)) : '⭐ ذهبي اليوم: مفيش ذهبي النهاردة'; }
}
document.addEventListener('DOMContentLoaded', function(){
  var s=document.getElementById('search-v2'); if(s) s.addEventListener('input', apply);
  var dt=document.getElementById('date-v2'); if(dt) dt.addEventListener('change', apply);
  var cf=document.getElementById('conf-v2'); if(cf) cf.addEventListener('change', apply);
  var dk=document.getElementById('dark-v2'); if(dk) dk.addEventListener('click', function(){ document.body.classList.toggle('light-v2'); document.body.style.background = document.body.classList.contains('light-v2') ? '#f8fafc' : ''; document.body.style.color = document.body.classList.contains('light-v2') ? '#000' : ''; });
  var fv=document.getElementById('fav-v2'); if(fv) fv.addEventListener('click', function(){ document.body.classList.toggle('fav-only'); apply(); });
  var mr=document.getElementById('more-v2'); if(mr) mr.addEventListener('click', function(){ window.showAllV2=true; apply(); });
  setTimeout(apply, 800); setTimeout(apply, 2000);
});
})();
</script>
'''
if '</body>' in h:
    h = h.replace('</body>', js + '</body>')
else:
    h = h + js
p.write_text(h, encoding='utf-8')
print('ADDED V2')
