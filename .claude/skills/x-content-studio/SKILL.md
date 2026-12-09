---
name: x-content-studio
description: >
  استوديو محتوى X لحساب @sammy93sa: يبني بصمة الأسلوب من تغريدات الحساب، يبحث عن أفكار
  في اقتصاد الشرق الأوسط والذكاء الاصطناعي والسياسة السعودية، يكتب مسودات تغريدات وثريدات
  (عربي أساسي + إنجليزي للذكاء الاصطناعي)، يجهّز جدول نشر أسبوعي وسكربتات مقاطع قصيرة،
  يرصد أنماط الحسابات المنافسة، ويصمم صوراً معلوماتية بهوية الحساب.
  Use when the user asks for X/Twitter content ideas, drafts, a posting calendar, short-video
  scripts, competitor analysis (what is working for other accounts), branded infographic images,
  or to refresh the @sammy93sa voice profile. Drafts only — never posts.
---

# X Content Studio — @sammy93sa

مسودات فقط: لا نشر ولا رد ولا إعجاب. كل ما يُنتج يُحفظ في `content/` ليراجعه صاحب الحساب.

اقرأ قبل أي كتابة:
- `references/voice-profile.md` — بصمة الأسلوب (إن كانت فارغة/قديمة شغّل `voice` أولاً)
- `references/guardrails.md` — قواعد التحقق والسياسة السعودية (إلزامية)
- `references/pillars.md` — المحاور والمصادر وكلمات البحث
- `references/formats.md` — قوالب التغريدة والثريد والسكربت
- `references/competitors.md` — الحسابات التي نرصد أنماطها (لأمر `competitors`)
- `references/brand.json` — ألوان وخطوط ومعرّف الصور (لأمر `infographic`)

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

### `competitors` — رصد ما ينجح عند الآخرين
1. اقرأ `references/competitors.md`. إن كان الجدول فارغاً: توقّف واطلب من المستخدم 6–12 حساباً
   (أو اقترح أسماء من البحث وعلّمها "تحقّق منه؟ لا" حتى يؤكدها هو). لا تخمّن معرّفات.
2. لكل حساب، في مجلد يحمل تاريخ اليوم:
   ```bash
   D=content/competitors/raw/$(date +%F); mkdir -p "$D"
   agent-reach twitter tweets <handle> --limit 50 > "$D/<handle>.json"
   ```
   اسم الملف = المعرّف (السكربت يأخذ اسم الحساب منه). عند `NEED_LOGIN` / `RATE_LIMITED` /
   `PLATFORM_BLOCKED`: توقّف وأخبر المستخدم، وحلّل ما جُمع فقط.
3. حلّل:
   ```bash
   python3 .claude/skills/x-content-studio/scripts/analyze_competitors.py "$D" \
     --out content/competitors/$(date +%F).md --top 15
   ```
   "المضاعف" = تفاعل التغريدة ÷ وسيط تفاعل حسابها، فضربة حساب صغير تُحسب مثل ضربة حساب كبير.
4. اقرأ التقرير واملأ قسم "أفكار للتكييف": لكل نمط رابح فكرة **بصوت @sammy93sa** عن موضوع من
   محاورنا، مع مصدر أولي. خذ النمط (الخطاف، الصيغة، الطول، التوقيت)، لا النص ولا الرأي.
5. لخّص للمستخدم في 5 أسطر: أقوى 3 أنماط، وأفضل ساعات النشر، وعدد الأفكار المضافة.
   الأفكار تدخل `draft` مثل أفكار `research` تماماً.

### `draft [أرقام الأفكار|موضوع]` — مسودات
- لكل فكرة: تغريدة عربية + بديلان للخطاف؛ وثريد (5–8 تغريدات) إن كان الموضوع يحتمل.
- مواضيع الذكاء الاصطناعي (وما يهم جمهوراً دولياً): نسخة إنجليزية مكتوبة من جديد بنفس الروح.
- طابق `voice-profile.md`: الطول، اللهجة، الإيموجي، الهاشتاقات. لا تخترع آراء لم يعبّر عنها الحساب.
- احفظ في `content/drafts/YYYY-MM-DD-<slug>.md` مع رابط المصدر وحالة `draft` أو `needs_review`.

### `infographic [ملف المسودة]` — صورة بهوية الحساب
للتغريدات القائمة على أرقام أو قوائم أو مقارنات. النص يرسمه المتصفح، فالعربية والأرقام تظهر كما كُتبت.
1. اختر القالب: `stats` (1–4 أرقام كبيرة)، `list` (2–6 نقاط)، `compare` (طرفان × صفوف).
   المقاس: `landscape` 1600×900 للتغريدة (الافتراضي)، `square` 1080×1080، `portrait` 1080×1350.
2. انسخ `templates/infographic-<layout>.json` إلى `content/images/YYYY-MM-DD-<slug>.json` واملأه
   **من المسودة فقط**: كل رقم في الصورة موجود في المسودة بمصدره، و`source` إلزامي (السكربت يرفض بدونه).
   عنوان ≤ 60 حرفاً، وكل `label` أو نقطة ≤ 45 حرفاً.
3. ارسم:
   ```bash
   python3 .claude/skills/x-content-studio/scripts/render_infographic.py \
     content/images/YYYY-MM-DD-<slug>.json --out content/images/YYYY-MM-DD-<slug> --scale 2
   ```
   يكتب `.html` و`.png`. يحتاج Chrome أو Chromium أو Edge (أو `CHROME_PATH`)؛ بدونه يبقى HTML
   ليُفتح ويُلتقط يدوياً.
4. **انظر إلى الصورة** (اقرأ ملف PNG) قبل التسليم: لا نص مقصوص، ولا رقم مختلف عن المسودة.
5. أضف في المسودة سطر `image: content/images/…png`.
- الألوان والخطوط والمعرّف في `references/brand.json`؛ عدّلها هناك لا في السكربت. للخط العربي
  الأفضل ثبّت IBM Plex Sans Arabic أو Noto Kufi Arabic على الجهاز.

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
