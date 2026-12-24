const $=s=>document.querySelector(s);
let lang=localStorage.getItem('sigma-lang')||'ar';
let matches=[],history=[],accuracyData=null,accuracyLoading=false,calibrationData=null,calibrationLoading=false;
const T={
 ar:{title:'سيجما',sub:'تحليل وتوقعات ذكية',golden:'الورقة الذهبية التلقائية',history:'سجل النتائج والتعلم الذاتي',search:'ابحث عن فريق...',allLeagues:'كل البطولات',allDates:'كل الأيام',matches:'ماتشات',strong:'اختيارات 65%+',goals:'متوسط فوق 2.5',accuracy:'دقة الفائز',noHistory:'لسه مفيش نتائج منتهية متسجلة للتعلم.',evidence:'الاستنتاج من الداتا والأخبار',cards:'بطاقات كل شيء',pick:'الاقتراح التلقائي',updated:'آخر تحديث',foot:'النسب تقديرية وليست ضماناً',correct:'صح',wrong:'غلط',yesterday:'أمس',today:'اليوم',tomorrow:'غداً',afterTomorrow:'بعد غداً',allTypes:'كل أنواع التوقع',typeWin:'فوز قوي',typeGoals:'أهداف',typeBtts:'BTTS',typeCorners:'ركنيات',typeStrong:'ثقة 65%+'},
 en:{title:'Sigma',sub:'Smart analysis & predictions',golden:'Automatic Golden Sheet',history:'Results & Self-Learning',search:'Search a team...',allLeagues:'All leagues',allDates:'All dates',matches:'Matches',strong:'65%+ picks',goals:'Avg Over 2.5',accuracy:'Winner accuracy',noHistory:'No finished results recorded for learning yet.',evidence:'Inference from data & news',cards:'Cards for everything',pick:'Automatic pick',updated:'Last update',foot:'Probabilities are estimates, not guarantees',correct:'Correct',wrong:'Wrong',yesterday:'Yesterday',today:'Today',tomorrow:'Tomorrow',afterTomorrow:'Day after',allTypes:'All prediction types',typeWin:'Strong win',typeGoals:'Goals',typeBtts:'BTTS',typeCorners:'Corners',typeStrong:'65%+ confidence'}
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
 const cornerBase={'8-10':55,'8-11':58,'9-11':62,'9-12':65,'10-12':68,'10-13':72}[m.corners]||60;
 const cardsBase=m.league.includes('CAF')?62:m.league.includes('Serie')?60:m.league.includes('La Liga')?58:m.league.includes('Ligue')?57:m.league.includes('Premier')?55:52;
 const H=name(m,'home'),A=name(m,'away');
 const L=lang==='ar';
 return [
  [L?'النتيجة':'Result',[[`${H} ${L?'يفوز':'win'}`,h],[L?'تعادل':'Draw',x],[`${A} ${L?'يفوز':'win'}`,a],['1X',h+x],['X2',x+a],[L?'بدون تعادل':'No draw',h+a]]],
  [L?'الأهداف':'Goals',[[L?'فوق 0.5':'Over 0.5',o05],[L?'فوق 1.5':'Over 1.5',o15],[L?'فوق 2.5':'Over 2.5',o],[L?'فوق 3.5':'Over 3.5',o35],[L?'تحت 2.5':'Under 2.5',100-o],[L?'تحت 3.5':'Under 3.5',100-o35]]],
  [L?'التسجيل':'Scoring',[['BTTS '+(L?'نعم':'Yes'),b],['BTTS '+(L?'لا':'No'),100-b],[`${H} ${L?'يسجل':'scores'}`,homeScore],[`${A} ${L?'يسجل':'scores'}`,awayScore],[`${L?'كلين شيت':'Clean sheet'} ${H}`,100-awayScore],[`${L?'كلين شيت':'Clean sheet'} ${A}`,100-homeScore]]],
  [L?'الشوطين والتوقيت':'Halves & timing',[[`${L?'أول هدف':'First goal'} ${H}`,clamp(homeScore/(homeScore+awayScore)*o05,5,85)],[`${L?'أول هدف':'First goal'} ${A}`,clamp(awayScore/(homeScore+awayScore)*o05,5,85)],[L?'تعادل الشوط الأول':'HT draw',htDraw],[`${L?'تقدم':'HT lead'} ${H}`,htHome],[`${L?'تقدم':'HT lead'} ${A}`,htAway],[L?'هدف في الشوطين':'Goal both halves',clamp(o15-18,5,90)],[L?'هدف قبل 30':'Goal before 30',clamp(18+o*.55,5,90)],[L?'هدف بعد 75':'Goal after 75',clamp(22+o*.5,5,90)]]],
  [L?'الركنيات':'Corners',[[L?'ركنيات فوق 8.5':'Corners O8.5',cornerBase],[L?'ركنيات فوق 9.5':'Corners O9.5',cornerBase-14],[L?'ركنيات فوق 10.5':'Corners O10.5',cornerBase-28],[L?'ركنيات تحت 9.5':'Corners U9.5',100-(cornerBase-14)],[`${H} ${L?'ركنيات أكثر':'more corners'}`,clamp(45+(h-a)*.35,22,78)]]],
  [L?'الكروت والسيناريو':'Cards & scenario',[[L?'كروت صفراء فوق 3.5':'Yellow cards O3.5',cardsBase],[L?'طرد':'Red card',m.league.includes('CAF')?12:10],[L?'ضربة جزاء':'Penalty',clamp(24+o*.1,24,32)],[`${L?'النتيجة':'Score'} ${m.score}`,clamp(18-o*.08,11,16)],[L?'تعادل 1-1':'Draw 1-1',clamp(6+x*.25,8,15)],[`${H} ${L?'بفارق هدفين+':'by 2+'}`,clamp(h*.45,2,70)],[`${A} ${L?'بفارق هدفين+':'by 2+'}`,clamp(a*.4,2,70)],[L?'ماتش متقارب':'Close match',clamp(100-h*.45-a*.4,20,90)]]]
 ];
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
 const cls=p>=65?'green':p>=50?'yellow':'red';
 return `<div class="bar-row"><span>${label}</span><div class="track"><div class="fill ${cls}" style="width:${p}%"></div></div><b>${p}%</b></div>`;
}
const escHtml=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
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
  const roleLabels={main:L?'الأساسي':'Main',safest:L?'الأأمن':'Safest',opportunity:L?'الفرصة':'Opportunity'};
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
 const strong=matches.filter(m=>bestPick(m).p>=65).length;
 const avgGoals=matches.length?Math.round(matches.reduce((s,m)=>s+m.over25,0)/matches.length):0;
 if(!accuracyData&&!accuracyLoading){accuracyLoading=true;fetch('data/sigma_accuracy.json?v='+Date.now()).then(r=>r.ok?r.json():null).then(d=>{accuracyData=d;render();}).catch(()=>{});}
ensureCalibration();
 const legacy=accuracyData&&accuracyData.legacy_prediction_log;
const winAcc=accuracyData&&accuracyData.archive&&accuracyData.archive.by_kind&&accuracyData.archive.by_kind.win;
const acc=legacy&&legacy.n?Math.round(legacy.rate*100)+'%':'—';
const accLabel=legacy&&legacy.n?t.accuracy+' '+legacy.hits+'/'+legacy.n+(winAcc&&winAcc.n?' · '+(lang==='ar'?'\u062d\u062f\u064a\u062b ':'recent ')+winAcc.hits+'/'+winAcc.n:''):t.accuracy;
 $('#stats').innerHTML=[[matches.length,t.matches],[strong,t.strong],[avgGoals+'%',t.goals],[acc,accLabel]]
  .map(([v,l])=>`<div class="stat"><b>${v}</b><span>${l}</span></div>`).join('');
const bkAcc=accuracyData&&accuracyData.archive&&accuracyData.archive.by_kind;
let accBox=document.getElementById('accBreakdown');
if(!accBox){accBox=document.createElement('div');accBox.id='accBreakdown';const statsEl=$('#stats');if(statsEl&&statsEl.after)statsEl.after(accBox);}
if(bkAcc){
const accOrder=['goals','btts','win','dc','corners','cards','handicap','team_goals','parity'];
const accLabels={goals:lang==='ar'?'أكثر/أقل أهداف':'Over/Under goals',btts:lang==='ar'?'كلا الفريقين يسجلا':'BTTS',win:lang==='ar'?'الفائز':'Winner',dc:lang==='ar'?'فرصة مزدوجة':'Double chance',corners:lang==='ar'?'ركنيات':'Corners',cards:lang==='ar'?'كروت':'Cards',handicap:lang==='ar'?'هانديكاب':'Handicap',team_goals:lang==='ar'?'أهداف فريق':'Team goals',parity:lang==='ar'?'زوجي/فردي':'Odd/Even'};
let thAcc=0,tnAcc=0;Object.values(bkAcc).forEach(v=>{thAcc+=v.hits||0;tnAcc+=v.n||0;});
const chipsAcc=accOrder.filter(k=>bkAcc[k]&&bkAcc[k].n).map(k=>{const v=bkAcc[k];const pct=Math.round((v.rate||0)*100);const col=pct>=65?'#7CFC9A':pct>=50?'#FFD166':'#FF8A8A';const smallTag=v.n<30?' · '+(lang==='ar'?'عينة صغيرة':'small sample'):'';const extra=k==='win'&&legacy&&legacy.n?'<small style="display:block;opacity:.65">'+(lang==='ar'?'أقدم ':'legacy ')+Math.round(legacy.rate*100)+'% '+legacy.hits+'/'+legacy.n+'</small>':'';return '<div style="background:rgba(255,255,255,.05);border-radius:12px;padding:10px 4px;text-align:center"><b style="display:block;font-size:20px;color:'+col+'">'+pct+'%</b><span style="display:block;font-size:12px;line-height:1.5">'+accLabels[k]+'</span><small style="opacity:.65">n='+v.n+' · '+v.hits+'/'+v.n+smallTag+'</small>'+extra+'</div>';}).join('');
const mainAcc=accuracyData.archive.main&&accuracyData.archive.main.main;
const mainLine=mainAcc&&mainAcc.n?'<div style="font-size:12px;opacity:.75;margin-top:4px">'+(lang==='ar'?'التوقع الرئيسي ':'Main pick ')+Math.round(mainAcc.rate*100)+'% '+mainAcc.hits+'/'+mainAcc.n+' (n='+mainAcc.n+(mainAcc.n<30?(lang==='ar'?' · عينة صغيرة':' · small sample'):'')+')</div>':'';
const totalSmall=tnAcc&&tnAcc<30?' · '+(lang==='ar'?'عينة صغيرة':'small sample'):'';
accBox.innerHTML='<div style="background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:12px;margin:10px 0"><div style="display:flex;justify-content:space-between;align-items:center"><b>🎯 '+(lang==='ar'?'دقة التوقعات إجمالي':'Prediction accuracy total')+'</b><b style="font-size:20px">'+(tnAcc?Math.round(thAcc/tnAcc*100):0)+'% <small style="font-size:12px;opacity:.65">'+thAcc+'/'+tnAcc+' (n='+tnAcc+totalSmall+')</small></b></div>'+mainLine+'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px">'+chipsAcc+'</div></div>';
}else{accBox.innerHTML='';}

 renderCalibration();
 const goldenDay=off=>{const d=new Date();d.setDate(d.getDate()+off);return d.toLocaleDateString('en-CA');};
 const goldenToday=goldenDay(0),goldenLimit=goldenDay(2);
 let goldenPool=matches.filter(m=>m.date>=goldenToday&&m.date<=goldenLimit);
 if(goldenPool.length<3)goldenPool=matches.filter(m=>m.date>=goldenToday);
 const goldenKind=p=>p.label.includes('BTTS')?'btts':p.label.includes('2.5')?'goals':'win';
 let goldenCand=goldenPool.map(m=>({m,p:bestPick(m)})).filter(x=>x.p.p>=65)
   .sort((a,b)=>b.p.p-a.p.p||a.m.date.localeCompare(b.m.date));
 if(goldenCand.length<3){
   goldenCand=goldenPool.map(m=>({m,p:bestPick(m)})).filter(x=>x.p.p>=60)
     .sort((a,b)=>b.p.p-a.p.p||a.m.date.localeCompare(b.m.date));
 }
 const golden=[],goldenLeagueCount={},goldenKindCount={};
 for(const x of goldenCand){
   const lg=x.m.league||'',kd=goldenKind(x.p);
   if((goldenLeagueCount[lg]||0)>=2||(goldenKindCount[kd]||0)>=3)continue;
   golden.push(x);
   goldenLeagueCount[lg]=(goldenLeagueCount[lg]||0)+1;
   goldenKindCount[kd]=(goldenKindCount[kd]||0)+1;
   if(golden.length>=6)break;
 }
 if(golden.length<3){
   for(const x of goldenCand){
     if(!golden.includes(x))golden.push(x);
     if(golden.length>=Math.min(3,goldenCand.length))break;
   }
 }
 const goldenCombined=golden.slice(0,3).reduce((s,x)=>s*x.p.p/100,1);
 const goldenReason=(m,p)=>{
   const L=lang==='ar';
   const ev=(L?(m.evidenceAr||''):(m.evidenceEn||m.evidenceAr||'')).trim();
   if(p.label.includes('BTTS')){
     const no=p.label.includes('No')||p.label.includes('لا');
     return L?(no?'النموذج شايف فرصة فريق على الأقل يخرج من غير تسجيل أعلى':'النموذج شايف الفريقين عندهم فرصة تسجيل قوية')
              :(no?'Model sees a stronger chance at least one team blanks':'Model sees both teams with a strong scoring chance');
   }
   if(p.label.includes('2.5')){
     const under=p.label.includes('Under')||p.label.includes('تحت');
     return L?(under?'إيقاع الأهداف المتوقع منخفض مقارنة بخط 2.5':'إيقاع الأهداف المتوقع أعلى من خط 2.5')
              :(under?'Expected goal pace is below the 2.5 line':'Expected goal pace is above the 2.5 line');
   }
   return ev?ev.slice(0,140):(L?'النموذج مرجح الطرف ده في نتيجة الماتش':'Model favors this side in the match result');
 };
 const goldenRisk=p=>lang==='ar'?(p>=75?'مخاطرة أقل':p>=68?'مخاطرة متوسطة':'مخاطرة أعلى'):(p>=75?'Lower risk':p>=68?'Medium risk':'Higher risk');
 $('#golden').innerHTML=((golden.length
   ? '<div class="gold-card" style="grid-column:1/-1"><div><b>'+(lang==='ar'?'ورقة ذهبية: أقوى 3 اختيارات في الجولة القادمة':'Golden sheet: top 3 picks in the next round')+'</b></div><div>'+(lang==='ar'?'احتمال نجاح الثلاثة معًا حسب النموذج':'Combined model chance for all three')+': <b>'+(goldenCombined*100).toFixed(1)+'%</b></div><div><small>'+(lang==='ar'?'اختيارات متنوعة حسب الدوري ونوع السوق، والنسب تقديرات مش ضمان':'Diversified by league and market; probabilities are estimates, not guarantees')+'</small></div></div>'
   : '')
   + golden.map(({m,p})=>'<div class="gold-card"><div><b>'+escHtml(name(m,'home'))+' × '+escHtml(name(m,'away'))+'</b></div>'
      +'<div><small>'+escHtml(m.date)+' '+escHtml(m.time||'')+' · '+escHtml(league(m))+'</small></div>'
      +'<div>'+escHtml(p.label)+'</div><b>'+p.p+'%</b>'
      +'<div><small>'+escHtml(goldenReason(m,p))+'</small></div>'
      +'<div><small>'+escHtml(goldenRisk(p.p))+'</small></div></div>').join('')
 ) || '<div class="gold-card">'+(lang==='ar'?'لا توجد اختيارات ذهبية قوية في الجولة القادمة':'No strong golden picks in the next the next round')+'</div>';
 const rawQ=$('#search').value.trim(),q=rawQ.toLowerCase(),lf=$('#leagueFilter').value,df=$('#dateFilter').value,sf=$('#sortFilter').value,tf=$('#typeFilter').value;
 const dayStr=off=>{const d=new Date();d.setDate(d.getDate()+off);return d.toLocaleDateString('en-CA');};
 const dateOk=m=>!df||(df==='yesterday'&&m.date===dayStr(-1))||(df==='today'&&m.date===dayStr(0))||(df==='tomorrow'&&m.date===dayStr(1))||(df==='after'&&m.date===dayStr(2))||m.date===df;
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
 $('#matches').innerHTML=list.map(m=>{
  const p=bestPick(m);
  const badge=idApi&&typeof idApi.matchIdentityBadge==='function'?idApi.matchIdentityBadge(m):'';
  const groups=poissonCards(m).map(([g,cards])=>`<div class="group-title">${g}</div><div class="cards">${cards.map(([label,v])=>`<div class="mini ${v>=65?'hot':v>=50?'mid':''}"><span>${label}</span><b>${clamp(v,1,99)}%</b><div class="track"><div class="fill ${v>=65?'green':v>=50?'yellow':''}" style="width:${clamp(v,1,99)}%"></div></div></div>`).join('')}</div>`).join('');
  return `<article class="match">
   <div class="match-head"><span>${escHtml(league(m))}${badge?' · '+escHtml(badge):''}</span><span>${escHtml(m.date)} ${escHtml(m.time||'')}</span></div>
   <div class="teams"><b>${name(m,'home')}</b><span class="vs">×</span><b>${name(m,'away')}</b></div>
   <div class="pick"><span>${t.pick}: ${p.label}</span><span>${p.p}%</span></div>
   <div class="bars">${bar(name(m,'home'),m.probs[0])}${bar(lang==='ar'?'تعادل':'Draw',m.probs[1])}${bar(name(m,'away'),m.probs[2])}${bar(lang==='ar'?'فوق 2.5':'Over 2.5',m.over25)}${bar('BTTS',m.btts)}</div>
   <div class="evidence"><b>${t.evidence}:</b> ${lang==='ar'?(m.evidenceAr||''): (m.evidenceEn||m.evidenceAr||'')}</div>
   <details><summary>${t.cards}</summary>${groups}</details>
  </article>`;
 }).join('')||`<div class="empty">—</div>`;
 $('#history').innerHTML=history.length?history.slice(-20).reverse().map(h=>`<div class="history-row"><span>${h.home} × ${h.away}</span><span>${h.actual||''}</span><b>${h.correct===undefined?'':h.correct?t.correct:t.wrong}</b></div>`).join(''):`<div class="empty">${t.noHistory}</div>`;
}
function fillFilters(){
 const t=T[lang];
 const leagues=[...new Set(matches.map(league))],dates=[...new Set(matches.map(m=>m.date))].sort();
 $('#leagueFilter').innerHTML=`<option value="">${t.allLeagues}</option>`+leagues.map(x=>`<option>${x}</option>`).join('');
 $('#dateFilter').innerHTML=`<option value="">${t.allDates}</option><option value="today">${t.today}</option><option value="tomorrow">${t.tomorrow}</option><option value="after">${t.afterTomorrow}</option>`+dates.map(x=>`<option>${x}</option>`).join('');
 $('#typeFilter').innerHTML=`<option value="">${t.allTypes}</option><option value="win">${t.typeWin}</option><option value="goals">${t.typeGoals}</option><option value="btts">${t.typeBtts}</option><option value="corners">${t.typeCorners}</option><option value="strong">${t.typeStrong}</option>`;
}
async function load(){
 const today=new Date().toLocaleDateString('en-CA');
 let generatedAt='';
 try{
  const r=await fetch('predictions.json?v='+Date.now());if(!r.ok)throw 0;
  const data=await r.json();
  matches=Array.isArray(data)?data:(data.matches||[]);
  generatedAt=data.generated_at||'';
 }catch(e){
  const r=await fetch('data/matches.json?v='+Date.now());
  const data=await r.json().catch(()=>[]);
  matches=Array.isArray(data)?data:(data.matches||[]);
 }
 matches=matches.filter(m=>m&&m.date>=today)
  .sort((a,b)=>(a.date+(a.time||'')).localeCompare(b.date+(b.time||'')));
 try{history=await(await fetch('data/history.json?v='+Date.now())).json()}
 catch(e){history=[]}
 if(!Array.isArray(history))history=history.matches||history.history||[];history=history.map(h=>({...h,home:h.home||h.team1||h.home_team||'',away:h.away||h.team2||h.away_team||'',actual:h.actual||(h.home_goals!=null&&h.away_goals!=null?h.home_goals+'-'+h.away_goals:'')}));
 fillFilters();
 $('#dateFilter').value=matches.some(m=>m.date===today)?'today':'';
 render();
 $('#updatedAt').textContent=generatedAt
  ?new Date(generatedAt).toLocaleString(lang==='ar'?'ar-EG':'en-GB'):'—';
 notifyNew();
}
function notifyNew(){
 if(!('Notification'in window)||Notification.permission!=='granted')return;
 const seen=JSON.parse(localStorage.getItem('sigma-seen')||'[]');
 const fresh=matches.filter(m=>!seen.includes(m.id)&&bestPick(m).p>=65);
 fresh.slice(0,3).forEach(m=>new Notification('Sigma',{body:`${name(m,'home')} × ${name(m,'away')}: ${bestPick(m).label} ${bestPick(m).p}%`}));
 localStorage.setItem('sigma-seen',JSON.stringify(matches.map(m=>m.id)));
}
$('#langBtn').onclick=()=>{lang=lang==='ar'?'en':'ar';localStorage.setItem('sigma-lang',lang);fillFilters();render();};
$('#themeBtn').onclick=()=>{document.body.classList.toggle('light');localStorage.setItem('sigma-theme',document.body.classList.contains('light')?'light':'dark');};
if(localStorage.getItem('sigma-theme')==='light')document.body.classList.add('light');
$('#notifyBtn').onclick=async()=>{if('Notification'in window){await Notification.requestPermission();notifyNew();}};
['search','leagueFilter','dateFilter','typeFilter','sortFilter'].forEach(id=>$('#'+id).addEventListener('input',render));
load();setInterval(load,5*60*1000);

/* BUILD261_DATE_CHIPS */
(function(){
  const byId = id => document.getElementById(id);
  const dayString = off => {
    const d = new Date();
    d.setDate(d.getDate() + off);
    return d.toLocaleDateString('en-CA');
  };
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
        shown + ' / ' + matches.length;
      if(vc.textContent !== text) vc.textContent = text;
    }
  }
  function buildDateChips(){
    const box = byId('dateChips');
    const df = byId('dateFilter');
    if(!box || !df || !Array.isArray(matches)) return;
    const counts = {};
    matches.forEach(m => { counts[m.date] = (counts[m.date] || 0) + 1; });
    const items = [
      ['', matches.length],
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
      const label = ['', 'today', 'tomorrow', 'after'].includes(value)
        ? optionLabel(value)
        : new Date(value + 'T12:00:00').toLocaleDateString(
            lang === 'ar' ? 'ar-EG' : 'en-GB',
            {day:'numeric', month:'short'});
      btn.textContent = label + ' · ' + count;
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
    originalFillFilters();
    buildDateChips();
  };
  const reset = byId('resetFilters');
  if(reset){
    reset.onclick = () => {
      ['search','leagueFilter','dateFilter','typeFilter'].forEach(id => {
        const el = byId(id);
        if(el) el.value = '';
      });
      const sort = byId('sortFilter');
      if(sort) sort.value = 'time';
      render();
      updateStatus();
    };
  }
  new MutationObserver(updateStatus).observe(
    document.body, {childList:true, subtree:true});
})();

