import re
s=open('index_fixed.html',encoding='utf-8').read()
# 1 - شيل كلمة ثقة الفاضية كلها
s=re.sub(r'<span>ثقة:.*?</span>', '', s, flags=re.S)
s=s.replace('ثقة:', '')
# 2 - شيل league من كارت النتيجة - سيب التاريخ بس
s=re.sub(r'\$\{\(r\.league\|\|""\)\.toUpperCase\(\)\}\s*•\s*', '', s)
# 3 - شيل league من كارت القادم - سيب التاريخ والوقت بس
s=re.sub(r'\$\{\(\(m\.league_name.*?\.slice\(0,25\)\}\s*•\s*', '', s)
open('index_fixed.html','w',encoding='utf-8').write(s)
print('ui4_done')
print('has_league_in_card=', 'r.league' in s or 'm.league_name' in s)
print('has_thiqa=', 'ثقة' in s)
