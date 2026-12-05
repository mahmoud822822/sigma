import pathlib
p = pathlib.Path('index.html')
t = p.read_text(encoding='utf-8')
added = []
# 1. لماذا ذهبي - لو مش موجود
if 'why-gold' not in t:
    t = t.replace('</body>', '''
<div id="why-gold" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999;padding:20px"><div style="background:#111;color:#fff;border-radius:16px;padding:18px;max-width:420px;margin:60px auto"><h3 style="color:#FFD700">لماذا ذهبي؟</h3><div id="why-gold-text"></div><button onclick="document.getElementById('why-gold').style.display='none'" style="margin-top:12px;width:100%;padding:10px;border-radius:10px;background:#FFD700;border:none;font-weight:bold">اقفل</button></div></div>
<script>
function showWhyGold(m){
  var el=document.getElementById('why-gold-text');
  el.innerHTML='الثقة: '+m.prediction.confidence+'%<br>توقع النتيجة: '+m.prediction.score+'<br>أهداف متوقعة: '+m.prediction.home_goals_pred+' - '+m.prediction.away_goals_pred+'<br>ركنيات متوقعة: '+m.prediction.total_corners_pred+'<br>أوفر 2.5: '+(m.prediction.over25*100).toFixed(0)+'%';
  document.getElementById('why-gold').style.display='block';
}
function copyWhatsApp(m){
  var txt='SIGMA GOLD: '+m.team1+' vs '+m.team2+' - توقع '+m.prediction.score+' - ثقة '+m.prediction.confidence+'% - ركنيات '+m.prediction.total_corners_pred;
  navigator.clipboard.writeText(txt).then(()=>alert('اتنسخ للواتساب'));
}
function shareAsImage(m){
  var c=document.createElement('canvas'); c.width=600; c.height=300; var x=c.getContext('2d');
  x.fillStyle='#111'; x.fillRect(0,0,600,300); x.fillStyle='#FFD700'; x.font='bold 26px Arial'; x.fillText('SIGMA GOLD',20,50);
  x.fillStyle='#fff'; x.font='20px Arial'; x.fillText(m.team1+' vs '+m.team2,20,110); x.fillText('توقع: '+m.prediction.score+' - ثقة '+m.prediction.confidence+'%',20,160); x.fillText('ركنيات: '+m.prediction.total_corners_pred,20,210);
  var a=document.createElement('a'); a.download='sigma-gold.png'; a.href=c.toDataURL(); a.click();
}
</script>
</body>''')
    added.append('why-gold + whatsapp + share-image')
# 2. المفضلة - localStorage
if 'sigma_fav' not in t:
    t = t.replace('</body>', '<script>function toggleFav(k){var f=JSON.parse(localStorage.getItem("sigma_fav")||"[]"); var i=f.indexOf(k); if(i>=0) f.splice(i,1); else f.push(k); localStorage.setItem("sigma_fav",JSON.stringify(f)); location.reload();}</script></body>')
    added.append('favorites')
p.write_text(t, encoding='utf-8')
print('ADDED', added if added else 'already exists')
