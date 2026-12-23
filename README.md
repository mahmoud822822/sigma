# Sigma | سيجما

نظام توقعات كرة قدم مستقل ومجاني بالكامل على GitHub: GitHub Pages للواجهة وGitHub Actions للتحديث كل 3 ساعات.

## هيكل المستودع
```text
sigma/
├── index.html
├── style.css
├── app.js
├── engine.py
├── updater.py
├── publish.sh
├── predictions.json
├── history.json
├── README.md
├── data/
│   ├── matches.json
│   ├── history.json
│   ├── weights.json
│   └── elo.json
└── .github/
    └── workflows/
        └── update.yml
```

## المحرك
- Dixon-Coles / Poisson لاحتمالات النتيجة والأهداف وBTTS.
- Elo Rating ديناميكي لكل فريق مع أفضلية أرض.
- Weighted Moving Average لآخر 5 مباريات، الأحدث وزنه أكبر.
- تعديل بالغيابات والفورمة وقوة الهجوم والدفاع.
- تعلم ذاتي: مقارنة التوقع بالنتيجة في `history.json`، حساب Brier Score، تعديل الأوزان وElo تلقائياً.
- بطاقات لكل حدث في الواجهة: نتيجة، أهداف، BTTS، كلين شيت، شوطين، توقيت، ركنيات، كروت، سيناريو.

## مصادر البيانات
بالترتيب: Football-Data.org لو فيه سر `FOOTBALL_DATA_TOKEN`، ثم API-Football لو فيه سر `API_FOOTBALL_KEY`، ثم بديل مجاني بدون مفتاح، ثم بديل مجاني ثانٍ. لو كل المصادر وقعت، النظام يحتفظ بآخر داتا حقيقية ولا يولّد مباريات وهمية.

إضافة الأسرار: GitHub repo → Settings → Secrets and variables → Actions → New repository secret.

## التشغيل المحلي وTermux
```bash
python3 engine.py
python3 -m http.server 8000
```
افتح http://localhost:8000

تحديث يدوي من المصادر:
```bash
python3 updater.py
```

## النشر على GitHub Pages
1. ارفع الملفات إلى ريبو `sigma` على فرع `main`.
2. من الريبو: Settings → Pages → Build and deployment → Deploy from a branch.
3. اختر Branch: `main` وFolder: `/ (root)` ثم Save.
4. افتح https://mahmoud822822.github.io/sigma/

## تفعيل GitHub Actions
1. من الريبو افتح تبويب Actions ووافق على تفعيل الـWorkflows لو طلب.
2. هتلاقي `Sigma Auto Update` بيشتغل كل 3 ساعات تلقائياً.
3. للتشغيل الفوري: Actions → Sigma Auto Update → Run workflow.

النسب تقديرات احتمالية من الداتا والأخبار، وليست ضماناً.

## Ownership

🧠 Mahmoud Emad

Sigma was created by Mahmoud Emad.
Copyright © 2026 Mahmoud Emad. All rights reserved.
