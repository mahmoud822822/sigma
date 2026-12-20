import re
s=open('index.html',encoding='utf-8').read()
# شيل league من كارت المقارنة بس - سيب التاريخ
s=s.replace(' • ${String(m.league_name||m.league||"").slice(0,18)}', '')
# شيل conf% و dc_prob% من كارت المقارنة - سيب الرهان بس
s=s.replace(' (${Math.min(m.conf,86)}%)', '')
s=s.replace(' ${Math.min(86,m.dc_prob)}%', '')
open('index.html','w',encoding='utf-8').write(s)
print('cmp_fixed')
