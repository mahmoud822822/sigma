import re
s=open('index.html',encoding='utf-8').read()
# آمن: شيل التعبير وحط فراغ - من غير HTML
s=s.replace("Point ${m.elo_home", "${''}")
s=s.replace("Point ${window.TEST_AHLY.point_before", "${''}")
# شيل conf% من الكارت الكبير بس - حط فراغ
s=re.sub(r"\(\$\{Math\.min\(m\.conf,86\)\}%\)", "", s)
s=re.sub(r"\$\{r\.conf\}%", "", s)
open('index.html','w',encoding='utf-8').write(s)
print('safe2_done')
