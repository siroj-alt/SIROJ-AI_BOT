# Siroj AI Assistant — Gemini Multimedia

Telegram Chat Automation uchun Northflank'da 24/7 ishlaydigan Gemini multimedia yordamchi. Qo'llab-quvvatlaydi: matn, rasm, PDF, voice/audio, video, DOCX/XLSX/PPTX, TXT/CSV.

- Native `google-genai` SDK (OpenAI API kaliti **kerak emas**)
- Telegram `python-telegram-bot` long polling; public port shart emas
- Northflank Dockerfile; GitHub repo; 1 replica
- SQLite suhbat tarixi va /on /off sozlamalari
- Har bir foydalanuvchi uchun tarix, limit va owner takeover
- `/status` hisoblagichi Toshkent vaqti (UTC+05:00) bo'yicha 00:00 dan sanaydi; kunlik 250 ta limit ham shu davrga tegishli. Qolgan so'rovlar alohida ko'rsatiladi.
- 10 MB media file limit; media binarylari diskka yozilmaydi
- HTTP URL loglari yashiriladi (bot tokenini oshkor qilmaslik uchun)

O'rnatish: [README_UZ.md](README_UZ.md).

**Hisoblagich saqlanishi:** Northflank'da **persistent volume** yarating va
`/app/data` ga mount qiling (`DB_PATH=/app/data/assistant.db`), so'ng **1 replica**
ishlating. Aks holda har deploy yoki container qayta yaratilganda SQLite fayli
yo'qolishi mumkin; faqat kodni yangilash bu muammoni bartaraf etmaydi.
Avval yo'qolgan yoki oldin 24 soatlik oynadan o'chirilgan so'rovlarni tiklab bo'lmaydi.
Ko'rsatilgan limit botning mahalliy qabul qilingan so'rovlar limitidir;
Gemini API provayder kvotasi va token sarfi alohida hisoblanadi.

**Maxfiylik:** Telegramdan kelgan fayllar tahlil uchun Gemini API'ga yuboriladi. Suhbat ishtirokchilarini bundan xabardor qiling. Google AI Studio/API xizmat shartlariga rioya qiling.

Boshqaruv: `/resume` (barcha chatlarda 30 daqiqalik AI tanaffusini bekor qilish), `/resume CHAT_ID` (bitta chat). Faqat owner ishlata oladi. Telegram'dagi **Stop** holatini alohida qayta yoqish kerak.

## Sirojning vaqtinchalik holati

Botning egasiga yozing: `/holat 2h Ish bilan bandman`, `/holat 30m Darsdaman`, `/holat` (ko'rish), `/holatochir` (tozalash). Holat birinchi yangi javobda shu chatga bir marta e'lon qilinadi, keyin savolga mos javob beriladi. Muddat o'tgach avtomatik bekor bo'ladi. Maxfiy joylashuv va aniq uyqu jadvalini kiritmang.


### Status buttons and instant chat resume

Send `/start`, `/menu`, or `/holat` to the bot in its own private chat for inline status buttons. The owner can select presets, clear/view a status, or tap “Boshqa holat yozish” to enter a custom 2-hour status. The Telegram native per-chat Stop / Start switch governs per-chat automation: this version intentionally does **not** add an extra 30-minute take-over pause. The first **new** incoming message after Start can be processed immediately, provided `/on` is enabled and Telegram permissions and API quotas allow it.
