# Siroj AI Assistant — Multimedia (Northflank + Telegram)

Bu loyihaning Gemini versiyasi **matn, rasm, PDF, ovozli xabar, audio, video, DOCX, XLSX, PPTX, TXT/CSV** ni qabul qiladigan yangilanishidir. Telegram Business (Chat Automation) orqali Sirojga shaxsiy xabar yozgan odamlarga bot yordamchi sifatida javob qaytaradi. AI ekanini yashirmaydi.

## 1. Ulash (Telegram Business bot)

1. @BotFather → `/mybots` → botni tanlang → **Bot Settings → Business Mode → Turn on**.
2. Telegram → **Settings → Telegram Business → Chatbots** → bot username'ini qo'shing va **Reply to messages** ruxsatini bering.
   Telegram 2026-yil may oyidan Business botlarni Premium'siz ham ulashga ruxsat bergan; sizning akkauntingizda bu bo'lim ko'rinmasa, Telegram ilovasini yangilang.
3. Kod GitHub'dagi `main` branchdan Northflank'ga avtomatik deploy bo'ladi (CI/CD yoqilgan bo'lsa); bo'lmasa **Deploy latest** ni bosing.
4. Botga o'z akkauntingizdan `/myid`, `/start`, `/on` yozing.

## 2. Northflank Variables

```env
BOT_TOKEN=...           # BotFather tokeni (faqat Northflank sirlarida)
GEMINI_API_KEY=...      # Gemini API kaliti (faqat Northflank sirlarida)
GEMINI_MODEL=gemini-3.5-flash-lite
OWNER_TELEGRAM_ID=...   # Telegram'dagi shaxsiy ID raqamingiz (/myid)
DB_PATH=/app/data/assistant.db
```

`BOT_PERSONA` bo'lsa saqlanadi, yangilash shart emas. U botning gaplashish ohangini boshqaradi.

**Muhim:** `.env` fayli, tokenlar va kalitlarni GitHub'ga yuklamang. Gemini AI Studio/API uchun yosh va xizmat shartlariga rioya qiling; kattalar bilan bog'liq talablarni chetlab o'tmang.

## 3. Nimalar ishlaydi?

| Yuborilgan xabar | Bot qanday yordam beradi |
|---|---|
| Oddiy matn | Suhbatlashadi, savolga javob beradi |
| Foto / JPG / PNG / WEBP | Rasmdagi matn, masala, grafik va obyektlarni tushuntiradi |
| PDF | Qisqa mazmun, savollarga javob, masalalar |
| Telegram voice (OGG) | Ovozdagi gaplarni tushunib javob beradi (matn bilan) |
| MP3/WAV/M4A/FLAC | Audioni tahlil qiladi (matn bilan) |
| MP4 video / video note | Videoni tushunib javob beradi (matn bilan) |
| DOCX, PPTX | Matnni ajratib mazmunini aytadi (murakkab dizayn to'liq olinmaydi) |
| DOCX, XLSX + sarlavha (izoh) | Izohdagi ko'rsatma bo'yicha **tahrirlab**, yangi fayl sifatida qaytaradi (masalan: «narxni 250 qil», «3-qatorni o'chir», «jadvalga qator qo'sh»). Izoh faqat savol bo'lsa matn bilan javob beradi. Diagramma/rasm/makro bor yoki juda katta fayllar xavfsizlik uchun tahrirlanmaydi |
| XLSX | Jadval kataklaridan matn/son/formulani ajratadi (to'liq diagramma yo'q) |
| TXT, CSV, Markdown | Fayldagi matnni o'qiydi |

**Mumkin bo'lmaganlar:** 10 MB dan katta fayllar; Telegram kontaktlari, jonli joylashuv, zip arxivlar, Telegram'da ko'rinmaydigan maxfiy chatlar. Bot hozir **faqat matnli javob** yuboradi, o'zi audio yoki rasm generatsiya qilmaydi. Bir nechta rasmlar albom sifatida kelsa har birini alohida ko'rib chiqishi mumkin.

## 4. 10 MB limit

Telegram Bot API getFile orqali odatda 20 MB gacha bo'lgan faylni yuklab oladi. Northflank sizdagi 256 MB RAM hisobga olinib, ushbu loyihada **10 MB** limit tanlangan. Yuqori hajmli video va katta PDF'lar alohida server yoki asinxron fayl yuborish mexanizmini talab qiladi. Audio aniqligi va media qo'llab-quvvatlanishi Gemini modeliga bog'liq.

## 5. Sinab ko'rish

1. Telegram'dagi shaxsiy botga `/on` yuboring.
2. Chat Automation ruxsatlari ishlayotganini tekshiring.
3. **Boshqa Telegram akkauntidan** quyidagilarni yuboring: oddiy matn, matematik misol rasmi, bir sahifali PDF, 5–10 soniya voice.
4. Botdan AI yordamchi ekanini bildirib, foydali javob kelishi kerak.
5. `Northflank → Services → siroj-ai-bot → Logs` ni tekshiring. `Media/AI muammo: ...` bo'lsa xatolik klassi va status kodiga qarang. **Log skrinshotida API kalitlari ko'rinmasin.**
6. GitHub commit qilinganidan keyin Northflank yangi deployment ishlayotganini tekshiring (avvalgi container ishlamay qolmasin).

## 6. Xavfsizlik va maxfiylik

- Bot **o'zini AI yordamchi deb tanishtiradi**; Sirojning o'zi bo'lib ko'rinmaydi.
- Telegram orqali kelgan multimedia fayllarini tahlil qilish uchun Gemini API'ga uzatadi. Hujjatlarning matni yoki AI javoblari suhbat kontekstiga ta'sir qilishi mumkin; faylning ikkilik ko'rinishi ma'lumotlar bazasida saqlanmaydi.
- Suhbatdagi odamlar xabar va fayllarini AI tahlil qilishini bilishi kerak. Dastlab faqat ishonchli yoki tanlangan chatlar uchun Chat Automation'ni yoqing.
- Biz odatiy HTTP so'rov loglarini o'chirdik, chunki Telegram URL'da bot tokeni bor. **Avval skrinshotda ko'rinib qolgan tokenlarni BotFather orqali yangilang.**
- `/on`, `/off`, `/status`, `/myid`, `/clear CHAT_ID` va yangi `/resume` buyruqlari mavjud.
- Chatga o'zingiz yozganingiz endi 30 daqiqalik avtomatik pauza qo'ymaydi; bunda Telegram Stop/Start tugmalarini ishlating.
- SQLite uchun Northflank'da `/app/data` persistent volume tavsiya qilinadi; **bitta replica** ishlating.
- Bepul Gemini API limitlari tez tugashi mumkin; video, PDF va audio ko'proq token sarflaydi.

## 7. Xatoliklar

| Holat | Tekshiruv |
|---|---|
| `/status` ishlaydi, lekin auto-reply yo'q | Chat Automation ruxsati, OWNER_TELEGRAM_ID, /on |
| `404` | GEMINI_MODEL ni tekshiring (model mavjudligini Google konsolida tekshiring) |
| `429` | API kvotasi tugagan; keyinroq yana urinib ko'ring |
| `403` | API ruxsati/loyiha sozlamasini tekshiring |
| Hamma faylda xato | media_utils.py va google-genai dependencies deploy bo'lganini tekshiring |
| Ba'zi video yoki audio noto'g'ri | Qo'llab-quvvatlanadigan formatga aylantiring; 10MB dan kichik bo'lsin |

**Mahalliy test:** `python -m unittest discover -s tests -v`. Telegram/Gemini haqiqiy integratsiya testlari faqat real Northflank deploy'dan keyin bajariladi.

## 8. /resume — chat tanaffusini bekor qilish

Botning o'ziga (shaxsiy bot suhbatiga) faqat egasi quyidagilarni yozishi mumkin:

- `/resume` — barcha chatlardagi 30 daqiqalik AI tanaffusini darhol bekor qiladi.
- `/resume CHAT_ID` — aniq bitta chatdagi tanaffusni bekor qiladi (ID ma'lum bo'lsa).
- `/on` — agar avtomatik javob butunlay o'chirilgan bo'lsa, qayta yoqadi.

**Farqi:** bu buyruq faqat Python kodingizdagi `takeover` tanaffusini bekor qiladi. Telegram'da chat uchun **Stop** bosilgan bo'lsa, avval Telegram Chat Automation orqali chatni qayta yoqing. `/resume` eski xabarlarga o'zi avtomatik javob bermaydi; keyingi yangi xabar uchun ishlaydi. Agar siz chatga yana o'zingiz yozsangiz, 30 daqiqalik tanaffus qayta boshlanadi.

## 8. Sirojning vaqtinchalik holati

Botning **o'ziga shaxsiy chatdan** quyidagi buyruqlar yuboriladi:

- `/holat 2h Ish bilan bandman` — ikki soat davomida shu holatni bildiradi.
- `/holat 30m Hozir darsdaman` — 30 daqiqalik holat.
- `/holat Bugun bandman` — muddat ko'rsatilmasa, 2 soat.
- `/holat` — hozirgi holat va qolgan muddat.
- `/holatochir` — qo'lda o'chirish.

Holat eng ko'pi bilan 24 soatga saqlanadi. Shu vaqt ichida Telegram Chat Automation orqali ruxsat berilgan chatlarda bot birinchi yangi javobida holatni e'lon qiladi; suhbatdosh yana so'rasa unga mos javob beradi. Har javobda qayta-qayta holatni takrorlamaydi. Holat muddat tugagach avtomatik ko'rsatilmaydi. Xabar va fayllarni odatdagidek tushunib javob beradi.

**Maxfiylik:** joylashuv, aniq uyqu tartibi yoki shaxsiy xavfsizlikka daxldor holatni yubormang. Masalan, «Darsdaman» yoki «Bandman» deyish yaxshiroq. Botni barcha begonalarga emas, tanlangan chatlarga ulang.


## 8. Tugmali boshqaruv va Telegram Stop/Start

- Telegram'da **botning o'ziga** `/start`, `/menu` yoki `/holat` yuboring.
- Bot bir nechta boshqaruv tugmasini ko'rsatadi: **Ish bilan bandman (2 soat)**, **Darsdaman (30 daqiqa)**, **Boshqa holat yozish**, **Holatni ko'rish**, **Holatni o'chirish**.
- **Boshqa holat yozish** tugmasidan keyin botning o'ziga 1–160 belgili oddiy xabar yuboring: bu holat 2 soat amal qiladi. Boshqa muddat uchun `/holat 4h Matn` buyrug'idan foydalaning.
- Tugmalarni faqat `OWNER_TELEGRAM_ID` ga teng akkaunt boshqaradi.
- Telegram Chat Automation'da bir suhbatdagi **Stop** tugmasi botning o'sha chatga ulanishini pauzaga oladi. **Start** bilan qayta yoqsangiz, bot kelayotgan **keyingi yangi** xabarga odatdagidek darhol ishlov berishi mumkin. Oldin yuborilgan xabarlarga orqaga qaytib javob bermaydi.
- Yangi kodda chatlarga avtomatik 30 daqiqalik mahalliy blok qo'yilmaydi. Shuning uchun **Start** dan so'ng 30 daqiqa kutish yoki `/resume` yozish shart emas. Oldindan bazada saqlangan `takeover` qiymatlari ham hisobga olinmaydi.
- **Eslatma:** Agar global `/off` faol bo'lsa, Chat Automation'da suhbatga Start bosish avtomatik javobni yoqmaydi. Avval botning o'ziga `/on` yozish kerak. API kvotasi, boshqa ruxsat cheklovlari va Telegram xabar yuborish cheklovlari saqlanadi.
- Agar qo'lda suhbatlashayotganda AI aralashmasin desangiz, Telegram chatidagi **Stop** tugmasini bosing. Sizning oddiy xabar yozishingiz endi o'zi 30 daqiqalik pauza qo'ymaydi.


## Telegram pastki Menu tugmasi (faqat egasi uchun)

Northflank yangi deploy bo'lgach, botga `/start` yuboring. Pastdagi Telegram **Menu** tugmasini ochsangiz 5 ta asosiy buyruq ko'rinadi:

- `/holat` — bandman, darsdaman va boshqa vaqtinchalik holatlarni tanlash tugmalari
- `/on` — barcha ruxsat berilgan chatlarda AI'ni yoqish
- `/off` — global avtomatik javobni o'chirish
- `/clear` — barcha AI suhbat xotirasini tozalash uchun tasdiqlash oynasi (Telegram xabarlari o'chmaydi)
- `/status` — AI yoqilganligi, model va limitlarni ko'rish

Agar faqat bitta chat xotirasini tozalash zarur bo'lsa, `/clear CHAT_ID` ishlaydi. Menyu faqat `OWNER_TELEGRAM_ID` egasining bot bilan shaxsiy chatida ko'rsatiladi. Boshqa foydalanuvchilarga boshqaruv buyruqlari ko'rsatilmaydi. Bot'ning oddiy `/start` xabarida ortiqcha holat tugmalari chiqmaydi; ular faqat `/holat` ichida ko'rinadi. Telegram'ning native Stop/Start funksiyasi esa oldingidek mustaqil ishlaydi.

## Xabar tahriri va o'chirilishi bo'yicha OCHIQ bildirishnomalar

Telegram Business Bot API `edited_business_message` va `deleted_business_messages`
hodisalarini qo'llab-quvvatlaydi (hamma chatda kelishi kafolatlanmaydi).

- Botingizga shaxsiy chatdan `/bildirishon` yozing. Bu tugma botning besh buyruqli Menu'siga qo'shilmaydi.
- `/bildirishoff` — bildirishnomalarni to'xtatadi.
- Sukut bo'yicha **o'chiq**. Buyruqlar faqat `OWNER_TELEGRAM_ID` egasiga ishlaydi.
- Agar Telegram botga tahrir/o'chirish haqidagi update'ni uzatsa va shu suhbatda
  javob yuborishga ruxsat bo'lsa, bot faqat egasining botga shaxsiy chatiga bildirishnoma yuboradi. Tahrirlangan xabarning yangi matni ham ko'rsatiladi. Bu maxfiy xabar arxivi emas. Xabar yuborgan odamlarga xabar o'zgarishlaridan xabardor bo'lishingizni ayting.
- **O'chirilgan xabar matni, eski tahrir matni yoki bir marta ko'riladigan media
  nusxasi yig'ilmaydi, saqlanmaydi va tiklanmaydi.** Bir marta ko'riladigan
  mediani avtomatik saqlashni qo'shmadik.
- Ketma-ket bir nechta hodisa 8 soniyalik cheklov sabab bitta bildirishnomaga
  tushishi yoki ayrim xabarlar o'tkazib yuborilishi mumkin.
- Telegram avtomatlashtirishida to'xtatilgan chatlarda bildirishnoma kelmasligi mumkin.
- `/off` bilan bot o'chirilsa, bu bildirishnomalar ham to'xtaydi.

- Tahrir yoki o'chirish hodisasi kelganda bot shu chatning SQLite'dagi AI
  suhbat tarixini tozalaydi: eski matn keyingi AI javobiga tasodifan kirmaydi.
  Bu Telegram'dagi asl chat xabarlarini o'chirmaydi va oldin Google Gemini'ga
  yuborilgan ma'lumotlarni qaytarib olmaydi.

- Bildirishnomalar suhbatdoshga xabar yubormaydi, sizning bot bilan shaxsiy chatingizga keladi. Botga oldin `/start` yuborgan bo'lishingiz kerak.
- Yangi tahrir matni Telegram hodisasidan olinadi; avvalgi yoki o'chirilgan matnni tiklamaydi.

## Foydalanuvchi ma'lumoti va profil havolasi

- Telegram `edited_business_message`da mavjud bo'lsa yuboruvchining to'liq ismi va `@username`ni bot bilan shaxsiy chatingizga chiqaradi.
- `deleted_business_messages` esa yuboruvchini alohida ko'rsatmaydi. Shu sabab chat/suhbatdosh ismi va `@username`ni chiqaramiz, lekin u xabarni kim o'chirganini anglatmaydi.
- Har bildirishnomada **Profilni ochish** tugmasi: username bo'lsa `t.me/username`, bo'lmasa `tg://user?id=...`. Ikkinchisi Telegram privacy cheklovlari sabab har doim ishlamasligi mumkin.
- O'chirilgan xabarlar va bir marta ko'riladigan media yashirin arxivlanmaydi. Bildirishnomalarni olishingiz mumkinligi suhbatdoshlarga aytilishi kerak.


## 2026-11-29 — Rozilik bilan vaqtinchalik xabar arxivi

Bu bo‘lim xabar tahriri/o‘chirilishi haqidagi eski cheklov tavsifini yangilaydi.

- Avval bot egasi shaxsiy bot chatida `/bildirishon` yozadi.
- Xabar yuboruvchi botning o‘ziga `/start`, keyin `/roziman` yozadi. Bot nimalar saqlanishini tushuntiradi; yuboruvchi 10 daqiqa ichida `/tasdiq` yozsagina keyingi xabarlar uchun rozilik faol bo‘ladi.
- Rozilik berilganidan keyin kelgan oddiy matn (2400 belgigacha) va oddiy media uchun Telegram `file_id` 60 daqiqagacha saqlanadi; har yuboruvchidan maksimum 100 ta xabar. Server ma’lumotlarni kamida har ikki daqiqada tozalaydi.
- Shu davrda xabar tahrirlansa, xabarning oldingi nusxasi mavjud bo‘lsa eski va yangi matni egasining bot bilan shaxsiy chatiga keladi. Rozilik bo‘lmasa xabar mazmuni bildirishnomaga qo‘shilmaydi.
- Shu davrda xabar o‘chirilsa, oldindan saqlangan matn va oddiy media `file_id` orqali bot egasiga qayta yuborishga uriniladi; Telegram faylga kirishga ruxsat bermasa yuborilmaydi.
- Yuboruvchi istalgan vaqtda `/bekorqil` bilan rozilikni bekor qilib, o‘ziga tegishli vaqtincha saqlangan nusxalarini tozalaydi. Egasi `/bildirishoff` bilan bildirishnomani o‘chiradi va butun vaqtinchalik arxivni tozalaydi.
- Bir martalik ko‘rish, o‘z-o‘zidan yo‘qoladigan yoki himoyalangan media arxivlanmaydi. Telegram oldin yubormagan yoki arxivga olinmagan xabarlarni tiklab bo‘lmaydi.
- Telegram API faqat ruxsat berilgan biznes chat update’larini beradi. Boshqa suhbatlar yoki Secret Chat xabarlari kuzatilmaydi.
- **Northflank:** yangi Dockerfile `consent_archive.py` faylini containerga qo‘shadi. Python dependency yangilash shart emas. Deploy yakunlangach, bot bilan haqiqiy sinov qiling.


## Tabiiy, bitta tanishtiruv va mos holat — 2026-11-29

- Birinchi javob: **Assalomu alaykum! Men Sirojning AI yordamchisiman.**
  Xabaringizni shu yerga yozib qoldiring — Siroj uni shu suhbatda ko'ra oladi,
  men ham yordam bera olaman.
- Agar yangi holat e'lon qilinishi kerak bo'lsa, shu kirish matnida tabiiy
  uchinchi shaxs shakli qo'llanadi: masalan, **Siroj hozir darsda.**
- Oldindan davom etayotgan chatda holat o'zgarsa, bot qayta tanishtirmay
  faqat holat va suhbat uchun qisqa izoh beradi.
- Gemini bir javobning boshida yana "Salom" yoki "Men Sirojning AI yordamchisiman"
  deb yozsa, qayta takrorlangan kirish gaplari olib tashlanadi; mazmunli
  javob o'zgarmaydi. Takroriy kirish so'zlari AI tarixiga ham saqlanmaydi.
- Noma'lum, qo'lda belgilangan holat matni so'zma-so'z qo'shtirnoqda
  beriladi. Bot foydalanuvchining matnini yangi buyruq deb qabul qilmaydi.
- Barcha oldingi /holat, Menu, Stop/Start, multimedia va rozilik funksiyalari saqlanadi.


## 2026-11-29 — Telegram ovozli xabarni o'qish tuzatishi

- Oldin bot Telegram voice OGG/Opus ovozni bevosita umumiy Gemini savoliga
  qo'shgan, ba'zan model ovozni o'qish o'rniga "eshita olmayman" deb javob bergan.
- Endi OGG/Opus **ffmpeg** yordamida 16 kHz mono WAVga xotirada aylantiriladi.
  So'ng Gemini audio modelga alohida **faqat transkripsiya** so'rovi yuboriladi;
  olingan matn suhbatning asosiy javob modeliga uzatiladi.
- Boshqa media turlari va avvalgi AI javoblari o'zgarmaydi.
- Ovozli xabar uchun maksimal davomiylik **3 daqiqa** (180 sekund), fayl
  hajmi odatiy 10 MB chegarasi ostida bo'lishi kerak.
- Ovoz tushunarsiz yoki API vaqtincha ishlamasa, taxminiy javob o'rniga
  aniq qayta yuborish so'raladi. Ovozning o'zi ham, transkripsiya ham
  SQLite'da yoki alohida fayl qilib saqlanmaydi.
- **Northflank:** yangi Dockerfile ffmpeg o'rnatadi. Ovoz uchun alohida
  modelni belgilash mumkin: `GEMINI_AUDIO_MODEL=gemini-3.5-flash`
  (odatiy qiymat ham shu). `GEMINI_MODEL` matnli suhbatlar uchun o'zgarmaydi.
  Audio uchun qo'shimcha Gemini API so'rovi sarflanishi mumkin.
- Deploydan keyin boshqa Telegram akkauntidan 5–15 soniyalik ovozli
  xabar yuborib ko'ring. Muammo bo'lsa Northflank Logs'dagi
  `Voice transkripsiya muammosi: ... (status=...)` yozuvini tekshiring,
  lekin token yoki maxfiy ma'lumotlarni ulashmang.

## Qo'shimcha funksiyalar (egasi uchun)

Barcha buyruqlar faqat egasiga ishlaydi; ro'yxat: `/yordam`.

| Funksiya | Qanday ishlaydi |
|---|---|
| Muhim xabar | Bot shoshilinch/to'lov/muddat haqidagi xabarni aniqlasa, sizga shaxsiy chatda «MUHIM» xabar yuboradi (bir chatdan 10 daqiqada bir marta). Mijoz ism-telefon qoldirsa «MIJOZ SO'ROVI» keladi |
| Kunlik xulosa | Har kuni 21:00 (Toshkent) dan keyin kim yozgani, muhim va mijoz so'rovlari. `/xulosa` hozir, `/xulosa_off` o'chirish. Faqat 100 belgilik parcha 3 kun saqlanadi |
| `/bilim` | Narx, manzil, ish vaqti kabi ma'lumotlar. Bot faqat shunga tayanadi, bo'lmasa «Siroj o'zi javob beradi» deydi. `/bilim_tozala` |
| `/yodlash` | Topshiriq/eslatma («Aliga ertaga 5 da uchrashuv»), tegishli odam yozganda aytiladi |
| `/kontaktlar`, `/guruh` | Odamni dost / mijoz / notanish deb belgilang, ohang shunga qarab o'zgaradi |
| `/blok`, `/blokochir` | Qora ro'yxat: bot javob bermaydi |
| `/jadval_qosh dars du-ju 09:00-13:00` | Vaqt bo'yicha avtomatik holat («Darsdaman» yoki «Ish bilan bandman»). Qo'lda `/holat` ustun turadi |
| `/ovoz on` | Ovozli xabarga ovoz (va matn) bilan javob. Model: `GEMINI_TTS_MODEL` |
| DOCX/XLSX/PPTX tahriri | Fayl + izohdagi ko'rsatma → tahrirlangan fayl qaytadi |
| Word/Excel yaratish | Rasm/PDF/matn + «Word ga o'tkaz» yoki «ariza yozib, word qilib ber» → tayyor fayl |
| Havola / YouTube | Xabardagi havolaning qisqa mazmuni (Gemini o'zi o'qiydi) |
| `/statistika` | Bugungi so'rovlar, so'nggi 7 kun, muhim/mijoz so'rovlari soni |

Google Calendar bilan bog'lanish yo'q: bo'sh vaqt kerak bo'lsa, `/bilim` ga «Dushanba-juma 14:00 dan keyin bo'shman» kabi yozib qo'ying.
