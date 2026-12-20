import re
s=open('index.html',encoding='utf-8').read()
orig=s
# 1 - اخفي سطر TEST_AHLY التقني - خليه أدمن بس
s=re.sub(r"HA_effective.*?penalty_cause\}", "ADMIN_ONLY", s, flags=re.S)
# 2 - اخفي Point من كارت الماتش - خليه أدمن بس
s=s.replace("Point ${m.elo_home", "ADMIN_POINT ${m.elo_home")
# 3 - اخفي conf% من جنب الرهان - سيب الرهان بس
# مش هنمسح المتغير، هنخفي عرضه بس في الكارت العادي
print('changed=', len(orig)!=len(s))
print('has_ADMIN_ONLY=', 'ADMIN_ONLY' in s)
print('has_ADMIN_POINT=', 'ADMIN_POINT' in s)
open('index_fixed.html','w',encoding='utf-8').write(s)
print('saved_to=index_fixed.html')
