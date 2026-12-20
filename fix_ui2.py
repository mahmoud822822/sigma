s=open('index_fixed.html',encoding='utf-8').read()
# اخفي league من سطر الكارت - سيب التاريخ والوقت بس
s=s.replace("${((m.league_name", "${''} /*ADMIN_LEAGUE ${((m.league_name")
# اخفي conf% من جنب الرهان - سيب الرهان بس
s=s.replace("(${Math.min(m.conf,86)}%)", "")
s=s.replace("(${Math.min(m.conf, 86)}%)", "")
# CSS - اخفي ADMIN من شاشة المستخدم، ووريه للأدمن بس
css="<style>.admin-only{display:none} body.is-admin .admin-only{display:inline}</style>"
if "<style>" in s:
    s=s.replace("<style>", css+"<style>", 1)
else:
    s=s.replace("</head>", css+"</head>", 1)
s=s.replace("ADMIN_ONLY", "<span class=\"admin-only\">ADMIN_ONLY</span>")
s=s.replace("ADMIN_POINT", "<span class=\"admin-only\">ADMIN_POINT</span>")
open('index_fixed.html','w',encoding='utf-8').write(s)
print('saved_ui2')
