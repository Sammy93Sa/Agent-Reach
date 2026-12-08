---
name: x-content-studio
description: >
  استوديو محتوى X لحساب @sammy93sa: يبني بصمة الأسلوب من تغريدات الحساب، يبحث عن أفكار
  في اقتصاد الشرق الأوسط والذكاء الاصطناعي والسياسة السعودية، يكتب مسودات تغريدات وثريدات
  (عربي أساسي + إنجليزي للذكاء الاصطناعي)، يجهّز جدول نشر أسبوعي وسكربتات مقاطع قصيرة.
  Use when the user asks for X/Twitter content ideas, drafts, a posting calendar, short-video
  scripts, or to refresh the @sammy93sa voice profile. Drafts only — never posts.
---

# X Content Studio — @sammy93sa

مسودات فقط: لا نشر ولا رد ولا إعجاب. كل ما يُنتج يُحفظ في `content/` ليراجعه صاحب الحساب.

اقرأ قبل أي كتابة:
- `references/voice-profile.md` — بصمة الأسلوب (إن كانت فارغة/قديمة شغّل `voice` أولاً)
- `references/guardrails.md` — قواعد التحقق والسياسة السعودية (إلزامية)
- `references/pillars.md` — المحاور والمصادر وكلمات البحث
- `references/formats.md` — قوالب التغريدة والثريد والسكربت

جلب البيانات يتم عبر `agent-reach` (اتبع قواعده في `agent_reach/skill/SKILL.md`: عند
`NEED_LOGIN` / `RATE_LIMITED` / `PLATFORM_BLOCKED` توقّف وأخبر المستخدم، لا تكرر المحاولة).
البحث العام عبر أداة البحث المدمجة أولاً، و`agent-reach` لما تحتاجه من داخل X ويوتيوب.

## الأوامر

### `voice` — بناء/تحديث بصمة الأسلوب
```bash
agent-reach twitter profile sammy93sa
agent-reach twitter tweets sammy93sa --limit 200 > /tmp/sammy_tweets.json
python3 .claude/skills/x-content-studio/scripts/build_voice_profile.py /tmp/sammy_tweets.json \
  --handle sammy93sa --out .claude/skills/x-content-studio/references/voice-profile.md
```
- بديل بلا تسجيل دخول: أرشيف X الرسمي (Settings → Your account → Download an archive) ثم
  مرّر `data/tweets.js` للسكربت مباشرة.
- احتفظ بقسم "Manual notes" إن كان المستخدم عدّله (انسخه للملف الجديد).
- لخّص للمستخدم في 5 أسطر: النبرة، اللغة، الطول، أنجح الخطافات، أفضل الأوقات.

### `research [محور|all]` — أفكار اليوم
1. لكل محور في `pillars.md`: بحث ويب عن آخر 24–48 ساعة من المصادر الموثوقة، و
   `agent-reach twitter search "<كلمة>" --limit 10` لقياس ما يتداوله الناس، و
   `agent-reach youtube search "<كلمة>" --limit 5` (+ `subtitle` لمقطع مهم).
2. صفِّ وقيّم كل فكرة (1–5): الحداثة، التفاعل المتوقع، ملاءمتها لصوت الحساب، قوة المصدر.
3. اكتب `content/research/YYYY-MM-DD.md`: أفضل 10 أفكار بالجدول:
   `# | المحور | الفكرة | الزاوية المقترحة | الصيغة | المصدر (رابط) | التقييم | needs_review؟`

### `draft [أرقام الأفكار|موضوع]` — مسودات
- لكل فكرة: تغريدة عربية + بديلان للخطاف؛ وثريد (5–8 تغريدات) إن كان الموضوع يحتمل.
- مواضيع الذكاء الاصطناعي (وما يهم جمهوراً دولياً): نسخة إنجليزية مكتوبة من جديد بنفس الروح.
- طابق `voice-profile.md`: الطول، اللهجة، الإيموجي، الهاشتاقات. لا تخترع آراء لم يعبّر عنها الحساب.
- احفظ في `content/drafts/YYYY-MM-DD-<slug>.md` مع رابط المصدر وحالة `draft` أو `needs_review`.

### `calendar [YYYY-WNN]` — جدول الأسبوع
- انسخ `templates/calendar.csv` إلى `content/calendar/<أسبوع>.csv` واملأه + نسخة Markdown مختصرة.
- التوزيع الافتراضي: 40% اقتصاد، 35% ذكاء اصطناعي، 25% سياسة سعودية؛ 2–3 منشورات يومياً،
  ثريد واحد على الأقل أسبوعياً، و3–5 مقاطع قصيرة.
- الأوقات: من "Highest-engagement hours" في البصمة، وإلا 08:00–10:00 و20:00–23:00 بتوقيت الرياض.
- راعِ الأحداث المعروفة: إعلانات الميزانية، اجتماعات أوبك+، نتائج أرامكو وتداول، مؤتمرات (FII, LEAP)،
  المناسبات الوطنية (يوم التأسيس 22 فبراير، اليوم الوطني 23 سبتمبر)، وتجنب أوقات الصلاة الجمعة.

### `shorts [عدد]` — سكربتات مقاطع قصيرة
- اتبع قالب السكربت في `formats.md` (30/60/90 ثانية، أقل من 200 كلمة، يُكتب ليُسمع).
- احفظ في `content/shorts/YYYY-MM-DD-<slug>.md`.

## قبل التسليم
راجع كل مسودة ضد `guardrails.md` (رابط مصدر لكل رقم/خبر، لا إشاعات، لا تشهير). أنهِ
بقائمة الملفات التي أنشأتها وما يحتاج مراجعة يدوية.
