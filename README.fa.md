# ریل لنز (Reel Lens) 🎬

ابزار محلی تحلیل ریلز اینستاگرام — بدون هیچ API پولی. از روی مجموعه‌ای از ریلزهای یک پیج، گفتار هر ریلز را پیاده می‌کند، هوک و ساختارش را طبقه‌بندی می‌کند و می‌گوید چه الگوهایی بهتر جواب داده‌اند. (نسخهٔ خودمان از ایدهٔ NabuLens.)

A local Instagram Reels analytics tool. No paid APIs: it transcribes reels with a local Whisper model, then an agent classifies each hook/structure and summarizes what performs best.

## چطور کار می‌کند؟ / How it works

```
instagram-cli ──► fetch: caption + likes + comments + reel URLs
yt-dlp        ──► run:   download audio ──► faster-whisper (local) ──► transcript JSON
agent (Muse)──► reads transcripts ──► analysis.json (hook type, structure, CTA, topic)
reel_lens.py  ──► stats: ranking + median likes per hook type
```

## اجرا / Run it

همهٔ دستورها با پایتونِ venv مدیا اجرا می‌شوند:

```bash
cd ~/workspace/reel-lens
PY=~/workspace/venvs/mediatools/bin/python

# 0) شناسهٔ اکانت اینستاگرام خودت (یک بار):
/opt/hatch/bin/instagram-cli accounts        # -> user_fbid

# 1) گرفتن فهرست ریلزهای یک پیج عمومی (کپشن، لایک، کامنت):
$PY scripts/reel_lens.py fetch --account ensane.ghodratmand --limit 15 \
    --ig-account-id <user_fbid>

# 2) دانلود صدا + پیاده‌سازی گفتار (برای همهٔ ریلزهای گرفته‌شده):
$PY scripts/reel_lens.py run --account ensane.ghodratmand

# 2-جایگزین) ورودی دستی: فایل متنی، هر خط یک لینک ریلز:
$PY scripts/reel_lens.py run --urls my_urls.txt --account any.name

# 3) بعد از این که ایجنت analysis.json را نوشت: رتبه‌بندی و میانه‌ها:
$PY scripts/reel_lens.py stats --account ensane.ghodratmand

# ساخت DOCX فارسی از گزارش Markdown:
~/workspace/venvs/jobtools/bin/python scripts/build_docx.py \
    samples/sample-report-fa.md samples/sample-report-fa.docx
```

## خروجی‌ها کجا می‌روند؟ / Outputs

- `data/<account>/reels_index.json` — فهرست ریلزها و متادیتا
- `data/<account>/<shortcode>.json` — به‌ازای هر ریلز: ترنسکریپت کامل، سگمنت‌های زمان‌دار، مدت، زبان، لایک/کامنت/کپشن
- `data/<account>/audio/` — فایل‌های صوتی دانلودشده (کش؛ اجرای دوباره از آن‌ها استفاده می‌کند)
- `data/<account>/analysis.json` — تحلیل ایجنت (هوک، ساختار، CTA، موضوع)
- `samples/` — گزارش نمونهٔ آماده (DOCX و Markdown)

## محدودیت‌های واقعی (همان‌هایی که در تست خوردیم) / Known limits

- **عدد بازدید (Views) در دسترس نیست.** مسیر instagram-cli برای هیچ پستی بازدید نمی‌دهد؛ پس رتبه‌بندی بر اساس **لایک و کامنت** است. این را در هر گزارش صریح می‌نویسیم و عددی ساخته نمی‌شود.
- **yt-dlp** در تست ما برای ریلزهای عمومی بدون لاگین کار کرد، ولی اینستاگرام ممکن است در حجم بالا یا با تغییر سیاست، دانلود ناشناس را ببندد. در این VM به‌خاطر پروکسی، پرچم `--no-check-certificate` لازم است (داخل اسکریپت هست). مسیر فایل URL همیشه به‌عنوان جایگزین کار می‌کند.
- **instagram-cli** به اکانت لینک‌شدهٔ خود کاربر وصل است و طبق مستنداتش بعد از چند ده فراخوانی rate-limit می‌خورد؛ برای هر پیج یک fetch کافی است.
- **سرعت:** مدل medium روی CPU این VM برای هر ریلز ~۴۵ ثانیه‌ای حدود ۱ دقیقه وقت می‌گیرد. برای ۲۰–۳۰ ریلز، اجرا را پس‌زمینه بگذارید.
- **تازگی اعداد:** ریلزی که همان روز منتشر شده باشد اعدادش هنوز در حال رشد است؛ در گزارش نمونه این مورد علامت زده شده.
- خطای جزئی پیاده‌سازی در واژه‌های تخصصی ممکن است؛ جملهٔ هوک را همیشه با سگمنت‌های زمان‌دار می‌شود راستی‌آزمایی کرد.

## نمونهٔ آماده / Sample

`samples/sample-report-fa.docx` و `samples/sample-report-fa.md` — تحلیل ۶ ریلز از پیج قانون جذب @ensane.ghodratmand (۲۳۱ هزار دنبال‌کننده)، برداشت‌شده در ۱ دسامبر ۲۰۲۶.
