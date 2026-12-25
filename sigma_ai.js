(function(){
  "use strict";
  const cfg = window.SIGMA_AI_CONFIG || {};
const sigma240Time=v=>{const m=String(v||"").match(/\d{4}-\d\d-\d\d(?:[ T]\d\d:\d\d)?/);return m?Date.parse(m[0].replace(" ","T")):NaN;};
const sigma240Eligible=(p,hours)=>{const t=sigma240Time(p.kickoff_iso||p.kickoff);const pr=Number(p.probability);const now=Date.now();return Number.isFinite(t)&&t>=now-3*3600e3&&t<=now+hours*3600e3&&pr>=65&&pr<=90;};
const sigma240Context=c=>{const now=Date.now();const matches=(c.matches||[]).filter(m=>{const t=sigma240Time(m.kickoff_iso||m.kickoff);return Number.isFinite(t)&&t>=now-3*3600e3&&t<=now+30*86400e3;}).sort((a,b)=>sigma240Time(a.kickoff_iso||a.kickoff)-sigma240Time(b.kickoff_iso||b.kickoff)).slice(0,160).map(m=>({...m,max_probability:Number(m.max_probability)>90?null:m.max_probability,probability_saturated:Number(m.max_probability)>90}));const strong=(c.strong_picks||[]).filter(x=>sigma240Eligible(x,168)).slice(0,20);const goldenPicks=((c.golden||{}).picks||[]).filter(x=>sigma240Eligible(x,72)).slice(0,10);return {...c,matches,strong_picks:strong,golden:{...(c.golden||{}),picks:goldenPicks,status:goldenPicks.length?"eligible":"no_eligible"},quality240:{generated_at:c.generated_at||null,upcoming_matches:matches.length,strong_eligible:strong.length,golden_eligible:goldenPicks.length,guard:"BUILD262"}};};

  const state = {health:null, context:null, safeContext:null, model:null, value:null, agents:null, predictions:null};
  const $ = (s,r=document)=>r.querySelector(s);
  const esc = s => String(s ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  async function loadJson(path){ try{ const r=await fetch(path+"?v=262",{cache:"no-cache"}); if(!r.ok) return null; return await r.json(); }catch(e){ return null; } }
  const RAW_NOTE_262 = "النسب المعروضة احتمالات نموذج خام فقط وليست توصيات — مفيش أودز حقيقية.";
  function cleanText(text){
    const api=window.SIGMA_UNIFIED_261;
    return api&&typeof api.sanitizeText==="function"?api.sanitizeText(text):String(text==null?"":text);
  }
  function ensureAbstain262(text){
    const t=cleanText(text);
    if(/^\s*ABSTAIN \/ NO SAFE BET/.test(t)){
      return t.indexOf(RAW_NOTE_262)>=0?t:t.replace(/^\s*ABSTAIN \/ NO SAFE BET\s*/,'ABSTAIN / NO SAFE BET\n'+RAW_NOTE_262+'\n\n');
    }
    return 'ABSTAIN / NO SAFE BET\n'+RAW_NOTE_262+'\n\n'+t;
  }
  function sanitizeDeep(v){
    if(typeof v==="string") return cleanText(v);
    if(Array.isArray(v)) return v.map(sanitizeDeep);
    if(v&&typeof v==="object"){
      const out={};
      Object.keys(v).forEach(k=>{
        const nk=k==="fair_odds"?"model_fair_equivalent":(k==="safest_label"?"highest_model_label":k);
        out[nk]=sanitizeDeep(v[k]);
      });
      return out;
    }
    return v;
  }
  async function loadState(){
    const loaded = await Promise.all([
      loadJson("data/health.json"), loadJson("data/ai_context.json"), loadJson("data/model_lab.json"),
      loadJson("data/value.json"), loadJson("data/sigma_agents.json"), loadJson("predictions.json")
    ]);
    state.health=loaded[0]||{};
    const rawCtx=loaded[1]||{};
    state.model=sanitizeDeep(loaded[2]||{});
    state.value={status:"no_odds",value_status:"no_odds"};
    state.agents=sanitizeDeep(loaded[4]||{});
    state.predictions=loaded[5];
    const api=window.SIGMA_UNIFIED_261;
    const safeCtx=(api&&typeof api.sanitizeContext==="function")?api.sanitizeContext(rawCtx,state.predictions,state.health):rawCtx;
    state.safeContext=safeCtx;
    state.context=sigma240Context(safeCtx);
    if(state.health&&((state.context.strong_picks||[]).length===0||state.health.value_status==="no_odds")){
      state.health.status="degraded";
      state.health.prediction_status="ABSTAIN";
    }
    renderHealth();
  }
  function renderHealth(){
    if($("#sigma-health-bar")) return;
    const bar=document.createElement("div"); bar.id="sigma-health-bar";
    const h=state.health||{};
    const status=h.status||"unknown";
    const updated=h.generated_at_cairo||h.generated_at||"غير معروف";
    const locked=h.locked_settled ?? "غير معروف";
    bar.innerHTML=`<b>Σ BUILD262</b> · البيانات: <b class="${status!=="ok"?"sigma-degraded":""}">${esc(status)}</b> · آخر فحص: ${esc(updated)} · Locked settled: ${esc(locked)} · 🧠 Mahmoud Emad`;
    document.body.prepend(bar);
  }
  function addMsg(text,who="bot"){
    const log=$("#sigma-ai-log"); if(!log) return;
    const div=document.createElement("div"); div.className="sigma-msg "+who; div.textContent=who==="me"?text:ensureAbstain262(text);
    log.appendChild(div); log.scrollTop=log.scrollHeight;
    try{
      const hist=JSON.parse(localStorage.getItem("sigma_ai_history")||"[]");
      hist.push({who,text,at:new Date().toISOString()});
      localStorage.setItem("sigma_ai_history",JSON.stringify(hist.slice(-30)));
    }catch(e){}
  }
  function localAnswer(q){
    const s=q.toLowerCase();
    const h=state.health||{}, c=state.context||{}, m=state.model||{}, v=state.value||{}, a=state.agents||{};
    if(/رهان\s*آمن|مضمون|هل\s*توجد\s*توصية|توصية\s*حالية/.test(s)){
      return "ABSTAIN / NO SAFE BET\nلا توجد توصية مؤكدة: locked_settled=0 ولا توجد أودز حقيقية.";
    }
    if(/صح|مصدر|تحديث|health|degraded/.test(s)){
      return `حالة البيانات: ${h.status||"غير معروفة"}\nآخر فحص: ${h.generated_at_cairo||h.generated_at||"غير معروف"}\nماتشات مكتشفة: ${h.matches_detected ?? "غير معروف"}\nLocked settled: ${h.locked_settled ?? "غير معروف"}\nتحذيرات: ${(h.warnings||[]).join("، ")||"لا يوجد تحذير مسجل"}`;
    }
    if(/ذهب|golden|48/.test(s)){
      const g=c.golden||{};g.picks=(g.picks||[]).filter(x=>sigma240Eligible(x,72));
      if(!g.picks || !g.picks.length) return "ABSTAIN / NO SAFE BET. الورقة الذهبية: لا توجد احتمالات مؤهلة داخل الجولة القادمة فعليًا حسب آخر فحص، ومش هخترع ورقة.";
      return "الورقة الذهبية — احتمالات نموذج خام فقط — داخل الجولة القادمة فعليًا:\n"+g.picks.map((p,i)=>`${i+1}) ${p.match} — ${p.market||"اختيار"} ${p.probability}%`).join("\n")+`\nاحتمال نجاحهم معًا: ${g.combined_probability}%\nده احتمال نموذج، مش توصية مؤكدة من غير أودز.`;
    }
    if(/دق|معاير|brier|نموذج|model/.test(s)){
      if(m.status!=="ok") return `مختبر النموذج: ${m.status||"غير جاهز"}. ${m.reason||"محتاج بيانات تاريخية بصيغة مفهومة."} ومش هعرض دقة وهمية.`;
      const n=Number(m.evaluated_matches??m.history_rows??0);
      const sm=n>0&&n<30?" • عينة صغيرة":"";
      return `Walk-forward حقيقي على ${m.evaluated_matches} ماتش:\nBrier: ${m.metrics.brier}\nLog Loss: ${m.metrics.log_loss}\nRPS: ${m.metrics.rps}\nAccuracy الفائز: ${m.metrics.accuracy}% (n=${n}${sm})\nBaseline Brier: ${m.baseline.brier}\nالحكم: ${m.verdict}`;
    }
    if(/تقييم|قيم|أودز|odds|clv|edge/.test(s)){
      return "طبقة تقييم السوق نموذجية فقط: لا توجد أودز حقيقية مسجلة لحد دلوقتي. من غير أودز حقيقية مفيش تقييم سوق أو عائد، ومش هخترع أسعار. القرار ABSTAIN / NO SAFE BET.";
    }
    if(/وكيل|وكلاء|مجلس|agents/.test(s)){
      const list=a.agents||[];
      return list.length ? "مجلس وكلاء سيجما:\n"+list.map(x=>`• ${x.name}: ${x.status} — ${x.note}`).join("\n") : "الوكلاء لسه ما طلعوش تقرير في آخر فحص.";
    }
    if(/أقوى|اقوى|65|اختيار/.test(s)){
      const picks=(c.strong_picks||[]).filter(x=>sigma240Eligible(x,168)).slice(0,8);
      if(!picks.length) return "ABSTAIN / NO SAFE BET: لا توجد احتمالات خام مؤهلة في سياق آخر فحص.";
      return "أعلى الاحتمالات الخام المؤهلة (مش توصية):\n"+picks.map((p,i)=>`${i+1}) ${p.match} — ${p.market||"اختيار"} ${p.probability}%`).join("\n");
    }
    const unifiedApi = window.SIGMA_UNIFIED_261;
    const pool = (unifiedApi && typeof unifiedApi.build === "function")
      ? unifiedApi.build(state.predictions, state.context, state.health).map(x => ({
          match: x.match,
          home: x.home || "",
          away: x.away || "",
          homeAr: x.homeAr || "",
          awayAr: x.awayAr || "",
          league: x.leagueAr || x.league || "",
          leagueAr: x.leagueAr || "",
          kickoff: (x.date || "") + (x.time ? " " + x.time : ""),
          max_probability: x.confidence != null ? x.confidence : null,
          market: x.corners ? x.corners + (x.cornersProb != null ? " " + x.cornersProb + "%" : "") : "ABSTAIN",
          decision: unifiedApi.safeDecision(x.decision, state.health, state.context)
        }))
      : (Array.isArray(state.predictions) ? state.predictions : ((state.predictions && state.predictions.matches) || [])).map(x => ({
          match: x.match || ((x.home || "") + " × " + (x.away || "")),
          home: x.home || "",
          away: x.away || "",
          homeAr: x.homeAr || "",
          awayAr: x.awayAr || "",
          league: x.league || x.leagueAr || "",
          leagueAr: x.leagueAr || "",
          kickoff: (x.date || "") + (x.time ? " " + x.time : ""),
          max_probability: x.confidence != null ? x.confidence : null,
          market: x.corners ? x.corners + (x.cornersProb != null ? " " + x.cornersProb + "%" : "") : "ABSTAIN",
          decision: "ABSTAIN"
        }));
    const idApi = window.SIGMA_IDENTITY_261;
    const found = pool.filter(x => {
      if (idApi && typeof idApi.matchesQuery === "function") return idApi.matchesQuery(q, x);
      const hay = String((x.match || "") + " " + (x.home || "") + " " + (x.away || "") + " " + (x.league || "")).toLowerCase();
      return hay.includes(s);
    }).slice(0, 5);
    if(found.length) return found.map(x => {
      const badge = idApi && typeof idApi.matchIdentityBadge === "function" ? idApi.matchIdentityBadge(x) : "";
      const dec = (unifiedApi && typeof unifiedApi.safeDecision === "function") ? unifiedApi.safeDecision(x.decision, state.health, state.context) : "ABSTAIN";
      return `${x.match}${badge ? " [" + badge + "]" : ""}\nالموعد: ${x.kickoff||"غير معروف"}\nأقوى احتمال مسجل: ${x.max_probability ?? "غير معروف"}%\nالسوق: ${x.market||"غير محدد"}\nالقرار: ${dec} / NO SAFE BET`;
    }).join("\n\n");
    return null;
  }
  let sigmaAskBusy261=false;async function ask(q){if(sigmaAskBusy261)return;sigmaAskBusy261=true;try{return await askInner261(q);}finally{sigmaAskBusy261=false;}}async function askInner261(q){
    if(!q.trim()) return;
    addMsg(q,"me");if(/(رهان\s*آمن|مضمون|\bvalue\b|\bedge\b|\bclv\b|هل\s*توجد\s*توصية|توصية\s*حالية)/i.test(q)){addMsg("ABSTAIN / NO SAFE BET\nلا توجد توصية مؤكدة: locked_settled=0 ولا توجد أودز حقيقية.\nSigma local BUILD262");return;}await loadState();
    const local=localAnswer(q);
    if(local){ addMsg(local+"\n\n— Sigma local BUILD262"); return; }
    if(!cfg.endpoint){ addMsg("العقل المحلي شغال، لكن AI Gateway لسه مش مربوط."); return; }
    addMsg("بفكر وبراجع بيانات سيجما…");
    const visible=(document.body.innerText||"").slice(0,6000);
    try{
      const safeCtx = state.safeContext || ((window.SIGMA_UNIFIED_261 && typeof window.SIGMA_UNIFIED_261.sanitizeContext === "function")
        ? window.SIGMA_UNIFIED_261.sanitizeContext(state.context, state.predictions, state.health)
        : state.context);
      const safeHealth={build:(state.health&&state.health.build)||"BUILD262",status:(state.health&&state.health.status)||"degraded",prediction_status:"model_only",value_status:"no_odds",locked_settled:Number((state.health&&state.health.locked_settled)||0),source_status:(state.health&&state.health.source_status)||"unknown"};
      const safeValue={status:"no_odds",value_status:"no_odds"};
      const safeModel=sanitizeDeep(state.model||{});
      const safeAgents=sanitizeDeep(state.agents||{});
      const safeVisible=cleanText((document.body.innerText||"").slice(0,6000));
      const ctrl261=new AbortController();setTimeout(()=>ctrl261.abort(),15000);const r=await fetch(cfg.endpoint,{signal:ctrl261.signal,method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
        message:q,
        context:{health:safeHealth,ai_context:safeCtx,model_lab:safeModel,value:safeValue,agents:safeAgents,visible_text:safeVisible}
      })});
      const data=await r.json().catch(()=>({}));
      const log=$("#sigma-ai-log"); if(log && log.lastChild) log.lastChild.remove();
      if(!r.ok) throw new Error(data.error||("HTTP "+r.status));
      addMsg((data.answer||"ABSTAIN")+"\n\n— "+(data.provider||"gateway")+" · "+(data.build||"BUILD262"));
    }catch(e){
      const log=$("#sigma-ai-log"); if(log && log.lastChild && log.lastChild.textContent.includes("بفكر")) log.lastChild.remove();
      addMsg("مزود AI الخارجي مش متاح أو لسه ما اتفعلش بمفتاح على السيرفر. العقل المحلي لسيجما شغال: اسألني عن الصحة، الذهبية، المعايرة، تقييم السوق، الوكلاء، أو أقوى الاختيارات.\nتفاصيل للأدمن: "+e.message);
    }
  }
  function buildUI(){
    if($("#sigma-ai-btn")||$("#sigma-ai-panel")) return;
    const btn=document.createElement("button"); btn.id="sigma-ai-btn"; btn.textContent="Σ اسأل سيجما";
    const panel=document.createElement("section"); panel.id="sigma-ai-panel";
    panel.innerHTML=`
      <div class="sigma-ai-head"><div><b>Σ عقل سيجما</b><small>بيانات حقيقية · ABSTAIN عند الضعف · 🧠 Mahmoud Emad</small></div><button id="sigma-ai-close">×</button></div>
      <div id="sigma-ai-log"></div>
      <div class="sigma-quick">
        <button>حالة البيانات؟</button><button>الورقة الذهبية؟</button><button>أقوى الاختيارات؟</button>
        <button>المعايرة والنموذج؟</button><button>تقييم السوق؟</button><button>الوكلاء بيقولوا إيه؟</button>
      </div>
      <form class="sigma-ai-form"><button type="button" id="sigma-ai-mic" title="صوت">🎙</button><input id="sigma-ai-input" placeholder="اسأل عن ماتش أو اختيار أو مخاطرة…" autocomplete="off"><button>إرسال</button></form>`;
    document.body.append(btn,panel);
    btn.onclick=()=>{panel.classList.add("open");document.body.classList.add("sigma-panel-open"); if(!$("#sigma-ai-log").children.length) addMsg("أنا عقل سيجما. هجاوب من بيانات البرنامج الحقيقية، ولو الدليل ضعيف هقول ABSTAIN بدل ما أبيع لك وهم.");};
    $("#sigma-ai-close").onclick=()=>{panel.classList.remove("open");document.body.classList.remove("sigma-panel-open");};
    panel.querySelectorAll(".sigma-quick button").forEach(b=>b.onclick=()=>ask(b.textContent));
    panel.querySelector("form").onsubmit=e=>{e.preventDefault(); const input=$("#sigma-ai-input"); const q=input.value; input.value=""; ask(q);};
    const mic=$("#sigma-ai-mic");
    mic.onclick=()=>{
      const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
      if(!SR){addMsg("التعرف الصوتي مش مدعوم في المتصفح ده.");return;}
      const rec=new SR(); rec.lang="ar-EG"; rec.interimResults=false;
      rec.onresult=e=>{ $("#sigma-ai-input").value=e.results[0][0].transcript; };
      rec.onerror=()=>addMsg("ما قدرتش أسمع الصوت، اكتب السؤال.");
      rec.start();
    };
  }
  function truthGuard(){
    document.querySelectorAll("*").forEach(el=>{
      if(el.children.length>4) return;
      const t=(el.innerText||"").trim();
      if(!/اقتراح تلقائي|اختيار تلقائي|أعلى احتمال خام/.test(t)) return;
      const nums=[...t.matchAll(/(\d+(?:\.\d+)?)\s*%/g)].map(x=>parseFloat(x[1]));
      if(nums.length && Math.max(...nums)<60 && !el.querySelector(".sigma-abstain-badge")){
        el.classList.add("sigma-abstain");
        const badge=document.createElement("span"); badge.className="sigma-abstain-badge";
        badge.textContent="ABSTAIN · لا اختيار واضح"; el.appendChild(badge);
      }
    });
  }
  const sigmaInit246=async()=>{buildUI();await loadState();truthGuard();new MutationObserver(()=>truthGuard()).observe(document.body,{childList:true,subtree:true});};if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",sigmaInit246);else sigmaInit246();
})();


/* BUILD262_ASK_VISIBILITY */
(function () {
  function findPanel() {
    var panel = document.querySelector('#sigma-ai-panel,#sigmaAiPanel,#askSigmaPanel,.sigma-ai-panel,[data-sigma-panel]');
    if (panel) return panel;
    var nodes = Array.from(document.querySelectorAll('section,div'));
    return nodes.find(function (e) {
      var t = (e.textContent || '').trim();
      return t.length < 3000 && /اسأل سيجما|Ask Sigma|Sigma AI/i.test(t) && e.querySelector('input,textarea');
    }) || null;
  }

  function ensureAskButton() {
    if (!document.body) return;
    var btn = document.getElementById('sigmaAiBtn244');
    if (!btn) {
      btn = document.querySelector('#sigma-ai-btn,#sigmaAiBtn,#askSigmaBtn,.sigma-ai-btn,[data-sigma-ask]');
    }
    if (!btn) {
      btn = Array.from(document.querySelectorAll('button,a')).find(function (e) {
        return /اسأل سيجما|Ask Sigma/i.test((e.textContent || '').trim());
      }) || null;
    }
    if (!btn) {
      btn = document.createElement('button');
      btn.id = 'sigmaAiBtn244';
      btn.type = 'button';
      btn.textContent = 'اسأل سيجما';
      btn.addEventListener('click', function () {
        var panel = findPanel();
        if (panel) {
          panel.classList.add('open');
          panel.style.display = 'block';
          panel.style.visibility = 'visible';
          panel.style.opacity = '1';
          panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
          var input = panel.querySelector('input,textarea');
          if (input) setTimeout(function () { input.focus(); }, 350);
        } else {
          alert('لوحة Ask Sigma مش موجودة في الصفحة');
        }
      });
      document.body.appendChild(btn);
    }
    btn.style.position = 'fixed';
    btn.style.right = '16px';
    btn.style.bottom = '16px';
    btn.style.zIndex = '999999';
    btn.style.display = 'flex';
    btn.style.visibility = 'visible';
    btn.style.opacity = '1';
    btn.style.alignItems = 'center';
    btn.style.justifyContent = 'center';
    btn.style.padding = '13px 18px';
    btn.style.border = '0';
    btn.style.borderRadius = '999px';
    btn.style.background = 'linear-gradient(135deg,#2563eb,#06b6d4)';
    btn.style.color = '#fff';
    btn.style.fontWeight = '800';
    btn.style.fontSize = '16px';
    btn.style.boxShadow = '0 10px 30px rgba(0,0,0,.45)';
    btn.style.cursor = 'pointer';
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ensureAskButton);
  } else {
    ensureAskButton();
  }
  setTimeout(ensureAskButton, 800);
  setTimeout(ensureAskButton, 2000);
})();
