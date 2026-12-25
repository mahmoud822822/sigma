// Sigma AI Gateway: multi-provider router. Keys live only in Supabase Secrets.
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const hits = new Map<string, number[]>();
function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {status, headers: {...cors, "Content-Type": "application/json"}});
}
function env(name: string) { return Deno.env.get(name) || ""; }
const SYSTEM = `أنت عقل سيجما، مساعد كرة قدم عربي مصري. استخدم سياق سيجما المرفق فقط للأرقام والماتشات. ممنوع اختراع أخبار أو نسب بدون مصدر حقيقي.
ممنوع اختراع نسبة أو نتيجة أو إصابة أو أودز. لو الدليل ناقص أو قديم أو الاحتمال ضعيف قول ABSTAIN / NO SAFE BET واشرح السبب. النسب احتمالات نموذج خام وليست توصيات.
فرق بين احتمال النموذج والقيمة: لا VALUE من غير أودز وEdge وCLV. اذكر وقت البيانات لو موجود. كن مختصرًا وواضحًا.`;

async function openAICompatible(url: string, key: string, model: string, message: string, context: unknown, extraHeaders={}) {
  const r = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json","Authorization":`Bearer ${key}`,...extraHeaders},
    body: JSON.stringify({model, temperature:0.2, messages:[
      {role:"system",content:SYSTEM},
      {role:"user",content:`سؤال المستخدم:\n${message}\n\nسياق سيجما الحقيقي:\n${JSON.stringify(context).slice(0,30000)}`}
    ]})});
  const data = await r.json().catch(()=>({}));
  if (!r.ok) throw new Error(data?.error?.message || `HTTP ${r.status}`);
  return data?.choices?.[0]?.message?.content || "";
}
async function gemini(message: string, context: unknown) {
  const key=env("GEMINI_API_KEY"); if(!key) throw new Error("not configured");
  const model=env("GEMINI_MODEL")||"gemini-3.5-flash-lite";
  const r=await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${key}`,{
    method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({systemInstruction:{parts:[{text:SYSTEM}]},contents:[{role:"user",parts:[{text:`${message}\n\nسياق سيجما:\n${JSON.stringify(context).slice(0,30000)}`}]}],generationConfig:{temperature:0.2}})});
  const data=await r.json().catch(()=>({})); if(!r.ok) throw new Error(data?.error?.message||`HTTP ${r.status}`);
  return data?.candidates?.[0]?.content?.parts?.map((p:any)=>p.text||"").join("")||"";
}
async function anthropic(message: string, context: unknown) {
  const key=env("ANTHROPIC_API_KEY"); if(!key) throw new Error("not configured");
  const r=await fetch("https://api.anthropic.com/v1/messages",{method:"POST",
    headers:{"Content-Type":"application/json","x-api-key":key,"anthropic-version":"2023-06-01"},
    body:JSON.stringify({model:env("ANTHROPIC_MODEL")||"claude-3-5-haiku-latest",max_tokens:900,system:SYSTEM,
      messages:[{role:"user",content:`${message}\n\nسياق سيجما:\n${JSON.stringify(context).slice(0,30000)}`}]})});
  const data=await r.json().catch(()=>({})); if(!r.ok) throw new Error(data?.error?.message||`HTTP ${r.status}`);
  return data?.content?.map((x:any)=>x.text||"").join("")||"";
}
async function cloudflare(message: string, context: unknown) {
  const account=env("CLOUDFLARE_ACCOUNT_ID"), key=env("CLOUDFLARE_API_TOKEN");
  if(!account||!key) throw new Error("not configured");
  const model=env("CLOUDFLARE_MODEL")||"@cf/meta/llama-3.1-8b-instruct";
  const r=await fetch(`https://api.cloudflare.com/client/v4/accounts/${account}/ai/run/${model}`,{
    method:"POST",headers:{"Content-Type":"application/json","Authorization":`Bearer ${key}`},
    body:JSON.stringify({messages:[{role:"system",content:SYSTEM},{role:"user",content:`${message}\n\nسياق سيجما:\n${JSON.stringify(context).slice(0,20000)}`}]})});
  const data=await r.json().catch(()=>({})); if(!r.ok||data.success===false) throw new Error(JSON.stringify(data.errors||data).slice(0,300));
  return data?.result?.response||"";
}
async function cohere(message: string, context: unknown) {
  const key=env("COHERE_API_KEY"); if(!key) throw new Error("not configured");
  const r=await fetch("https://api.cohere.com/v2/chat",{method:"POST",
    headers:{"Content-Type":"application/json","Authorization":`Bearer ${key}`},
    body:JSON.stringify({model:env("COHERE_MODEL")||"command-r7b-12-2024",temperature:0.2,messages:[
      {role:"system",content:SYSTEM},{role:"user",content:`${message}\n\nسياق سيجما:\n${JSON.stringify(context).slice(0,30000)}`}]})});
  const data=await r.json().catch(()=>({})); if(!r.ok) throw new Error(data?.message||`HTTP ${r.status}`);
  return data?.message?.content?.map((x:any)=>x.text||"").join("")||"";
}
const providers: Record<string,(m:string,c:unknown)=>Promise<string>> = {
  meta: (m,c)=>env("META_MODEL_API_KEY")?openAICompatible("https://api.meta.ai/v1/chat/completions",env("META_MODEL_API_KEY"),env("META_MODEL")||"muse-spark-1.3",m,c):Promise.reject(new Error("not configured")),
  gemini,
  groq: (m,c)=>env("GROQ_API_KEY")?openAICompatible("https://api.groq.com/openai/v1/chat/completions",env("GROQ_API_KEY"),env("GROQ_MODEL")||"openai/gpt-oss-120b",m,c):Promise.reject(new Error("not configured")),
  cloudflare,
  openrouter: (m,c)=>env("OPENROUTER_API_KEY")?openAICompatible("https://openrouter.ai/api/v1/chat/completions",env("OPENROUTER_API_KEY"),env("OPENROUTER_MODEL")||"meta-llama/llama-3.3-70b-instruct:free",m,c,{"X-Title":"Sigma"}):Promise.reject(new Error("not configured")),
  openai: (m,c)=>env("OPENAI_API_KEY")?openAICompatible("https://api.openai.com/v1/chat/completions",env("OPENAI_API_KEY"),env("OPENAI_MODEL")||"gpt-4o-mini",m,c):Promise.reject(new Error("not configured")),
  anthropic,
  mistral: (m,c)=>env("MISTRAL_API_KEY")?openAICompatible("https://api.mistral.ai/v1/chat/completions",env("MISTRAL_API_KEY"),env("MISTRAL_MODEL")||"mistral-small-latest",m,c):Promise.reject(new Error("not configured")),
  cohere,
  together: (m,c)=>env("TOGETHER_API_KEY")?openAICompatible("https://api.together.xyz/v1/chat/completions",env("TOGETHER_API_KEY"),env("TOGETHER_MODEL")||"meta-llama/Llama-3.3-70B-Instruct-Turbo",m,c):Promise.reject(new Error("not configured")),
  huggingface: (m,c)=>env("HUGGINGFACE_API_KEY")?openAICompatible("https://router.huggingface.co/v1/chat/completions",env("HUGGINGFACE_API_KEY"),env("HUGGINGFACE_MODEL")||"meta-llama/Llama-3.3-70B-Instruct",m,c):Promise.reject(new Error("not configured")),
};

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", {headers:cors});
  if (req.method !== "POST") return json({error:"POST only"},405);
  const ip = req.headers.get("x-forwarded-for")?.split(",")[0] || "unknown";
  const now = Date.now();
  const recent = (hits.get(ip)||[]).filter(t=>now-t<60000);
  if (recent.length >= 20) return json({error:"rate limit"},429);
  recent.push(now); hits.set(ip,recent);
  let body:any;
  try { body=await req.json(); } catch { return json({error:"invalid json"},400); }
  const message=String(body.message||"").slice(0,4000);
  if(!message) return json({error:"message required"},400);
  const order=(env("AI_PROVIDER_ORDER")||"meta,gemini,groq,cloudflare,openrouter,openai,anthropic,mistral,cohere,together,huggingface")
    .split(",").map(x=>x.trim()).filter(x=>providers[x]);
  const errors:string[]=[];
  for(const name of order){
    try{
      const answer=await providers[name](message,body.context||{});
      if(answer.trim()) return json({answer,provider:name,build:"BUILD262"});
      errors.push(`${name}: empty`);
    }catch(e){ errors.push(`${name}: ${String(e).slice(0,160)}`); }
  }
  return json({error:"NO_PROVIDER_CONFIGURED_OR_ALL_FAILED",details:errors},503);
});
