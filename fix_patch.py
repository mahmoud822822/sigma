p = "patch_cards.py"
s = open(p, encoding="utf-8").read()
pairs = [
    ('"body": "</body>"', '"end": "</script></html>"'),
    ('s = s.replace("</body>", enhance + "</body>", 1)', 's = s.replace("</script></html>", "</script>" + enhance + "</html>", 1)'),
]
for a, b in pairs:
    print(s.count(a))
    if s.count(a) != 1:
        raise SystemExit("FIX_STOP")
    s = s.replace(a, b, 1)
open(p, "w", encoding="utf-8").write(s)
print("FIX_PATCH_OK")
