import pathlib
# جرب index.html الاول، لو مش موجود جرب index_v3.html
for name in ["index.html", "index_v3.html"]:
    p = pathlib.Path(name)
    if p.exists():
        break
else:
    print("NO INDEX FOUND")
    raise SystemExit

t = p.read_text(encoding="utf-8")
if "GOLD BACKTEST" in t:
    print("ALREADY HAS GOLD BACKTEST")
else:
    banner = """
<div id="gold-backtest" style="background:#0f5132;color:#fff;padding:14px 12px;border-radius:12px;margin:12px;text-align:center;font-weight:bold;line-height:1.6">
GOLD BACKTEST - من الداتا القديمة<br>
1258 رهان ذهبي - 1032 صح - 226 خسارة<br>
نسبة الصح: 82.0% - من إجمالي 10189 ماتش قديم<br>
<span style="font-weight:normal;font-size:13px">الذهبي = 1X2 &gt; 70% + فورمة واضحة قبل الماتش - باقي الماتشات ABSTAIN</span>
</div>
"""
    # حطه بعد <body> على طول
    if "<body>" in t:
        t = t.replace("<body>", "<body>" + banner, 1)
    else:
        t = banner + t
    p.write_text(t, encoding="utf-8")
    print(f"UPDATED {name} WITH GOLD BACKTEST")
