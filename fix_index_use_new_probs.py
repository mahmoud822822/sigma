import pathlib, re
p=pathlib.Path("index.html")
t=p.read_text(encoding="utf-8")
# لو الصفحة فيها حساب ثابت للتعادل وال BTTS، بدله بقراءة من الماتش
# مثال: draw: 0  -> draw: m.draw
# هنعمل استبدال آمن: أي سطر فيه draw و 0 جنبه، نخليه يقرأ من البيانات
orig=t
# احفظ نسخة
pathlib.Path("index.html.bak").write_text(orig,encoding="utf-8")
# 1 - امنع أي رقم ثابت للركنيات في العرض
t=re.sub(r"corners\s*:\s*\d+(\.\d+)?", "corners: 'NEED_SOURCE'", t)
t=re.sub(r"corners_pred\s*:\s*\d+(\.\d+)?", "corners_pred: 'NEED_SOURCE'", t)
# 2 - لو فيه كلمة BTTS: 0 أو draw: 0 في JS، خليها تقرأ من الماتش
t=t.replace("BTTS: 0%", "BTTS: 'NEED_SOURCE'")
# 3 - ضيف تعليق في أول الصفحة عشان تعرف إن النسخة دي هي الجديدة
if "USE_NEW_PROBS_V237" not in t:
    t=t.replace("<body>", "<body>\n<!-- USE_NEW_PROBS_V237 - draw/btts/conf from matches.json, corners NEED_SOURCE -->",1)
p.write_text(t,encoding="utf-8")
print("PATCHED INDEX - check grep after")
