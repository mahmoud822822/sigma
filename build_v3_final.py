import json, pathlib
# نقرأ ديسمبر 299 + فورمة 2025-26
dec_data=json.loads(pathlib.Path('data/matches_december_v3.json').read_text(encoding='utf-8'))
matches=dec_data['matches'] if isinstance(dec_data, dict) else dec_data
ratings=json.loads(pathlib.Path('data/team_ratings_2025.json').read_text(encoding='utf-8'))
html=pathlib.Path('index.html').read_text(encoding='utf-8')
# شيل توقعات V2 القديمة لو موجودة
if 'SIGMA-PRED-V2' in html:
    import re
    html=re.sub(r'<!-- SIGMA-PRED-V2 -->.*?</script>', '', html, flags=re.S)
# ركّب V3: فورمة فريق حقيقية + Poisson خاص بكل ماتش
v3 = r'''
<!-- SIGMA-V3-TEAM-FORM -->
<script>
window.SIGMA_RATINGS = __RATINGS__;
function pois(k,lam){let p=Math.exp(-lam);for(let i=1;i<=k;i++)p*=lam/i;return p;}
function teamForm(name){let r=window.SIGMA_RATINGS[name]; if(!r||!r.n||r.n<10) return null; return {att:(r.gf/r.n)/1.35, def:(r.ga/r.n)/1.35, gf:r.gf, ga:r.ga, n:r.n};}
function addPredV3(){
  document.querySelectorAll('.match, [data-match]').forEach(el=>{
    if(el.querySelector('.pred-v3')) return;
    let txt=el.textContent||'';
    // حاول نجيب اسم الفريقين من عنوان الماتش
    let title=(el.querySelector('.teams, h3, b')||{}).textContent||'';
    let parts=title.split('VS'); if(parts.length<2) return;
    let h=parts[0].trim(), a=parts[1].trim();
    let fh=teamForm(h), fa=teamForm(a);
    let lg=(el.querySelector('.meta, .league')||{}).textContent||'';
    let baseH=1.40, baseA=1.10;
    if(lg.includes('Premier')){baseH=1.55;baseA=1.17;}
    let lamH, lamA, note;
    if(fh&&fa){ lamH=baseH*fh.att*fa.def; lamA=baseA*fa.att*fh.def; note='فورمة حقيقية 2025-26: '+h+' '+fh.gf+'-'+fh.ga+' في '+fh.n+' • '+a+' '+fa.gf+'-'+fa.ga+' في '+fa.n; }
    else { lamH=baseH; lamA=baseA; note='فورمة ناقصة لفريق - استخدمنا متوسط دوري + GOLD=ABSTAIN'; }
    lamH=Math.max(0.3, Math.min(3.5, lamH)); lamA=Math.max(0.3, Math.min(3.5, lamA));
    let over=0,btts=0,cs=[];
    for(let hh=0;hh<=4;hh++)for(let aw=0;aw<=4;aw++){let p=pois(hh,lamH)*pois(aw,lamA); if(hh+aw>=3)over+=p; if(hh>0&&aw>0)btts+=p; cs.push({s:hh+'-'+aw,p});}
    cs.sort((x,y)=>y.p-x.p);
    let top=cs.slice(0,3).map(x=>x.s+' ('+Math.round(x.p*100)+'%)').join(' • ');
    let ph=0,pd=0,pa=0;
    for(let hh=0;hh<=4;hh++)for(let aw=0;aw<=4;aw++){let p=pois(hh,lamH)*pois(aw,lamA); if(hh>aw)ph+=p; else if(hh==aw)pd+=p; else pa+=p;}
    let gold='ABSTAIN - فورمة ناقصة';
    let conf=Math.max(ph,pd,pa);
    if(fh&&fa&&conf>=0.55){ gold = ph>pa&&ph>pd ? 'GOLD: فوز صاحب الأرض ('+Math.round(ph*100)+'%)' : pa>ph&&pa>pd ? 'GOLD: فوز الضيف ('+Math.round(pa*100)+'%)' : 'GOLD: تعادل ('+Math.round(pd*100)+'%)'; }
    let corners=(10.2 + (lamH+lamA-2.5)*1.2).toFixed(1);
    let d=document.createElement('div'); d.className='pred-v3';
    d.style.cssText='margin-top:8px;background:#0f1e2e;border:1px solid #ffd700;border-radius:10px;padding:10px;font-size:12px;line-height:1.7';
    d.innerHTML='<b style="color:#ffd700">V3 - توقع خاص بالفريق - Poisson من فورمة حقيقية</b><br>'+note+'<br>فوز صاحب الأرض: '+Math.round(ph*100)+'% • تعادل: '+Math.round(pd*100)+'% • فوز الضيف: '+Math.round(pa*100)+'%<br>أهداف متوقعة: '+lamH.toFixed(2)+' - '+lamA.toFixed(2)+' • Over 2.5: '+Math.round(over*100)+'% • BTTS: '+Math.round(btts*100)+'%<br>ركنيات تقدير من قوة الفريق: '+corners+' (نطاق 9-12)<br>نتيجة صحيحة Top 3: '+top+'<br><b>'+gold+'</b> • أمان: '+(ph+pd>=0.65?'1X':'X2 / 12');
    el.appendChild(d);
  });
}
setTimeout(addPredV3,800); setTimeout(addPredV3,2000);
</script>
'''
v3=v3.replace('__RATINGS__', json.dumps(ratings, ensure_ascii=False))
if '</body>' in html:
    html=html.replace('</body>', v3+'</body>')
else:
    html+=v3
pathlib.Path('index_v3.html').write_text(html, encoding='utf-8')
print('OK wrote index_v3.html', len(html), 'matches dec', len(matches))
