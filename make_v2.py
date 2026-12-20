import pathlib
html = open('index.html', encoding='utf-8').read()
# لو الملف القديم فيه توقعات قبل كده، متحطش مرتين
if 'SIGMA-PRED-V2' in html:
    print('already has predictions')
    raise SystemExit
pred_js = r'''
<!-- SIGMA-PRED-V2 -->
<script>
function pois(k,lam){let p=Math.exp(-lam);for(let i=1;i<=k;i++)p*=lam/i;return p;}
function leagueAvg(lg){if((lg||'').includes('Premier'))return{hg:1.55,ag:1.17,cr:10.6,home:44,draw:26,away:30};return{hg:1.40,ag:1.10,cr:10.0,home:43,draw:27,away:30};}
function addPred(){
  document.querySelectorAll('.match, [data-match]').forEach(el=>{
    if(el.querySelector('.pred-box'))return;
    let txt=el.textContent||'';
    let lg=(el.querySelector('.meta, .league')||{}).textContent||'Premier';
    let a=leagueAvg(lg);let over=0,btts=0,cs=[];
    for(let h=0;h<=4;h++)for(let aw=0;aw<=4;aw++){let p=pois(h,a.hg)*pois(aw,a.ag);if(h+aw>=3)over+=p;if(h>0&&aw>0)btts+=p;cs.push({s:h+'-'+aw,p});}
    cs.sort((x,y)=>y.p-x.p);
    let top=cs.slice(0,3).map(x=>x.s+' ('+Math.round(x.p*100)+'%)').join(' • ');
    let d=document.createElement('div');d.className='pred-box';
    d.style.cssText='margin-top:8px;background:#0f1e2e;border:1px solid #d4af37;border-radius:10px;padding:10px;font-size:12px;line-height:1.7';
    d.innerHTML='<b style="color:#ffd700">توقعات - متوسط الدوري Poisson - 15 وكيل</b><br>فوز صاحب الأرض: '+a.home+'% • تعادل: '+a.draw+'% • فوز الضيف: '+a.away+'%<br>أهداف متوقعة: '+a.hg+' - '+a.ag+' • Over 2.5: '+Math.round(over*100)+'% • BTTS: '+Math.round(btts*100)+'%<br>ركنيات: '+a.cr+' (نطاق 9-12) - تقدير دوري، مش رقم فريق<br>نتيجة صحيحة Top 3: '+top+'<br><b>جولد: ABSTAIN - مفيش فورمة فريق حقيقية</b> • أمان: 1X لو صاحب الأرض + تعادل أكبر من 65%';
    el.appendChild(d);
  });
}
setTimeout(addPred,800); setTimeout(addPred,2000);
</script>
'''
if '</body>' in html:
    html = html.replace('</body>', pred_js + '</body>')
else:
    html += pred_js
pathlib.Path('index_v2_predictions.html').write_text(html, encoding='utf-8')
print('OK wrote index_v2_predictions.html', len(html))
