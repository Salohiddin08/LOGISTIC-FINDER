# Logistic Finder PRO 5.0 · Obuna moduli

## Tariflar

| Tarif | Narx | Muddat | Ruxsat |
|---|---:|---:|---|
| FREE TRIAL | 0 UZS | Aynan 24 soat | PRO bilan bir xil, har akkauntga bir marta |
| ATI BASIC | 29 000 UZS | 30 × 24 soat | ATI yuklar/mashinalar, qidiruv, filtr, ATI sozlamalari |
| LOGISTIC PRO | 49 000 UZS | 30 × 24 soat | BASIC + Telegram, tekshirilgan yuklar, shablonlar, stavkalar, kengaytirilgan bo'limlar |

Yangi obuna narxlari admin orqali o'zgartiriladi. Faollashtirilgan tarifning tugash sanasi narx o'zgarganda o'zgarmaydi. Barcha vaqtlar serverda UTC millisekundlari sifatida saqlanadi, foydalanuvchiga mahalliy vaqt ko'rsatiladi. Trial va pullik muddat kalendar oy emas, aniq 24 yoki 720 soat. Server soati sinxronlangan bo'lishi shart.

## Arxitektura

- Mavjud `app/bootstrap.py` → `app/app.py` loopback HTTP server → `app/ui.html`. Windows EXE ichida lokal HTML va Python backend ishlaydi.
- Oldingi `Index`, SQLite, `Monitor`, ATIService, FX, template va 3D sahnasi saqlanadi.
- Yangi `app/license_client.py`: server HTTPS RPC, process xotirasida session bearer; token brauzerga uzatilmaydi. ATI/Telegram tokenlari hozirgacha bo'lgani kabi mahalliy alohida sozlanadi.
- `server/api.py`: FastAPI /v1/rpc, markaziy autentifikatsiya va ruxsat. `server/core.py`: obuna, to'lov, narx, admin, audit, bildirishnoma biznes qoidalari. `server/schema.sql`: qo'shimcha versiyali SQLite DDL, mavjud subscription DB ma'lumotlarini buzmasdan yangilanadi.
- Modellar: subscription_plans, user_subscriptions, trial_history, payments, subscription_logs, subscription_notifications; users, sessions, payment_quotes, telegram_links/codes.
- `app/subscriptions.js`, `app/subscriptions.css`: UZ/RU va dark/light UI. Ular `ui.html` ichiga ham qo'shilgan (bir faylli EXE uchun). Ushbu manba fayllarni tahrirlaganda `python sync_subscription_ui.py` bajariladi.
- Server yakka instance + bitta SQLite volume uchun yozilgan. 40 ish joyiga mos yo'l, ammo haqiqiy 40 foydalanuvchilik load-test qilinmagan. Bir necha server replica bilan shu DB faylini tarmoq orqali bo'lishmang; katta hajmda PostgreSQL va alohida job workerga migratsiya kerak.

## A. Markaziy server (Linux VPS, TLS)

Haqiqiy server va DNS (subdomen masalan `license.sizning-domeningiz.uz`) tanlang. Ushbu ZIP serverni o'zi internetga joylamaydi. Dasturga serverga chipta sifatida URL kiritiladi, admin paroli yoki ATI tokeni emas.

Docker Compose bilan:

1. VPS'da Docker va Compose mavjud bo'lsin. DNS A/AAAA yozuvini serverga yo'naltiring. Firewall orqali 80/443 oching; 8000 ni tashqariga ochmang.
2. Loyihani serverga ko'chiring, `.env.example` ni `.env` ga nusxalang va LF_DOMAIN ni haqiqiy domen bilan to'ldiring. Bot tokeni va kompaniyangiz tasdiqlagan to'lov ko'rsatmalarini ixtiyoriy qo'shing. `.env` va DB ni ommaga chiqarmang.
3. `docker compose up -d --build`
4. `docker compose exec authority python -m server.cli init-admin --username your_admin`
   Kuchli, kamida 12 belgidan iborat parolni interaktiv kiriting. Parol buyruq yoki ZIP ichida saqlanmaydi.
5. `https://<domen>/health` JSON `{"ok":true}` javobini tekshiring. Caddy sertifikati haqiqiy bo'lishi shart. Serverni DNS/HTTPS to'g'ri ishlamasdan tarqatmang.

Docker bo'lmasa, VPS'da virtualenv yarating, `python -m pip install -r server/requirements.txt`; LF_DB ni doimiy, ruxsati cheklangan papkaga o'rnating; `python -m server.cli init-admin --username your_admin`. Uvicorn'ni 127.0.0.1:8000 da bitta worker bilan systemd orqali ishga tushiring va HTTPS reverse proxy (Caddy yoki Nginx) ortiga qo'ying. Ishlab chiqarishda auto-reload, ochiq /docs va access loglar qo'llanmaydi. Rasmiy HTTPS yo'riq: https://fastapi.tiangolo.com/deployment/https/ .

Server ma'lumotlari va cheklar bitta SQLite faylida shaxsiy saqlanadi. DB/volume, WAL, zaxira va server env fayllari faqat server administratoriga ochiq bo'lsin. Shifrlangan disk, zaxira nusxa, NTP, monitoring, xavfsizlik yangilanishlari, TLS va qayta tiklash sinovi ishlab chiqarishga chiqish shartlaridir. Online backup uchun SQLite backup API yoki serverni to'xtatib volume zaxiralashdan foydalaning; faol WAL DB faylini yakka ko'chirmang.

## B. Windows EXE va 40 ish joyi

1. `app/license_endpoint.json` ni masalan `{"url":"https://license.sizning-domeningiz.uz"}` ga o'zgartiring. Faqat public HTTPS URL. Hech qanday ATI/Telegram token yoki admin paroli yozmang.
2. Bitta Windows 10/11 x64 build PC'da Python 3.13 x64 va internet bilan `Build_EXE.cmd` ni ishga tushiring. 7 bosqich: mavjud kutubxonalar, parser, ATI, startup, subscription test, onefile PyInstaller, EXE self-test.
3. `dist/Logistic_Finder_PRO_5_0.exe` ni avval bitta toza Windows kompyuterda real sinang. Keyin qolgan 40 PC'ga fleshka orqali EXE'ni tarqating. Ular Python o'rnatmaydi.
4. Har bir xodim register/login qiladi. Bir Windows profilidagi eski `TruckFinderPRO` bazasi birinchi server akkaunti bilan bog'lanadi; boshqa odamning tarixini ko'rmaslik uchun boshqa akkauntga o'sha Windows profilida kirish bloklanadi. Admin uchun alohida Windows profili/kompyuterdan foydalaning. Eski SQLite, sozlamalar va tarix o'chirilmaydi. Profilni almashtirishdan oldin ma'lumotlar egasi va zaxira nusxa bo'yicha qaror qiling.
5. ATI token foydalanuvchi o'zining ATI ruxsatlari bilan lokal ATI sozlamalarida kiritiladi. Token avvalgidek DPAPI bilan himoyalangan; ruxsatli yopiq maydoncha va real transport API huquqi saqlanadi. PRO ham ATI'ning tashqi pullik huquqi o'rnini bosmaydi.
6. Login sessiyasi 7 kun amal qiladi yoki logout/blokda tugaydi. Dastur qayta ochilganda login zarur. Serverga aloqa bo'lmasa, himoyalangan funksiyalar yopiladi (offline bypass yo'q). Dark/light va til mahalliy sozlamada saqlanadi.

## C. To'lov jarayoni

- Narxni server beradi, 15 daqiqa davomida serverga bog'langan quote ID ishlatiladi. Chek: JPG/PNG/PDF, 4 MB gacha. Maxsus identifikator va idempotency key; bitta pending so'rov/akkaunt.
- Admin haqiqiy tushgan to'lovni tashqaridan tekshirishi kerak; chek yuklash obunani faollashtirmaydi. Adminning barcha qarorlari sabab bilan auditga yoziladi. Bank/karta operatsiyalari avtomatik bajarilmaydi.
- Faol BASIC yoki PRO uzaytirilsa, mavjud tugash sanasiga 30 kun qo'shiladi. Muddati o'tgan bo'lsa, tasdiqlangan vaqtdan yangi 30 kun boshlanadi. Trialdan pullik tarifga o'tilsa, tasdiqlashdan yangi 30 kun.
- Faol BASIC → PRO: ceil((PRO narxi − BASIC narxi) × qolgan millisekund / 30 kun). Masalan 15 kun qolsa, odatiy narxda 10 000 UZS. Shu muddat saqlanadi. Upgrade tasdiqlanishidan oldin amal qilgan obuna o'zgarsa/tugasa, tasdiqlash bloklanadi va admin to'lovni rad etishi yoki kelishilgan tartibda qayta ishlashi kerak.
- PRO → BASIC downgrade muddati tugagach. Faol obuna bekor qilinsa, ma'lumotlar o'chirilmaydi. Admin grant yangi muddatni belgilaydi; extend mavjud muddatni qo'shadi.
- Pending, Paid, Rejected, Cancelled, Refunded. Refund tugmasi faqat tashqi qaytarim haqiqatda bajarilganda belgilash uchun; u pul o'tkazmaydi va avtomatik obunani bekor qilmaydi. Zaruratda admin alohida cancel/suspend ishlatadi. Oylik tushum joriy UTC oyida hali Refunded bo'lmagan Paid to'lovlar summasi, bu buxgalteriya hisoboti emas.
- Cheklar faqat egasi va administratorning autentifikatsiyalangan receipt RPC orqali yuklanadi. Ommaviy receipt URL yo'q. Fayl formatining signature va hajmi tekshiriladi; PDF yoki rasmni ochishdan oldin xavfsizlik skaneri qo'llang.
- Click/Payme uchun `server/providers.py` provider chegara qatlami bor; ular hali ulanmagan. Kelajakdagi provayderda server webhook imzosi, transaction ID, summa va idempotency tekshirilishi shart. Hozir faqat manual enabled.

## D. Bildirishnomalar

In-app bildirishnomalar avtomatik, server background worker 15 sekundda tekshiradi; UI 5 sekundda state yangilaydi. Muddat tugashi ruxsat so'rovida aynan server vaqti bo'yicha tekshiriladi (workerga bog'liq emas). Trial 1 soat, pullik 3/1 kun, tugashi va to'lov tasdiqlash/rad etish bo'yicha unique event key takrorlanishni oldini oladi. Server offline bo'lgan paytdagi eskirgan eslatmalar qayta yuborilmaydi.

Ixtiyoriy Telegram: server env LF_NOTIFICATION_BOT_TOKEN ni admin o'z botiga sozlaydi. Foydalanuvchi Mening obunam → Telegram bildirishnomalarini ulash → botning shaxsiy chatiga vaqtinchalik /start kodi yuboradi. Ushbu bot faqat obuna bildirishnomalarini yuboradi. Bir martalik kod 15 daqiqa; oldingi xabarlar yuborilmaydi. Telegram timeoutda ikki nusxa yubormaslik uchun noaniq jo'natish qayta urinilmaydi (in-app bildirishnoma saqlanadi). Real bot bilan test ishlab chiqarishdan oldin kerak.

## E. Xavfsizlik va cheklovlar

- Scrypt saltli parol hash, serverda bearer sessionning hash'i, 7 kun session, login/register urinish cheklovi, admin rol tekshiruvi, DB atomik tranzaksiyalar va unique constraints. Parollar hech qachon admin UI'da ko'rsatilmaydi. Manba: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html .
- Lokal server: tasodifiy URL, Host/Origin tekshiruvi, no-store, backend har bir himoyalangan so'rovdan oldin va keyin markaziy access tekshiradi. BASIC Telegram API, rates, parser, favorites, import, verified tab API'sini chaqira olmaydi. ATI BASIC oddiy ATI yuk qidiruvining mavjud trust filterini yo'qotmaydi. Avvaldan ko'rilgan ma'lumot yoki eksportni masofadan qaytarib olib bo'lmaydi.
- Aktiv scan/Telegram background monitoring ruxsat yo'qolganda watchdog orqali 10 sekundda to'xtatiladi; yangi premium API natijasi darhol ruxsat tekshiruvida bloklanadi.
- Admin suspend/cancel/disable markaziy foydalanishni cheklaydi, EXE'ni yoki diskdagi ma'lumotni o'chirmaydi. Oldingi 4.x EXE yoki modifikatsiya qilingan lokal source, Windows admin huquqida o'z ATI/TG hisobiga mustaqil kirishdan mutlaq himoya yo'q. Kuchli SaaS himoyasi uchun keyin biznesga tegishli boshqariladigan ma'lumot API'larini serverga ko'chirish va server-side ATI/TG autorizatsiyasini alohida loyihalash kerak. 
- Trial akkaunt darajasida bir marta; turli akkaunt ortida bir xil real odamligini tasdiqlash uchun alohida ruxsatli identifikatsiya tizimi kerak. Hozir telefon/card yig'ilmaydi.
- Birinchi login legacy data binding; Windows local data yo'q qilinmaydi. Faqat ishonchli serverdan EXE tarqating; kod signing, real Windows compatibility, server penetration/load test va backup restore tekshiruvlari release oldidan bajarilishi kerak.

## F. Test va rivojlantirish

`python -m server.tests_subscriptions` (Python stdlib bilan).
`python -m pip install -r server/requirements.txt`, so'ng `python -m server.tests_http_e2e` (haqiqiy ASGI server + 3 lokal desktop HTTP process).
`cd app`: `python tests.py`, `python tests_ati.py`, `python tests_startup.py`, `node tests_ui.cjs`, `node tests_scene.cjs`, `node tests_subscriptions_ui.cjs`.

Development faqat localhost: `python -m uvicorn server.api:app --host 127.0.0.1 --port 8000`; LF_DEV_HTTP=1 va LF_LICENSE_URL=http://127.0.0.1:8000 ni vaqtincha o'rnating; `python app/bootstrap.py`. Prod: HTTPS majburiy, LF_DEV_HTTP o'rnatmang.

Windows EXE hali ushbu Linux muhitida yig'ilmagan, real ATI/Telegram akkaunt, Click/Payme, 40 PC yuklama, Docker/TLS deploy, real browser screenshot bu muhitda bajarilmagan (Chromium binary mavjud emas). Offline parser, ATI mock test, subscription transaction, HTTP E2E va JS DOM fixture testlari bajarildi. Production use oldidan yuqoridagi checklistni bajaring.
