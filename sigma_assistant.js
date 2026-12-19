(function () {
  if (window.__sigmaAssistantLoaded) return;
  window.__sigmaAssistantLoaded = true;

  const style = document.createElement('style');
  style.textContent = `
    .sigma-ai-btn{position:fixed;left:14px;bottom:16px;z-index:99999;border:0;border-radius:999px;
      padding:13px 18px;background:linear-gradient(135deg,#00b7ff,#0066ff);color:#fff;
      font-weight:800;font-size:16px;box-shadow:0 10px 30px rgba(0,0,0,.45)}
    .sigma-ai-panel{position:fixed;left:10px;right:10px;bottom:74px;z-index:99999;display:none;
      max-height:72vh;overflow:auto;background:#07111f;color:#eef6ff;border:1px solid #1d4e79;
      border-radius:20px;padding:14px;box-shadow:0 18px 50px rgba(0,0,0,.6);direction:rtl}
    .sigma-ai-panel h3{margin:0 0 10px;font-size:20px}
    .sigma-ai-quick{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:10px}
    .sigma-ai-quick button,.sigma-ai-send{border:1px solid #27679c;background:#0d2138;color:#eef6ff;
      border-radius:999px;padding:8px 12px;font-weight:700}
    .sigma-ai-log{white-space:pre-wrap;line-height:1.75;background:#0a1a2e;border-radius:14px;
      padding:12px;min-height:120px;font-size:15px}
    .sigma-ai-row{display:flex;gap:8px;margin-top:10px}
    .sigma-ai-input{flex:1;border:1px solid #27679c;background:#0d2138;color:#fff;border-radius:999px;
      padding:11px 14px;font-size:16px;min-width:0}
  `;
  document.head.appendChild(style);

  const btn = document.createElement('button');
  btn.className = 'sigma-ai-btn';
  btn.textContent = '🤖 اسأل سيجما';
  document.body.appendChild(btn);

  const panel = document.createElement('div');
  panel.className = 'sigma-ai-panel';
  panel.innerHTML = `
    <h3>مساعد سيجما الذكي</h3>
    <div class="sigma-ai-quick">
      <button data-q="ملخص اليوم">ملخص اليوم</button>
      <button data-q="أأمن اختيارات اليوم">أأمن اختيارات</button>
      <button data-q="أعلى ذكاء اليوم">أعلى ذكاء</button>
      <button data-q="التعلم والدقة">التعلم</button>
      <button data-q="آخر النتائج">النتائج</button>
      <button data-q="ركنيات وبطاقات">ركنيات وبطاقات</button>
    </div>
    <div class="sigma-ai-log" id="sigmaAiLog">اضغط سؤال جاهز أو اكتب اسم فريق، مثال: الأهلي، أو: ليه اخترت الأهلي؟</div>
    <div class="sigma-ai-row">
      <input class="sigma-ai-input" id="sigmaAiInput" placeholder="اسأل سيجما...">
      <button class="sigma-ai-send" id="sigmaAiSend">اسأل</button>
    </div>`;
  document.body.appendChild(panel);

  let cards = [], learning = null, results = [], loaded = false;
  const logEl = panel.querySelector('#sigmaAiLog');
  const input = panel.querySelector('#sigmaAiInput');

  function say(text) { logEl.textContent = text; }
  function arr(x) { return Array.isArray(x) ? x : (x.cards || x.matches || x.results || []); }
  function dateStr(offset) {
    const d = new Date(); d.setDate(d.getDate() + (offset || 0));
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  async function load() {
    if (loaded) return;
    loaded = true;
    try { cards = arr(await (await fetch('data/cards_simple.json?v=' + Date.now())).json()); } catch (e) {}
    try { learning = await (await fetch('data/sigma_learning.json?v=' + Date.now())).json(); } catch (e) {}
    try { results = arr(await (await fetch('data/results_updates.json?v=' + Date.now())).json()); } catch (e) {}
    say('جاهز. قريت ' + cards.length + ' ماتش من كروت سيجما.\nاسأل: ملخص اليوم، أأمن اختيارات، اسم فريق، أو ليه اخترت فريق معين؟');
  }
  function home(c) { return c.home || c.team1 || c.home_team || ''; }
  function away(c) { return c.away || c.team2 || c.away_team || ''; }
  function choices(c) { return c.choices || c.bets || c.options || c.predictions || []; }
  function prob(ch) {
    let p = Number((ch && (ch.prob ?? ch.probability ?? ch.confidence ?? ch.percent)) || 0);
    if (p <= 1) p *= 100;
    return p;
  }
  function score(ch, c) { return Number((ch && (ch.ai_score ?? ch.score ?? ch.quality)) ?? c.ai_score ?? c.score ?? 0); }
  function label(ch) { return (ch && (ch.label || ch.name || ch.text || ch.choice || ch.kind)) || 'اختيار'; }
  function risk(ch, c) { return (ch && ch.risk) || c.risk || c.status || ''; }
  function best(c) {
    const cs = choices(c).slice();
    cs.sort((a, b) => (score(b, c) - score(a, c)) || (prob(b) - prob(a)));
    return cs[0] || null;
  }
  function line(c) {
    const b = best(c);
    return (c.date || '') + ' ' + (c.time || '') + ' | ' + home(c) + ' ضد ' + away(c) +
      (b ? '\n   ' + label(b) + ' | احتمال ' + prob(b).toFixed(1) + '% | ذكاء ' + score(b, c).toFixed(1) + ' | ' + risk(b, c) : '');
  }
  function top(list, n) {
    return list.map(c => [c, best(c)]).filter(x => x[1])
      .sort((a, b) => (score(b[1], b[0]) - score(a[1], a[0])) || (prob(b[1]) - prob(a[1])))
      .slice(0, n || 5).map(x => line(x[0])).join('\n\n');
  }
  function isSafe(c) {
    const s = JSON.stringify(c).toLowerCase();
    return s.includes('"safe"') || s.includes('آمن') || s.includes('امن');
  }
  function explain(c) {
    const b = best(c);
    let out = line(c) + '\nالدوري: ' + (c.league || '');
    const fields = ['lam_h','lam_a','lambda_home','lambda_away','expected_home','expected_away','ph','pd','pa','reason','why','analysis'];
    fields.forEach(k => { if (c[k] !== undefined) out += '\n' + k + ': ' + c[k]; });
    if (b) fields.forEach(k => { if (b[k] !== undefined) out += '\n' + k + ': ' + b[k]; });
    if (learning) out += '\nالتعلم: ' + (learning.history_rows || '') + ' مباراة | الدقة ' + (learning.accuracy || '') + ' | rho ' + (learning.best_rho ?? '');
    return out;
  }
  function answer(raw) {
    const q = String(raw || '').trim();
    const s = q.toLowerCase();
    const today = cards.filter(c => c.date === dateStr(0));
    const tomorrow = cards.filter(c => c.date === dateStr(1));

    if (s.includes('تعلم') || s.includes('دقة') || s.includes('rho')) {
      if (!learning) return 'ملف التعلم مش متاح دلوقتي.';
      let acc = Number(learning.accuracy || 0); if (acc <= 1) acc *= 100;
      return 'تعلم سيجما:\nمباريات تاريخية: ' + (learning.history_rows || '') +
        '\nالدقة: ' + acc.toFixed(2) + '\nrho: ' + (learning.best_rho ?? '') +
        '\nآخر تعلم: ' + (learning.generated_at || '');
    }
    if (s.includes('نتائج') || s.includes('انتهت') || s.includes('خلصت')) {
      const last = results.slice().sort((a, b) => String(a.date).localeCompare(String(b.date))).slice(-8);
      if (!last.length) return 'مفيش نتائج منتهية متاحة دلوقتي.';
      return 'آخر النتائج:\n' + last.map(r =>
        (r.date || '') + ' | ' + (r.home || r.team1 || '') + ' ' + (r.home_goals ?? r.score1 ?? '') +
        '-' + (r.away_goals ?? r.score2 ?? '') + ' ' + (r.away || r.team2 || '')).join('\n');
    }
    if (s.includes('ركني') || s.includes('بطاق') || s.includes('corner') || s.includes('card')) {
      const found = cards.filter(c => choices(c).some(ch => /corner|card|ركني|بطاق/i.test(JSON.stringify(ch))));
      if (!found.length) return 'لسه مفيش اختيارات ركنيات أو بطاقات، لأن بياناتها التاريخية الحقيقية صفر. سيجما مش هيخترع أرقام.';
      return top(found, 5);
    }

    const aliases = {
      'الأهلي':'al ahly','الاهلي':'al ahly','الزمالك':'zamalek','بيراميدز':'pyramids',
      'الهلال':'al hilal','النصر':'al nassr','الاتحاد':'al ittihad','الأهلي السعودي':'al ahli'
    };
    let needle = '';
    Object.keys(aliases).forEach(k => { if (q.includes(k)) needle = aliases[k]; });
    let teamCards = [];
    if (needle) {
      teamCards = cards.filter(c => (home(c) + ' ' + away(c)).toLowerCase().includes(needle));
    } else {
      const stop = ['ليه','اخترت','ماتش','مباراة','اليوم','بكرة','غدا','أفضل','افضل','أأمن','امن','ملخص','سيجما','اسأل','اشرح','سبب'];
      const words = s.split(/\s+/).filter(w => w.length > 2 && !stop.includes(w));
      if (words.length) teamCards = cards.filter(c => words.some(w => (home(c) + ' ' + away(c)).toLowerCase().includes(w)));
    }
    if (teamCards.length) {
      teamCards.sort((a, b) => String(a.date).localeCompare(String(b.date)));
      if (s.includes('ليه') || s.includes('سبب') || s.includes('اشرح')) {
        const next = teamCards.find(c => c.date >= dateStr(0)) || teamCards[0];
        return 'سبب اختيار سيجما:\n' + explain(next);
      }
      return 'ماتشات الفريق في سيجما:\n\n' + teamCards.slice(0, 6).map(line).join('\n\n');
    }

    if (s.includes('بكرة') || s.includes('غدا') || s.includes('غدًا')) {
      return 'بكرة عند سيجما ' + tomorrow.length + ' ماتش.\n\nأعلى اختيارات:\n\n' + (top(tomorrow, 5) || 'مفيش اختيارات متاحة.');
    }
    if (s.includes('أأمن') || s.includes('امن') || s.includes('آمن') || s.includes('أفضل') || s.includes('افضل') || s.includes('ذكاء')) {
      const safe = today.filter(isSafe);
      const list = safe.length ? safe : today;
      return (safe.length ? 'أأمن اختيارات اليوم:\n\n' : 'مفيش آمن صريح النهاردة، دي أعلى اختيارات اليوم:\n\n') +
        (top(list, 5) || 'مفيش ماتشات النهاردة في الكروت.');
    }
    if (s.includes('ملخص') || s.includes('اليوم') || !q) {
      return 'ملخص اليوم: ' + today.length + ' ماتش | آمن: ' + today.filter(isSafe).length +
        ' | بكرة: ' + tomorrow.length + ' ماتش\n\nأعلى اختيارات النهاردة:\n\n' +
        (top(today, 5) || 'مفيش ماتشات النهاردة في الكروت.');
    }
    return 'مش لاقي الفريق أو السؤال ده في كروت سيجما الحالية.\nجرب: ملخص اليوم، أأمن اختيارات، الأهلي، ليه اخترت الزمالك؟';
  }

  btn.onclick = async () => {
    panel.style.display = panel.style.display === 'block' ? 'none' : 'block';
    if (panel.style.display === 'block') await load();
  };
  panel.querySelectorAll('[data-q]').forEach(b => {
    b.onclick = async () => { await load(); say(answer(b.dataset.q)); };
  });
  async function send() { await load(); say(answer(input.value)); }
  panel.querySelector('#sigmaAiSend').onclick = send;
  input.addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
})();
