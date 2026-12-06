import pathlib
p=pathlib.Path("index.html")
t=p.read_text(encoding="utf-8")
# لو الصفحة بتحسب التعادل وال BTTS من جوه، هنخليها تقرأ من الماتش نفسه
# هنضيف سكربت في آخر الصفحة يصلح الكروت بعد ما تترسم
fix_js="""
<script>
// FIX_V239 - use matches.json values, not fixed calc
document.addEventListener('DOMContentLoaded', ()=>{
  setTimeout(()=>{
    document.querySelectorAll('[data-match]').forEach(el=>{
      try{
        const m=JSON.parse(el.getAttribute('data-match')||'{}');
        if(m.draw!==undefined){ el.querySelectorAll('*').forEach(n=>{ if(n.textContent.includes('تعادل 0%')) n.textContent=n.textContent.replace('تعادل 0%','تعادل '+m.draw+'%'); }); }
        if(m.btts!==undefined){ el.querySelectorAll('*').forEach(n=>{ if(n.textContent.includes('BTTS: 0%')) n.textContent=n.textContent.replace('BTTS: 0%','BTTS: '+m.btts+'%'); }); }
      }catch(e){}
    });
  },500);
});
</script>
"""
if "FIX_V239" not in t:
    t=t.replace("</body>", fix_js+"</body>" if "</body>" in t else t+fix_js)
    # حدث العدادات في النص
    t=t.replace("10145 ماتش", "10209 ماتش").replace("10145", "10209")
    t=t.replace("327", "263")
    p.write_text(t,encoding="utf-8")
    print("PATCHED INDEX V239")
else:
    print("ALREADY PATCHED")
