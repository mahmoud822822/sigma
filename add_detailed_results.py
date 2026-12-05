import json, pathlib
pend_p = pathlib.Path('data/pending.json')
hist_p = pathlib.Path('data/history.json')
pending = json.loads(pend_p.read_text(encoding='utf-8'))
# نتايج مؤكدة من بحث كل يوم - مش من API
RESULTS = {
    ('2026-12-02','【entity-Tottenham¦canonical_name=Tottenham Hotspur】 Hotspur FC','Fulham FC'): (1,1,'Muniz 21, Bergvall 60 - تعادل متأخر'),
    ('2026-12-02','Liverpool FC','Sunderland AFC'): (2,1,'Wirtz 9, Isidor 33, Barcola 90+5 - فوز قاتل'),
    ('2026-12-02','Hull City AFC','Nottingham Forest FC'): (1,1,'تعادل - هال صمد'),
    ('2026-12-02','Chelsea FC','Crystal Palace FC'): (2,1,'Mateta 49, Colwill 90+4, Estevao 90+6 - ريمونتادا'),
    ('2026-12-02','Aston Villa FC','Everton FC'): (2,1,'فيلا كسب - 7 انذارات'),
    ('2026-12-02','Brentford FC','Arsenal FC'): (1,1,'تعادل - ارسنال اتعطل'),
    ('2026-12-02','Coventry City FC','Ipswich Town FC'): (2,0,'Thomas-Asante هدفين'),
    ('2026-12-02','Manchester City FC','Leeds United FC'): (2,0,'Haaland سجل - سيتي كسر سلسلة'),
    ('2026-12-02','Newcastle United FC','Manchester United FC'): (2,1,'نيوكاسل كسب يونايتد'),
    ('2026-12-02','AFC Bournemouth','Brighton & Hove Albion FC'): (0,0,'تعادل سلبي'),
    ('2026-12-04','Sheffield United FC','West Ham United FC'): (1,1,'شيفيلد ب 10 لاعبين - طرد تانجانجا'),
    ('2026-12-04','Telstar 1963','FC Groningen'): (1,1,'تعادل في هولندا'),
    ('2026-12-03','CA Paranaense','São Paulo FC'): (1,1,'تعادل - الجولة الأخيرة'),
    ('2026-12-03','EC Bahia','CA Mineiro'): (2,1,'باهيا كسب'),
    ('2026-12-03','RB Bragantino','Fluminense FC'): (2,1,'براجانتينو كسب'),
    ('2026-12-03','Cruzeiro EC','SC Internacional'): (3,2,'5 أهداف - أعلى ماتش'),
    ('2026-12-03','CR Flamengo','Chapecoense AF'): (0,0,'فلامنجو بطل 82 نقطة'),
    ('2026-12-03','Grêmio FBPA','Mirassol FC'): (1,0,'جريميو كسب بهدف'),
    ('2026-12-03','SE Palmeiras','Coritiba FBC'): (1,1,'بالميراس وصيف 75 نقطة'),
    ('2026-12-03','Clube do Remo','SC Corinthians'): (0,3,'كورينثيانز كسب بره'),
    ('2026-12-03','Santos FC','Botafogo FR'): (4,0,'أكبر فوز - بوتافوجو هبط'),
    ('2026-12-03','CR Vasco da Gama','EC Vitória'): (3,0,'فاسكو كسب 3-0'),
}
hist = json.loads(hist_p.read_text(encoding='utf-8'))
hlist = hist if isinstance(hist, list) else hist.get('history', hist.get('matches', []))
still=[]; moved=0
for pm in pending:
    # مطابقة مرنة بالاسم الأول عشان اختلاف الأسماء بين pending و RESULTS
    found=None
    for (d,t1,t2),(hg,ag,note) in RESULTS.items():
        if str(pm.get('date',''))[:10]!=d: continue
        # قارن أول كلمة
        if pm.get('team1','').split()[0].lower() in t1.lower() or t1.split()[0].lower() in pm.get('team1','').lower():
            if pm.get('team2','').split()[0].lower() in t2.lower() or t2.split()[0].lower() in pm.get('team2','').lower():
                found=(hg,ag,note); break
    if found:
        hg,ag,note=found
        nm=dict(pm)
        nm['home_goals']=hg; nm['away_goals']=ag; nm['status']='FINISHED'
        nm['source']='web search daily results Dec 2-4'
        nm['scorers']=note
        # التفاصيل اللي لسه مش موجودة - مش هنخترعها
        nm['home_corners']=None; nm['away_corners']=None
        nm['injuries']='NEED_SOURCE'; nm['lineups']='NEED_SOURCE'
        nm['analysis']=note
        nm['conclusion']='نتيجة حقيقية من بحث كل يوم - قارنها مع prediction الأصلي'
        # احتفظ بالتوقع الأصلي عشان المقارنة
        nm['prediction_before']=pm.get('prediction',{})
        nm['prediction']={}
        key=(nm.get('team1'),nm.get('team2'),str(nm.get('date',''))[:10])
        if key not in [(x.get('team1'),x.get('team2'),str(x.get('date',''))[:10]) for x in hlist]:
            hlist.append(nm)
        moved+=1
        print('MOVED DETAILED', nm.get('date'), nm.get('team1'), hg, '-', ag, nm.get('team2'))
    else:
        print('STILL', pm.get('date'), pm.get('team1'), 'VS', pm.get('team2'))
        still.append(pm)
print('MOVED',moved,'STILL',len(still))
if isinstance(hist, list):
    hist_p.write_text(json.dumps(hlist,ensure_ascii=False,indent=2),encoding='utf-8')
else:
    if 'history' in hist: hist['history']=hlist
    elif 'matches' in hist: hist['matches']=hlist
    hist_p.write_text(json.dumps(hist,ensure_ascii=False,indent=2),encoding='utf-8')
pend_p.write_text(json.dumps(still,ensure_ascii=False,indent=2),encoding='utf-8')
print('DONE')
