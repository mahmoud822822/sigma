const $=s=>document.querySelector(s);
let lang=localStorage.getItem('sigma-lang')||'ar';
let matches=[],history=[],accuracyData=null,accuracyLoading=false,calibrationData=null,calibrationLoading=false;
const T={
 ar:{title:'سيجما',sub:'تحليل وتوقعات ذكية',golden:'الورقة الذهبية',history:'سجل النتائج والتعلم الذاتي',search:'ابحث عن فريق...',allLeagues:'كل البطولات',allDates:'كل الأيام',matches:'ماتشات',strong:'احتمالات 65%+',goals:'متوسط فوق 2.5',accuracy:'دقة الأرشيف القديم',noHistory:'لسه مفيش نتائج منتهية متسجلة للتعلم.',evidence:'الاستنتاج من الداتا فقط',cards:'بطاقات كل شيء',pick:'أعلى احتمال خام',updated:'آخر تحديث',foot:'النسب احتمالات نموذج خام وليست توصيات',correct:'صح',wrong:'غلط',yesterday:'أمس',today:'اليوم',tomorrow:'غداً',afterTomorrow:'بعد غداً',allTypes:'كل أنواع التوقع',typeWin:'فوز قوي',typeGoals:'أهداف',typeBtts:'BTTS',typeCorners:'ركنيات',typeStrong:'احتمال 65%+'},
 en:{title:'Sigma',sub:'Smart analysis & predictions',golden:'Golden Sheet',history:'Results & Self-Learning',search:'Search a team...',allLeagues:'All leagues',allDates:'All dates',matches:'Matches',strong:'65%+ probabilities',goals:'Avg Over 2.5',accuracy:'Old archive accuracy',noHistory:'No finished results recorded for learning yet.',evidence:'Inference from data only',cards:'Cards for everything',pick:'Highest raw probability',updated:'Last update',foot:'Probabilities are raw model outputs, not recommendations',correct:'Correct',wrong:'Wrong',yesterday:'Yesterday',today:'Today',tomorrow:'Tomorrow',afterTomorrow:'Day after',allTypes:'All prediction types',typeWin:'Strong win',typeGoals:'Goals',typeBtts:'BTTS',typeCorners:'Corners',typeStrong:'65%+ probability'}
};
const clamp=(v,a,b)=>Math.max(a,Math.min(b,Math.round(v)));
const name=(m,side)=>lang==='ar'?(m[side+'Ar']||m[side]):m[side];
const league=m=>lang==='ar'?(m.leagueAr||m.league):m.league;
function poissonCards(m){
 const [h,x,a]=m.probs,o=m.over25,b=m.btts;
 const o15=clamp(o+24,5,92),o05=clamp(o15+7,10,97),o35=clamp(o-25,8,80);
 const homeScore=clamp(b+h*.45,5,96),awayScore=clamp(b+a*.45,5,94);
 const htDraw=clamp(38+x*.3,30,54),rest=100-htDraw;
 const htHome=clamp(rest*h/Math.max(1,h+a),2,80),htAway=clamp(rest-htHome,2,80);
 const H=name(m,'home'),A=name(m,'away');
 const L=lang==='ar';
 const cornLbl=String(m.corners||'');
 let cornerRows=[];
 if(cornLbl&&Number.isFinite(Number(m.cornersProb))){
  const cp=clamp(Number(m.cornersProb),1,99);
  let opp='';
  if(/أقل\s*من/.test(cornLbl))opp=cornLbl.replace(/أقل\s*من/g,'أكثر من');
  else if(/أكثر\s*من/.test(cornLbl))opp=cornLbl.replace(/أكثر\s*من/g,'أقل من');
  else if(/تحت/.test(cornLbl))opp=cornLbl.replace(/تحت/g,'فوق');
  else if(/فوق/.test(cornLbl))opp=cornLbl.replace(/فوق/g,'تحت');
  else if(/under/i.test(cornLbl))opp=cornLbl.replace(/under/ig,'over');
  else if(/over/i.test(cornLbl))opp=cornLbl.replace(/over/ig,'under');
  cornerRows.push([sanitizeModelTextPlain(cornLbl),cp]);
  if(opp&&opp!==cornLbl)cornerRows.push([sanitizeModelTextPlain(opp),100-cp]);
  else cornerRows.push([L?'ركنيات أكثر من 11.5':'Corners Over 11.5',cp],[L?'ركنيات أقل من 11.5':'Corners Under 11.5',100-cp]);
 }else{
  const cornerBase={'8-10':55,'8-11':58,'9-11':62,'9-12':65,'10-12':68,'10-13':72}[m.corners]||60;
  const homeMore=clamp(45+(h-a)*.35,22,78);
  cornerRows=[
   [L?'ركنيات فوق 8.5':'Corners O8.5',cornerBase],[L?'ركنيات تحت 8.5':'Corners U8.5',100-cornerBase],
   [L?'ركنيات فوق 9.5':'Corners O9.5',cornerBase-14],[L?'ركنيات تحت 9.5':'Corners U9.5',100-(cornerBase-14)],
   [L?'ركنيات فوق 10.5':'Corners O10.5',cornerBase-28],[L?'ركنيات تحت 10.5':'Corners U10.5',100-(cornerBase-28)],
   [`${H} ${L?'ركنيات أكثر':'more corners'}`,homeMore],[`${A} ${L?'ركنيات أكثر':'more corners'}`,100-homeMore]
  ];
 }
 const cardsBase=m.league&&m.league.includes('CAF')?62:m.league&&m.league.includes('Serie')?60:m.league&&m.league.includes('La Liga')?58:m.league&&m.league.includes('Ligue')?57:m.league&&m.league.includes('Premier')?55:52;
 return [
  [L?'النتيجة':'Result',[[`${H} ${L?'يفوز':'win'}`,h],[L?'تعادل':'Draw',x],[`${A} ${L?'يفوز':'win'}`,a],['1X',h+x],['X2',x+a],[L?'بدون تعادل':'No draw',h+a]]],
  [L?'الأهداف':'Goals',[[L?'فوق 0.5':'Over 0.5',o05],[L?'تحت 0.5':'Under 0.5',100-o05],[L?'فوق 1.5':'Over 1.5',o15],[L?'تحت 1.5':'Under 1.5',100-o15],[L?'فوق 2.5':'Over 2.5',o],[L?'تحت 2.5':'Under 2.5',100-o],[L?'فوق 3.5':'Over 3.5',o35],[L?'تحت 3.5':'Under 3.5',100-o35]]],
  [L?'التسجيل':'Scoring',[['BTTS '+(L?'نعم':'Yes'),b],['BTTS '+(L?'لا':'No'),100-b],[`${H} ${L?'يسجل':'scores'}`,homeScore],[`${A} ${L?'يسجل':'scores'}`,awayScore],[`${L?'كلين شيت':'Clean sheet'} ${H}`,100-awayScore],[`${L?'كلين شيت':'Clean sheet'} ${A}`,100-homeScore]]],
  [L?'الشوطين والتوقيت':'Halves & timing',[[`${L?'أول هدف':'First goal'} ${H}`,clamp(homeScore/(homeScore+awayScore)*o05,5,85)],[`${L?'أول هدف':'First goal'} ${A}`,clamp(awayScore/(homeScore+awayScore)*o05,5,85)],[L?'تعادل الشوط الأول':'HT draw',htDraw],[`${L?'تقدم':'HT lead'} ${H}`,htHome],[`${L?'تقدم':'HT lead'} ${A}`,htAway],[L?'هدف في الشوطين':'Goal both halves',clamp(o15-18,5,90)],[L?'هدف قبل 30':'Goal before 30',clamp(18+o*.55,5,90)],[L?'هدف بعد 75':'Goal after 75',clamp(22+o*.5,5,90)]]],
  [L?'الركنيات':'Corners',cornerRows],
  [L?'الكروت والسيناريو':'Cards & scenario',[[L?'كروت صفراء فوق 3.5':'Yellow cards O3.5',cardsBase],[L?'كروت صفراء تحت 3.5':'Yellow cards U3.5',100-cardsBase],[L?'طرد':'Red card',m.league&&m.league.includes('CAF')?12:10],[L?'ضربة جزاء':'Penalty',clamp(24+o*.1,24,32)],[`${L?'النتيجة':'Score'} ${m.score}`,clamp(18-o*.08,11,16)],[L?'تعادل 1-1':'Draw 1-1',clamp(6+x*.25,8,15)],[`${H} ${L?'بفارق هدفين+':'by 2+'}`,clamp(h*.45,2,70)],[`${A} ${L?'بفارق هدفين+':'by 2+'}`,clamp(a*.4,2,70)],[L?'ماتش متقارب':'Close match',clamp(100-h*.45-a*.4,20,90)]]]
 ];
}
function sanitizeModelTextPlain(v){
 const api=window.SIGMA_UNIFIED_261;
 return api&&typeof api.sanitizeText==='function'?api.sanitizeText(v):String(v==null?'':v);
}
function bestPick(m){
 const opts=[
  {label:`${name(m,'home')} ${lang==='ar'?'يفوز':'win'}`,p:m.probs[0]},
  {label:`${name(m,'away')} ${lang==='ar'?'يفوز':'win'}`,p:m.probs[2]},
  {label:lang==='ar'?'فوق 2.5 أهداف':'Over 2.5 goals',p:m.over25},
  {label:lang==='ar'?'تحت 2.5 أهداف':'Under 2.5 goals',p:100-m.over25},
  {label:'BTTS '+(lang==='ar'?'نعم':'Yes'),p:m.btts},
  {label:'BTTS '+(lang==='ar'?'لا':'No'),p:100-m.btts}
 ];
 return opts.sort((a,b)=>b.p-a.p)[0];
}
function bar(label,p){
 const cls=p>=65?'neutral':p>=50?'yellow':'red';
 return `<div class="bar-row"><span>${label}</span><div class="track"><div class="fill ${cls}" style="width:${p}%"></div></div><b>${p}%</b></div>`;
}
const escHtml=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function modelNote262(){return 'النسب المعروضة احتمالات نموذج خام فقط وليست توصيات — مفيش أودز حقيقية.';}
function abstainBlock262(){return `<div class="s262-abstain" dir="ltr" style="text-align:left">ABSTAIN / NO SAFE BET<br><span>${escHtml(modelNote262())}</span></div>`;}
function satInfo262(prob,label){
 const api=window.SIGMA_UNIFIED_261;
 if(api&&typeof api.saturationInfo==='function')return api.saturationInfo({probability:prob,market:label||''});
 const p=Number(prob),l=String(label||'');
 const high=isFinite(p)&&p>=90;const triv=/(?:هانديكاب|handicap)/i.test(l)&&/(?:\+\s*1[.,]5|1[.,]5\s*\+)/.test(l)||/(?:ركنيات|corners?)[^\n]*(?:تحت|under)[^\n]*1[.,]5/i.test(l)||/(?:فوق|over)[^\n]*0[.,]5/i.test(l);
  return {saturated:high,trivial:triv,high:high,reason:high?'احتمال من 90%':(triv?'سوق تافه / شبه مؤكد':'')};
}
function modelClean262(v){
 const api=window.SIGMA_UNIFIED_261;
 return api&&typeof api.sanitizeText==='function'?api.sanitizeText(v==null?'':v):String(v==null?'':v);
}
function bucketPct(b){
  if(!b||!b.n)return null;
  const r=Number(b.rate||0);
  return Math.round(r>1?r:r*100);
}
function bucketText(b){
  const pct=bucketPct(b);
  return pct===null?'0/0':pct+'% '+b.hits+'/'+b.n;
}
function ensureCalibration(){
  if(calibrationData||calibrationLoading)return;
  calibrationLoading=true;
  fetch('data/ledger/calibration.json?v='+Date.now())
    .then(r=>r.ok?r.json():null)
    .then(d=>{calibrationData=d||{error:true};calibrationLoading=false;render();})
    .catch(()=>{calibrationData={error:true};calibrationLoading=false;});
}
function renderCalibration(){
  let box=document.getElementById('calibrationBox');
  if(!box){
    box=document.createElement('div');
    box.id='calibrationBox';
    const acc=document.getElementById('accBreakdown');
    const stats=$('#stats');
    if(acc&&acc.after)acc.after(box);
    else if(stats&&stats.after)stats.after(box);
  }
  if(!calibrationData){box.innerHTML='';return;}
  const L=lang==='ar';
  if(calibrationData.error){
    box.innerHTML='<div style="background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:12px;margin:10px 0">'+(L?'المعايرة المقفولة غير متاحة حاليًا':'Locked calibration unavailable')+'</div>';
    return;
  }
  const counts=calibrationData.counts||{};
  const locked=calibrationData.locked||{};
  const legacySec=calibrationData.legacy||{};
  const lockedOverall=locked.overall||{};
  const legacyOverall=legacySec.overall||{};
  const lockedPct=bucketPct(lockedOverall);
  const chip=(label,b)=>'<div style="background:rgba(255,255,255,.05);border-radius:12px;padding:10px 4px;text-align:center"><b style="display:block;font-size:18px">'+bucketText(b)+'</b><span style="display:block;font-size:12px;line-height:1.5">'+escHtml(label)+'</span></div>';
  const marketLabels={goals:L?'أهداف أكثر/أقل':'Over/Under goals',btts:'BTTS',win:L?'الفائز':'Winner',dc:L?'فرصة مزدوجة':'Double chance',corners:L?'ركنيات':'Corners',cards:L?'كروت':'Cards',handicap:L?'هانديكاب':'Handicap',team_goals:L?'أهداف فريق':'Team goals',parity:L?'زوجي/فردي':'Odd/Even'};
  const markets=Object.keys(marketLabels)
    .filter(k=>locked.by_kind&&locked.by_kind[k]&&locked.by_kind[k].n)
    .map(k=>chip(marketLabels[k],locked.by_kind[k])).join('');
  const roles=locked.roles||locked.by_role||locked.main||{};
  const roleLabels={main:L?'الأساسي':'Main',safest:L?'أعلى احتمال نموذجي':'Highest model probability',opportunity:L?'الفرصة':'Opportunity'};
  const roleChips=Object.keys(roleLabels)
    .filter(k=>roles[k]&&roles[k].n)
    .map(k=>chip(roleLabels[k],roles[k])).join('');
  const sampleNote=lockedOverall.n&&lockedOverall.n<30
    ? '<div style="font-size:12px;opacity:.75;margin-top:8px">'+(L?'عينة صغيرة، النسبة للمتابعة فقط لحد ما العينة تكبر':'Small sample, treat the rate as provisional')+'</div>'
    : '';
  box.innerHTML='<div style="background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:12px;margin:10px 0">'
    +'<div style="display:flex;justify-content:space-between;align-items:center;gap:10px"><b>🔒 '+(L?'المعايرة المقفولة T2':'Locked calibration T2')+'</b><b style="font-size:18px;text-align:end">'
    +(lockedPct===null?(L?'بانتظار أول تسوية':'Waiting for first settlement'):lockedPct+'% <small style="font-size:12px;opacity:.65">'+lockedOverall.hits+'/'+lockedOverall.n+'</small>')
    +'</b></div>'
    +'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px">'
    +'<div style="background:rgba(255,255,255,.05);border-radius:12px;padding:10px 4px;text-align:center"><b style="display:block;font-size:20px">'+(counts.checkpoint_records||0)+'</b><span style="font-size:12px">'+(L?'توقع مقفول':'Locked picks')+'</span></div>'
    +'<div style="background:rgba(255,255,255,.05);border-radius:12px;padding:10px 4px;text-align:center"><b style="display:block;font-size:20px">'+(locked.settled_matches||0)+'</b><span style="font-size:12px">'+(L?'ماتش متسوي':'Settled matches')+'</span></div>'
    +'<div style="background:rgba(255,255,255,.05);border-radius:12px;padding:10px 4px;text-align:center"><b style="display:block;font-size:20px">'+bucketText(legacyOverall)+'</b><span style="font-size:12px">Legacy · '+(legacySec.settled_matches||0)+' '+(L?'ماتش':'matches')+'</span></div>'
    +'</div>'
    +sampleNote
    +(markets?'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px">'+markets+'</div>'
      :'<div style="font-size:12px;opacity:.75;margin-top:10px">'+(L?'أسواق وأدوار Locked هتظهر بعد أول تسوية حقيقية، من غير نسبة مضللة قبلها':'Locked markets and roles appear after the first real settlement')+'</div>')
    +(roleChips?'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8px">'+roleChips+'</div>':'')
    +'</div>';
}
function render(){
 const t=T[lang];
 document.documentElement.lang=lang;document.documentElement.dir=lang==='ar'?'rtl':'ltr';
 $('#appTitle').textContent=t.title;$('#appSub').textContent=t.sub;$('#goldenTitle').textContent=t.golden;
 $('#historyTitle').textContent=t.history;$('#search').placeholder=t.search;$('#footNote').textContent=t.foot;
 $('#langBtn').textContent=lang==='ar'?'EN':'عربي';
 const upcoming263=matches.filter(m=>m.date>=sigmaCairoDate263(0));
  const strong=upcoming263.filter(m=>bestPick(m).p>=65).length;
  const avgGoals=upcoming263.length?Math.round(upcoming263.reduce((s,m)=>s+m.over25,0)/upcoming263.length):0;
 if(!accuracyData&&!accuracyLoading){accuracyLoading=true;fetch('data/sigma_accuracy.json?v='+Date.now()).then(r=>r.ok?r.json():null).then(d=>{accuracyData=d;render();}).catch(()=>{});}
ensureCalibration();
 const legacy=accuracyData&&accuracyData.legacy_prediction_log;
const winAcc=accuracyData&&accuracyData.archive&&accuracyData.archive.by_kind&&accuracyData.archive.by_kind.win;
const acc=legacy&&legacy.n?Math.round(legacy.rate*100)+'%':'—';
const accLabel=legacy&&legacy.n?t.accuracy+' '+legacy.hits+'/'+legacy.n+(winAcc&&winAcc.n?' · '+(lang==='ar'?'\u062d\u062f\u064a\u062b ':'recent ')+winAcc.hits+'/'+winAcc.n+' (n='+winAcc.n+(winAcc.n<30?' · '+(lang==='ar'?'عينة صغيرة':'small sample'):'')+')':''):t.accuracy;
 $('#stats').innerHTML=[[upcoming263.length,t.matches],[strong,t.strong],[avgGoals+'%',t.goals],[acc,accLabel]]
  .map(([v,l])=>`<div class="stat"><b>${v}</b><span>${l}</span></div>`).join('');
const bkAcc=accuracyData&&accuracyData.archive&&accuracyData.archive.by_kind;
let accBox=document.getElementById('accBreakdown');
if(!accBox){accBox=document.createElement('div');accBox.id='accBreakdown';const statsEl=$('#stats');if(statsEl&&statsEl.after)statsEl.after(accBox);}
if(bkAcc){
const accOrder=['goals','btts','win','dc','corners','cards','handicap','team_goals','parity'];
const accLabels={goals:lang==='ar'?'أكثر/أقل أهداف':'Over/Under goals',btts:lang==='ar'?'كلا الفريقين يسجلا':'BTTS',win:lang==='ar'?'الفائز':'Winner',dc:lang==='ar'?'فرصة مزدوجة':'Double chance',corners:lang==='ar'?'ركنيات':'Corners',cards:lang==='ar'?'كروت':'Cards',handicap:lang==='ar'?'هانديكاب':'Handicap',team_goals:lang==='ar'?'أهداف فريق':'Team goals',parity:lang==='ar'?'زوجي/فردي':'Odd/Even'};
let thAcc=0,tnAcc=0;Object.values(bkAcc).forEach(v=>{if(v&&v.n){thAcc+=v.hits||0;tnAcc+=v.n||0;}});
const chipsAcc=accOrder.filter(k=>bkAcc[k]&&bkAcc[k].n).map(k=>{const v=bkAcc[k];const pct=Math.round((v.rate||0)*100);const col=pct>=65?'#7dd3fc':pct>=50?'#FFD166':'#FF8A8A';const smallTag=v.n<30?' · '+(lang==='ar'?'عينة صغيرة (أرشيف قديم)':'small old archive sample'):'';const extra=k==='win'&&legacy&&legacy.n?'<small style="display:block;opacity:.65">'+(lang==='ar'?'أقدم ':'legacy ')+Math.round(legacy.rate*100)+'% '+legacy.hits+'/'+legacy.n+' (n='+legacy.n+')</small>':'';return '<div style="background:rgba(255,255,255,.05);border-radius:12px;padding:10px 4px;text-align:center"><b style="display:block;font-size:20px;color:'+col+'">'+pct+'%</b><span style="display:block;font-size:12px;line-height:1.5">'+accLabels[k]+'</span><small style="opacity:.65">n='+v.n+' · '+v.hits+'/'+v.n+smallTag+'</small>'+extra+'</div>';}).join('');
const mainAcc=accuracyData.archive.main&&accuracyData.archive.main.main;
const mainPct=mainAcc&&mainAcc.n?Math.round((mainAcc.rate||0)*100)+'%':(tnAcc?Math.round(thAcc/tnAcc*100)+'%':'—');
const mainFrac=mainAcc&&mainAcc.n?mainAcc.hits+'/'+mainAcc.n+' (n='+mainAcc.n+(mainAcc.n<30?(lang==='ar'?' · عينة صغيرة':' · small sample'):'')+')':(tnAcc?thAcc+'/'+tnAcc+' (n='+tnAcc+')':'—');
const accTitle=lang==='ar'?'دقة الأرشيف القديم من 9 ماتشات — مش معايرة مقفولة':'Old archive accuracy from 9 matches — not locked calibration';
const accNote=lang==='ar'?'دي دقة أرشيف قديم من 9 ماتشات (عينة صغيرة ومتراكبة) ومش معايرة مقفولة. الأسواق اللي مالهاش عينة منفصلة متخفية بدل عرض صفر مضلل.':'Old archive accuracy from 9 overlapping matches, not locked calibration. Markets without a separate sample are hidden.';
accBox.innerHTML='<div style="background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:12px;margin:10px 0"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap"><b>🎯 '+accTitle+'</b><b style="font-size:20px">'+mainPct+' <small style="font-size:12px;opacity:.65">'+mainFrac+'</small></b></div><div style="font-size:12px;opacity:.8;line-height:1.7;margin-top:6px">'+accNote+'</div><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px">'+chipsAcc+'</div></div>';
}else{accBox.innerHTML='';}

 renderCalibration();
 const goldenDay=off=>sigmaCairoDate263(off);
 const goldenToday=goldenDay(0),goldenLimit=goldenDay(2);
 let goldenPool=matches.filter(m=>m.date>=goldenToday&&m.date<=goldenLimit&&!m.fallback);
 if(goldenPool.length<3)goldenPool=matches.filter(m=>m.date>=goldenToday&&!m.fallback);
 const goldenKind=p=>p.label.includes('BTTS')?'btts':p.label.includes('2.5')?'goals':'win';
 const seenGold263=new Set();goldenPool=goldenPool.filter(m=>{const k=[m.date,[String(m.home||'').toLowerCase().replace(/\bfc\b/g,'').trim(),String(m.away||'').toLowerCase().replace(/\bfc\b/g,'').trim()].sort().join('|')].join('|');if(seenGold263.has(k))return false;seenGold263.add(k);return true;});let goldenAll=goldenPool.map(m=>({m,p:bestPick(m)}))
   .map(x=>Object.assign({},x,{sat:satInfo262(x.p.p,x.p.label)}))
   .sort((a,b)=>b.p.p-a.p.p||a.m.date.localeCompare(b.m.date));
 let goldenNormal=goldenAll.filter(x=>x.p.p>=65&&!(x.sat.saturated||x.sat.trivial));
 if(goldenNormal.length<3)goldenNormal=goldenAll.filter(x=>x.p.p>=60&&!(x.sat.saturated||x.sat.trivial));
 const goldenSat=goldenAll.filter(x=>(x.sat.saturated||x.sat.trivial)&&x.p.p>=60).slice(0,4);
 const golden=[],goldenLeagueCount={},goldenKindCount={};
 for(const x of goldenNormal){
   const lg=x.m.league||'',kd=goldenKind(x.p);
   if((goldenLeagueCount[lg]||0)>=2||(goldenKindCount[kd]||0)>=3)continue;
   golden.push(x);
   goldenLeagueCount[lg]=(goldenLeagueCount[lg]||0)+1;
   goldenKindCount[kd]=(goldenKindCount[kd]||0)+1;
   if(golden.length>=6)break;
 }
 if(golden.length<3){
   for(const x of goldenNormal){
     if(!golden.includes(x))golden.push(x);
     if(golden.length>=Math.min(3,goldenNormal.length))break;
   }
 }
 const goldenCombined=golden.slice(0,3).reduce((s,x)=>s*x.p.p/100,1);
 const goldenCardHtml=x=>{
   const m=x.m,p=x.p;
   return '<div class="gold-card'+(x.sat&&(x.sat.saturated||x.sat.trivial)?' sat':'')+'"><div><b>'+escHtml(name(m,'home'))+' × '+escHtml(name(m,'away'))+'</b></div>'
      +'<div><small>'+escHtml(m.date)+' '+escHtml(m.time||'')+' · '+escHtml(league(m))+'</small></div>'
      +'<div>'+escHtml(modelClean262(p.label))+'</div><b>'+p.p+'%</b>'
      +(x.sat&&(x.sat.saturated||x.sat.trivial)?'<div><small>'+(x.sat.high?'⚠ سوق مشبع / شبه مؤكد: ':'⚠ سوق تافه / شبه مؤكد: ')+escHtml(x.sat.reason)+'</small></div>':'')
      +'<div><small>'+(lang==='ar'?'احتمال نموذج خام — مش توصية':'Raw model probability — not a recommendation')+'</small></div></div>';
 };
 $('#golden').innerHTML=abstainBlock262()
   +((golden.length
   ? '<div class="gold-card" style="grid-column:1/-1"><div><b>'+(lang==='ar'?'أعلى احتمالات النموذج الخام — الورقة الذهبية (مش توصية)':'Highest raw model probabilities — Golden Sheet (not a recommendation)')+'</b></div>'
     +'<div>'+(lang==='ar'?'احتمال مشترك خام حسب النموذج (مش توصية)':'Combined raw model probability (not a recommendation)')+': <b>'+(goldenCombined*100).toFixed(1)+'%</b></div>'
     +'<div><small>'+(lang==='ar'?'احتمالات نموذج خام فقط — مفيش أودز حقيقية والقرار ABSTAIN / NO SAFE BET':'Raw model probabilities only — no real odds and decision ABSTAIN / NO SAFE BET')+'</small></div></div>'
   : '')
   + golden.map(goldenCardHtml).join('')
   + (goldenSat.length?'<div class="gold-card" style="grid-column:1/-1"><div><b>'+(lang==='ar'?'⚠️ ترتيب منفصل: أسواق مشبعة أو تافهة / شبه مؤكدة (مش ضمن الورقة الأساسية)':'⚠️ Separate ranking: saturated or trivial markets (excluded from main sheet)')+'</b></div><div><small>'+(lang==='ar'?'الأسواق دي متكررة/شبه مؤكدة زي +1.5 هانديكاب أو فوق 0.5 هدف، فمعروضة هنا بتحذير ومش بتتصدر.':'Trivial markets are shown separately with a warning and do not lead the sheet.')+'</small></div></div>'+goldenSat.map(goldenCardHtml).join('')
   : '')) || '<div class="gold-card">'+(lang==='ar'?'لا توجد احتمالات ذهبية خام في الجولة القادمة':'No raw golden probabilities in the next round')+'</div>';
 const rawQ=$('#search').value.trim(),q=rawQ.toLowerCase(),lf=$('#leagueFilter').value,df=$('#dateFilter').value,sf=$('#sortFilter').value,tf=$('#typeFilter').value;
 const dayStr=off=>sigmaCairoDate263(off);
  const dateOk=m=>{if(df==='yesterday')return m.date===dayStr(-1);if(!m.date||m.date<dayStr(0))return false;return !df||(df==='today'&&m.date===dayStr(0))||(df==='tomorrow'&&m.date===dayStr(1))||(df==='after'&&m.date===dayStr(2))||m.date===df;};
 const cornerP=m=>Number.isFinite(+m.cornersProb)&&+m.cornersProb>0?+m.cornersProb:({'8-10':55,'8-11':58,'9-11':62,'9-12':65,'10-12':68,'10-13':72}[m.corners]||0);
 const typeOk=m=>!tf||(tf==='win'&&Math.max(m.probs[0],m.probs[2])>=55)||(tf==='goals'&&Math.max(m.over25,100-m.over25)>=60)||(tf==='btts'&&Math.max(m.btts,100-m.btts)>=60)||(tf==='corners'&&cornerP(m)>=60)||(tf==='strong'&&bestPick(m).p>=65);
 const idApi=window.SIGMA_IDENTITY_261;
 const searchOk=m=>{
  if(!rawQ)return true;
  if(idApi&&typeof idApi.matchesQuery==='function')return idApi.matchesQuery(rawQ,m);
  return `${m.home} ${m.away} ${m.homeAr||''} ${m.awayAr||''} ${m.league||''} ${m.leagueAr||''}`.toLowerCase().includes(q);
 };
 let list=matches.filter(m=>(!lf||league(m)===lf)&&dateOk(m)&&typeOk(m)&&searchOk(m));
 if(sf==='confidence')list.sort((a,b)=>bestPick(b).p-bestPick(a).p);
 if(sf==='goals')list.sort((a,b)=>b.over25-a.over25);
 if(sf==='time')list.sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));
 const seenList263=new Set();const deduped263=list.filter(m=>{const k=[m.date,[String(m.home||'').toLowerCase().replace(/\bfc\b/g,'').trim(),String(m.away||'').toLowerCase().replace(/\bfc\b/g,'').trim()].sort().join('|')].join('|');if(seenList263.has(k))return false;seenList263.add(k);return true;});const shownList=deduped263.slice(0,60);window.__sigmaListTotal263=deduped263.length;
 $('#matches').innerHTML=shownList.map(m=>{
  const p=bestPick(m);
  const badge=idApi&&typeof idApi.matchIdentityBadge==='function'?idApi.matchIdentityBadge(m):'';
  const fb=!!m.fallback;
  const sat=satInfo262(p.p,p.label);
  const groups=fb?'':poissonCards(m).map(([g,cards])=>`<div class="group-title">${g}</div><div class="cards">${cards.map(([label,v])=>`<div class="mini ${v>=65?'neutral':v>=50?'mid':''}"><span>${label}</span><b>${clamp(v,1,99)}%</b><div class="track"><div class="fill ${v>=65?'neutral':v>=50?'yellow':''}" style="width:${clamp(v,1,99)}%"></div></div></div>`).join('')}</div>`).join('');
  const extraBars=bar(lang==='ar'?'تحت 2.5':'Under 2.5',100-m.over25)+bar('BTTS '+(lang==='ar'?'لا':'No'),100-m.btts);
  return `<article class="match" data-fallback="${fb?'1':'0'}" data-saturated="${(sat.saturated||sat.trivial)?'1':'0'}">
   ${abstainBlock262()}
   <div class="match-head"><span>${escHtml(league(m))}${badge?' · '+escHtml(badge):''}</span><span>${escHtml(m.date)} ${escHtml(m.time||'')}</span></div>
   ${fb?'<div class="s262-badge fallback">⚠️ بيانات غير كافية · متوسط دوري</div>':''}
   ${(sat.saturated||sat.trivial)?'<div class="s262-badge sat">'+(sat.high?'⚠ سوق مشبع / شبه مؤكد: ':'⚠ سوق تافه / شبه مؤكد: ')+escHtml(sat.reason)+'</div>':''}
   <div class="teams"><b>${escHtml(name(m,'home'))}</b><span class="vs">×</span><b>${escHtml(name(m,'away'))}</b></div>
   <div class="pick"><span>${fb?(lang==='ar'?'احتمال نموذجي عام (مش تحليل فريق)':'Generic model probability (not team analysis)'):t.pick+': '+escHtml(modelClean262(p.label))}</span><span>${p.p}%</span></div>
   <div class="bars">${bar(escHtml(name(m,'home')),m.probs[0])}${bar(lang==='ar'?'تعادل':'Draw',m.probs[1])}${bar(escHtml(name(m,'away')),m.probs[2])}${bar(lang==='ar'?'فوق 2.5':'Over 2.5',m.over25)}${extraBars}${m.cornersProb!=null?bar(escHtml(modelClean262(m.corners||(lang==='ar'?'ركنيات':'Corners'))),Number(m.cornersProb)):''}</div>
   ${fb
    ? `<div class="evidence">⚠️ ${lang==='ar'?'بيانات غير كافية · متوسط دوري — الاحتمالات دي عامة ومش تحليل خاص بالفريقين.':'Insufficient data · league average — generic probabilities, not team-specific analysis.'}</div>`
    : `<div class="evidence"><b>${t.evidence}:</b> ${escHtml(modelClean262(lang==='ar'?(m.evidenceAr||''):(m.evidenceEn||m.evidenceAr||'')))}</div><details><summary>${t.cards}</summary>${groups}</details>`}
  </article>`;
 }).join('')||`<div class="empty">—</div>`;
 $('#history').innerHTML=history.length?history.slice(-20).reverse().map(h=>`<div class="history-row"><span>${h.home} × ${h.away}</span><span>${h.actual||''}</span><b>${h.correct===undefined?'':h.correct?t.correct:t.wrong}</b></div>`).join(''):`<div class="empty">${t.noHistory}</div>`;
}
function fillFilters(){
 const t=T[lang];
 const leagues=[...new Set(matches.filter(m=>m.date>=sigmaCairoDate263(0)).map(league))],dates=[...new Set(matches.map(m=>m.date).filter(d=>d>=sigmaCairoDate263(0)))].sort();
 $('#leagueFilter').innerHTML=`<option value="">${t.allLeagues}</option>`+leagues.map(x=>`<option>${x}</option>`).join('');
 $('#dateFilter').innerHTML=`<option value="">${t.allDates}</option><option value="today">${t.today}</option><option value="tomorrow">${t.tomorrow}</option><option value="after">${t.afterTomorrow}</option>`+dates.map(x=>`<option>${x}</option>`).join('');
 $('#typeFilter').innerHTML=`<option value="">${t.allTypes}</option><option value="win">${t.typeWin}</option><option value="goals">${t.typeGoals}</option><option value="btts">${t.typeBtts}</option><option value="corners">${t.typeCorners}</option><option value="strong">${t.typeStrong}</option>`;
}
async function load(){
 const today=sigmaCairoDate263(0);const prevDate263=window.__sigmaDateInit263?($('#dateFilter').value||''):null;
 let generatedAt='';
 const getJson=async(url)=>{try{const r=await fetch(url+'?v='+Date.now());if(!r.ok)return null;return await r.json();}catch(e){return null;}};
 const [predsData,ctxData,healthData]=await Promise.all([
  getJson('predictions.json'),getJson('data/ai_context.json'),getJson('data/health.json')
 ]);
 let rawMatches=predsData?(Array.isArray(predsData)?predsData:(predsData.matches||[])):null;
 if(predsData)generatedAt=predsData.generated_at||'';
 if(!rawMatches){const fallback=await getJson('data/matches.json');rawMatches=fallback?(Array.isArray(fallback)?fallback:(fallback.matches||[])):[];}
 const clean=window.SIGMA_UNIFIED_261&&typeof window.SIGMA_UNIFIED_261.sanitizeText==='function'?window.SIGMA_UNIFIED_261.sanitizeText:(x=>String(x??''));
 const toCardMatch=(m)=>{
  const p=m.probabilities||{};const rp=Array.isArray(m.probs)?m.probs:[];
  const num=(v,fb)=>{const x=Number(v!=null?v:fb);return Number.isFinite(x)?x:0;};
  const probs=[num(p.home,rp[0]),num(p.draw,rp[1]),num(p.away,rp[2])];
  return Object.assign({},m,{
   probs,
   over25:num(p.over_2_5,m.over25),
   btts:num(p.btts,m.btts),
   homeAr:m.homeAr||m.home||'',
   awayAr:m.awayAr||m.away||'',
   leagueAr:m.leagueAr||m.league||'',
   evidenceAr:clean(m.evidenceAr||''),
   evidenceEn:clean(m.evidenceEn||''),
   cornersProb:m.cornersProb!=null?Number(m.cornersProb):null
  });
 };
 if(window.SIGMA_UNIFIED_261&&typeof window.SIGMA_UNIFIED_261.build==='function'){
  matches=window.SIGMA_UNIFIED_261.build(predsData||rawMatches,ctxData,healthData).map(toCardMatch);
 }else{
  matches=rawMatches.filter(Boolean).map(toCardMatch);
  if(window.SIGMA_UNIFIED_261&&typeof window.SIGMA_UNIFIED_261.dedupeMatches==='function'){
   matches=window.SIGMA_UNIFIED_261.dedupeMatches(matches,healthData,ctxData);
  }
 }
 matches=matches.filter(m=>m&&m.date);
 matches.sort((a,b)=>(a.date+(a.time||'')).localeCompare(b.date+(b.time||'')));
 try{history=await(await fetch('data/history.json?v='+Date.now())).json()}
 catch(e){history=[]}
 if(!Array.isArray(history))history=history.matches||history.history||[];history=history.map(h=>({...h,home:h.home||h.team1||h.home_team||'',away:h.away||h.team2||h.away_team||'',actual:h.actual||(h.home_goals!=null&&h.away_goals!=null?h.home_goals+'-'+h.away_goals:'')}));
 fillFilters();
 const upcomingDates263=[...new Set(matches.map(m=>m.date).filter(d=>d>=today))].sort();const defaultDate263=matches.some(m=>m.date===today)?'today':(upcomingDates263[0]||'');$('#dateFilter').value=(prevDate263!==null&&[...$('#dateFilter').options].some(o=>o.value===prevDate263))?prevDate263:defaultDate263;window.__sigmaDateInit263=true;
 render();
 $('#updatedAt').textContent=generatedAt
  ?new Date(generatedAt).toLocaleString(lang==='ar'?'ar-EG':'en-GB'):'—';
 notifyNew();
}
function notifyNew(){
 if(!('Notification'in window)||Notification.permission!=='granted')return;
 const seen=JSON.parse(localStorage.getItem('sigma-seen')||'[]');
 const fresh=matches.filter(m=>m.date>=sigmaCairoDate263(0)&&!seen.includes(m.id)&&bestPick(m).p>=65);
 fresh.slice(0,3).forEach(m=>new Notification('Sigma',{body:`${name(m,'home')} × ${name(m,'away')}: ${bestPick(m).label} ${bestPick(m).p}%`}));
 localStorage.setItem('sigma-seen',JSON.stringify(matches.map(m=>m.id)));
}
$('#langBtn').onclick=()=>{lang=lang==='ar'?'en':'ar';localStorage.setItem('sigma-lang',lang);fillFilters();render();};
$('#themeBtn').onclick=()=>{document.body.classList.toggle('light');localStorage.setItem('sigma-theme',document.body.classList.contains('light')?'light':'dark');};
if(localStorage.getItem('sigma-theme')==='light')document.body.classList.add('light');
$('#notifyBtn').onclick=async()=>{if('Notification'in window){await Notification.requestPermission();notifyNew();}};
['search','leagueFilter','dateFilter','typeFilter','sortFilter'].forEach(id=>$('#'+id).addEventListener('input',render));
load();setInterval(load,5*60*1000);

/* BUILD262_DATE_CHIPS */
(function(){
  const byId = id => document.getElementById(id);
  const dayString = off => sigmaCairoDate263(off);
  function optionLabel(value){
    const df = byId('dateFilter');
    const option = df ? [...df.options].find(x => x.value === value) : null;
    return option ? option.textContent.trim() : value;
  }
  function updateStatus(){
    const df = byId('dateFilter');
    if(!df) return;
    document.querySelectorAll('.date-chip').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.value === df.value);
    });
    const vc = byId('visibleCount');
    if(vc && Array.isArray(matches)){
      const shown = document.querySelectorAll('#matches .match').length;
      const text = (lang === 'ar' ? 'عرض ' : 'Showing ') +
        shown + ' / ' + (window.__sigmaListTotal263!=null?window.__sigmaListTotal263:matches.filter(m=>m.date>=dayString(0)).length);
      if(vc.textContent !== text) vc.textContent = text;
    }
  }
  function buildDateChips(){
    const box = byId('dateChips');
    const df = byId('dateFilter');
    if(!box || !df || !Array.isArray(matches)) return;
    const counts = {};
    matches.filter(m=>m.date>=dayString(0)).forEach(m => { counts[m.date] = (counts[m.date] || 0) + 1; });
    const items = [
      ['', matches.filter(m=>m.date>=dayString(0)).length],
      ['today', counts[dayString(0)] || 0],
      ['tomorrow', counts[dayString(1)] || 0],
      ['after', counts[dayString(2)] || 0]
    ].filter((x, i) => i === 0 || x[1] > 0);
    Object.keys(counts).sort().filter(date => ![dayString(0),dayString(1),dayString(2)].includes(date)).forEach(date => items.push([date, counts[date]]));
    box.innerHTML = '';
    items.forEach(([value, count]) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'date-chip';
      btn.dataset.value = value;
      const dayMap = {today: dayString(0), tomorrow: dayString(1), after: dayString(2)};
      const iso = value ? (dayMap[value] || value) : '';
      const label = iso ? iso.slice(8,10) + '/' + iso.slice(5,7) : (lang === 'ar' ? 'الكل' : 'All');
      btn.textContent = label + ' · ' + count;
      btn.title = value ? optionLabel(value) : label;
      btn.onclick = () => {
        df.value = value;
        df.dispatchEvent(new Event('input', {bubbles:true}));
        updateStatus();
      };
      box.appendChild(btn);
    });
    updateStatus();
  }
  const originalFillFilters = fillFilters;
  fillFilters = function(){
    const keep263={};['leagueFilter','dateFilter','typeFilter'].forEach(id=>{const el=byId(id);if(el)keep263[id]=el.value;});
    originalFillFilters();
    ['leagueFilter','dateFilter','typeFilter'].forEach(id=>{const el=byId(id);if(el&&keep263[id]!==undefined&&[...el.options].some(o=>o.value===keep263[id]))el.value=keep263[id];});
    buildDateChips();
  };
  const reset = byId('resetFilters');
  if(reset){
    reset.onclick = () => {
      ['search','leagueFilter','dateFilter','typeFilter'].forEach(id => {
        const el = byId(id);
        if(el) el.value = '';
      });
      const dfReset263=byId('dateFilter');if(dfReset263){const up263=[...new Set(matches.map(m=>m.date).filter(d=>d>=dayString(0)))].sort();dfReset263.value=matches.some(m=>m.date===dayString(0))?'today':(up263[0]||'');}
    const sort = byId('sortFilter');
    if(sort) sort.value = 'time';
      render();
      updateStatus();
    };
  }
  const matchesBox263=byId('matches');if(matchesBox263)new MutationObserver(updateStatus).observe(matchesBox263,{childList:true});const dfObs263=byId('dateFilter');if(dfObs263)dfObs263.addEventListener('change',updateStatus);
})();
function sigmaCairoDate263(off){off=off||0;var base=new Date().toLocaleDateString('en-CA',{timeZone:'Africa/Cairo'});var a=base.split('-');var d=new Date(Date.UTC(+a[0],+a[1]-1,+a[2]+off));return d.toISOString().slice(0,10);}
