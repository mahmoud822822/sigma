import re
s=open('index_fixed.html',encoding='utf-8').read()
# 1 - TEST_AHLY التقني -> admin-only
s=re.sub(r"HA_effective.*?penalty_cause\}", '<span class="admin-only">ADMIN_ONLY</span>', s, flags=re.S)
# 2 - Point في الكارت -> admin-only
s=s.replace("Point ${m.elo_home", '<span class="admin-only">ADMIN_POINT ${m.elo_home')
s=s.replace("Point ${window.TEST_AHLY.point_before", '<span class="admin-only">Point ${window.TEST_AHLY.point_before')
# 3 - conf% -> اخفيه - سيب الرهان بس
s=s.replace("• <b style=\"color:var(--gd)\">${r.conf}%</b>", "")
s=s.replace("${r.conf}%", "")
s=s.replace("${m.conf}%", "")
# 4 - CSS اخفي admin-only من المستخدم
css='<style>.admin-only{display:none} body.is-admin .admin-only{display:inline}</style>'
if css not in s:
    s=s.replace("</head>", css+"</head>", 1) if "</head>" in s else css+s
open('index_fixed.html','w',encoding='utf-8').write(s)
print('clean_done')
print('has_admin_only=', 'admin-only' in s)
print('has_conf_left=', '${r.conf}%' in s or '${m.conf}%' in s)
