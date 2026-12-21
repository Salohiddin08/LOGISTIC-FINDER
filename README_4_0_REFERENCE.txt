LOGISTIC FINDER PRO 4.0
Windows 10/11 x64 • ATI.SU + Telegram • Uzbekcha • Liquid Glass • AI'siz
===================================================================

MUHIM: Ushbu ZIP — dastur manbasi va Windows EXE build paketi.
Ushbu muhit Linux, shu sabab Windows EXE bu yerda yig'ilmagan.
Bitta Windows kompyuterda Build_EXE.cmd ishga tushirilgach,
dist\Logistic_Finder_PRO_4_0.exe hosil bo'ladi. Faqat shu EXE'ni
qolgan kompyuterlarga tarqatish rejalashtirilgan. PyInstaller
Windows buildi Windowsda bajariladi; 40 ta nishon kompyuterga
Python yoki Ollama o'rnatilmaydi. Windows EXE va DPAPI haqiqiy
Windowsda sinovdan o'tkazilishi kerak.

4.0 — PREMIUM ISH MAYDONI (birinchi bosqich)
- Bosh sahifa: haqiqiy ilova statistikasi, ATI va Telegram xizmat
  holatlari, tezkor qidiruv va shablon tugmalari.
- Original procedurali 3D kabina, yarim tirkama, shassi va
  g'ildiraklar. Internetdan model yoki JavaScript kutubxonasi
  yuklanmaydi. Canvas 2D perspektiv/proyeksiya usulida 3D
  koordinatalarni chizadi (fotorealistik tayyor 3D asset emas).
  Model sichqoncha bilan sudrash, klaviatura o'qlari va tugmalar
  orqali aylantiriladi; sahifa scrolli ham burchakni o'zgartiradi.
  U doimiy animatsiya qilmaydi; faqat harakat, resize yoki
  qisqa o'tish paytida chiziladi. Boshqa tab/hidden sahifada
  frame bekor qilinadi. «Tezlik rejimi» scroll va animatsiyani
  to'xtatadi, statik model va qo'lda burish saqlanadi.
  Tizimning reduced-motion sozlamasi ham hurmat qilinadi.
- ATI.SU va Telegram menyulari alohida ochiladigan guruhlar.
  ATI yuklari, mashinalari, tekshirilgan yuklari, sozlamalari;
  Telegram yuklari, mashinalari, guruhlari va matn importi.
  Eski qidiruv, shablon, saralash, stavka va kartochkalar saqlangan.
- «ATI · Tekshirilgan yuklar» — joriy ruxsatli sessiyada tekshiruvdan
  o'tgan yuklarning alohida 60 talik ro'yxati. Yuk nomi yoki firma
  bo'yicha qidirish mumkin. Asosiy yo'nalish filtri o'zgarmaydi.
  Kontakt faqat tanlangan yuk uchun olinadi; ATI kartochkasiga
  o'tish, shablon qilish, mashina topish tugmalari ishlaydi.
  Alohida tab yangi ATI yuk so'rovini majburan takrorlamaydi;
  umumiy snapshotdan foydalanadi. ATI tokeni ruxsati/holati saqlanadi.
- Stavka kartochkalari: har bir QQS bilan/QQSsiz/naqd stavka
  alohida; RUB asl qiymati, CBU bo'yicha taxminiy USD; faqat
  ATI marshrut masofasi > 0 bo'lsa RUB/km va USD/km.
  Masofa 0 yoki noma'lum bo'lsa kilometr narxi chiqarilmaydi.
  To'lov sharti: avans foizi, tushirishda yoki kechiktirilgan
  to'lov, torg; faqat API qaytargan ma'lumot. QQSning foizi
  API'dan olinmaganligi uchun ixtiro qilinmaydi.
  Rasmiy API: https://ati.su/developers/api/loads/search/
- Telegram stavkalari eski asl hisoblash usulida qoladi.
  16 parser, 54 ATI/FX, 4 startup testi va JS fixture/scene
  testlari offline muhitda ishlaydi. Jonli ATI akkaunti,
  Windows EXE va real Chrome to'liq UI sinovi alohida bajarilishi kerak.
- Bu 4.0 ning birinchi bosqichi. Markaziy server/DRF, PostgreSQL,
  Redis, foydalanuvchi login/register, admin panel va litsenziya
  tizimi hozircha qo'shilmagan. Lokal Python backend saqlangan;
  qayta yozish va asossiz parol/token tarqatish yo'q.

3.7 — JOY NOMLARI VA ANIQ YO‘NALISH
- ATI yuk va mashina tabidagi Qayerdan / Qayerga maydonlarida
  ikki belgi yozilgach, 350 ms kutish bilan avtomatik ro'yxat
  ochiladi. Mahalliy ATI lug'ati birinchi, rasmiy ATI autocomplete
  keyin ishlaydi. Shahar, viloyat, mamlakat alohida belgilanadi.
- Ruscha va lotincha nomlar, mashhur o'zbekcha nomlar,
  masalan «ozbe», «moskva ob», «toshkent», hamda yaqin imlo
  variantlari taklif qilinadi. Noma'lum nom to'qilmaydi.
  To'liq lug'at va natija ATI ruxsati/ulanishiga bog'liq.
- Joyni ro'yxatdan tanlang. Qidiruv ATI ID bo'yicha: shahar
  faqat shu shahar; viloyat faqat shu viloyat; mamlakat faqat
  shu mamlakat. A va B alohida tekshiriladi; radius faqat
  koordinatasi ma'lum shahar uchun foydalanuvchi tanlasa ishlaydi.
- Tanlangan manzil tahrirlanganda eski natija o'chadi,
  eski javob yangi qidiruvga qo'shilmaydi. Faqat aniq moslar
  ko'rsatiladi; boshqa yo'nalish namunasi olib tashlandi.
  Tozalash tugmasi barcha ruxsatli yuklarni qaytaradi.
- Maxsus va yosh bo'yicha cheklangan yuklar operatsion
  qidiruvga kiritilmaydi. 3.6 kartochka va shablon funksiyasi,
  3.5 tezlik optimallashtirishlari saqlangan.

3.6 — ATI KARTOCHKASI VA SHABLONLAR
- ATI yukini tanlang va «ATI’da yukni ochish» tugmasini bosing.
  Yukning API qaytargan cargo_id UUID identifikatoridan
  https://loads.ati.su/loadinfo/{cargo_id} havolasi yasaladi.
  ATI saytida alohida tab ochiladi; token URLga qo'shilmaydi.
  Kartochka o'chirilgan yoki akkauntga ruxsat berilmagan bo'lsa,
  uni ochish ATI saytining mavjud ruxsatlariga bog'liq.
- Yuk tafsilotida «Shablon qilish» tugmasi: ATI yoki Telegram
  yukidan tahrirlanadigan e'lon tayyorlanadi. «Shablonlar» tabi
  qo'lda yangi e'lon tuzish uchun ham ishlaydi.
- Yo'nalish, yuk nomi, kuzov, vazn, hajm, sana, mashinalar soni,
  masofa, yuklash usuli, stavka, avans va harorat mavjud bo'lsa
  olinadi. Noma'lum maydonlar bo'sh qoladi. Til — ruscha (default)
  yoki o'zbekcha; yukning asl nomi avtomatik tarjima qilinmaydi.
- Asl stavka va mavjud bo'lsa USD ekvivalenti tanlanadi.
  USD konvertatsiyasi taxminiy; asl RUB qiymati saqlanadi.
- Dispetcher o'z telefon raqamini yoki Telegram username'ini
  kiritadi; sessiya davomida keyingi shablonda qoladi.
  Asl e'lonning kontakti, izohi va manba havolasi shablonga
  avtomatik ko'chirilmaydi. Havola alohida ko'rsatiladi.
- «Shablonni nusxalash» bilan e'lon almashuv buferiga o'tadi.
  Dastur e'lonni avtomatik yubormaydi. Shablon diskka yozilmaydi;
  ATI tokeni o'chirilganda yoki almashtirilganda ATI shabloni tozalanadi.
- Yuk va mashina natijalari, firma mezonlari, API ruxsatlari,
  oldingi baza va 3.5 optimallashtirishlari saqlanadi.

3.5 — TEZLIK VA OPTIMALLASHTIRISH
- ATI yuk qidiruvi barcha tekshirilgan e'lonlarga ishlaydi, lekin
  ekranga 60 ta/sahifa yuboriladi. Oldingi/Keyingi tugmasi
  mahalliy ishlaydi, qo'shimcha ATI so'rovini yubormaydi.
- O'zgarmagan filtr natijasi xotirada qayta ishlatiladi.
  RUB/USD hisoblash faqat ekranda ko'rinadigan stavkalarga qilinadi.
- Telegram ro'yxati ham 60 tadan chiziladi; katta baza WAL
  read-only ulanish orqali oqim bilan o'qiladi, yozuvni bloklamaydi.
  Filtrsiz qidiruv dastlabki 500 mos xabardan keyin to'xtaydi.
- Fondagi holat yangilanishi 5 s, SQLite statistika keshi 8 s,
  ATI bo'sh holatida ro'yxat 8–10 s. Faol ATI qidiruvi 1.7 s
  progress bilan davom etadi. Yashirin tabda jadval qayta chizilmaydi.
- Auto yangilash: 3/10/15 daqiqa. Oraliq oxirgi to'liq qidiruv
  yakunidan hisoblanadi, qo'lda yangilash har doim mavjud.
- Geografiya va firma tekshiruvi parallel, bitta keyingi sahifa
  oldindan olinadi. ATI so'rov pacing va 429 kutish saqlanadi.
  Ishonch mezonlari, kontakt ruxsati, yuk/mashina ajratilishi o'zgarmadi.
- Ommaviy ATI shahar/kuzov/valyuta lug'atlari mahalliy keshlanadi;
  foydalanuvchiga tegishli ATI yuk/kontaktlar diskka yozilmaydi.
- Kontakt so‘rovi: bir nechta e’lon kontakti uchun bitta ATI firma
  kontaktlari so‘rovi, faqat e’londa berilgan IDlar ko‘rsatiladi.
  Telefon berilmasa aniq xabar; boshqa so‘rov band bo‘lsa navbat
  o‘rniga qayta urinish xabari. Kontakt kutish vaqti ko‘rsatiladi.
- Qimmat ekran blur effekti olib tashlandi; Liquid Glass ranglari
  va gradientlar saqlandi. Tarmoq javob vaqtiga kafolat yo'q.
- 40 ta ish joyida avvalgi tartib: bitta Windows PC'da Build_EXE.cmd,
  so'ng faqat tayyor EXE tarqatiladi. Token va Telegram sessiyasi
  nusxalanmaydi; har bir ruxsatli profil o'z tokenidan foydalanadi.

YANGILANISH (oldingi 3.x foydalanuvchilari)
- Eski dasturni “Dasturni yopish” orqali to‘xtating.
- ZIPni oching. Yangi papkadan ham Build_EXE.cmd ishlaydi.
  Oldingi build venv'ni saqlash uchun yangi papka ichidagi fayllarni
  oldingi loyiha papkasiga nusxalab, bir xil nomlarni almashtiring.
  .build_venv papkasini o‘chirmang. Windows uchun yangi EXE nomi 4_0.
- Windows profilida xavfsiz saqlangan ATI access_token 3.1 da
  avtomatik o‘qiladi; qayta kiritish kerak emas. Token distributivga
  kiritilmaydi. 40 ta kompyuterda har bir ruxsatli kontakt alohida
  Windows profilida o‘z tokenini saqlaydi.
- ATI yuklarni fonda barcha mavjud sahifalardan tekshiradi;
  API 10 000 e’lon/snapshot cheklovi saqlanadi. Qidirish tugmasi
  fondagi jarayonni kutmaydi. Qidirish va diagnostika joriy
  sahifaga qadar tekshirilgan e’lonlar bo‘yicha darhol yangilanadi.
- Belarus → O‘zbekiston hamda Rossiya/MDH orasidagi xalqaro
  yo‘nalishlar qo‘llanadi. “Faqat Rossiyadan” filtri ham bor.
- Transport qidiruvi fondagi yuklarni kutmaydi; shahar, viloyat
  yoki mamlakat ATI lug‘atidan tanlanadi. Kuzov endi bitta odatiy
  yopiladigan tanlov, yukdan kelgan bir nechta mos kuzov alohida
  kombinatsiya sifatida saqlanadi.
- 16 parser/database, 54 ATI/FX, 4 startup test + Node DOM fixture + 3D geometriya sinovi
  o‘tdi. Bular haqiqiy ATI akkaunt/Windows vizual sinovi emas.
  Node faqat ixtiyoriy developer testi uchun (app/tests_ui.cjs).
  Build_EXE.cmd va tayyor EXE Node talab qilmaydi.

STARTUP TUZATISHLARI (3.1.1 dan saqlangan)
- Eski 3.0/3.1 EXE fonda turganda yangi EXE jim yopilib ketishi
  mumkin edi. 3.3 bu holatni aniqlaydi va xabar beradi.
  3.3 yana ochilsa, faol mahalliy sahifa qayta ochiladi.
- Muammo bo‘lsa, Windows xabari va xavfsiz startup.log yoziladi:
  %LOCALAPPDATA%\TruckFinderPRO\startup.log
  Logga ATI tokeni, Telegram paroli va maxfiy mahalliy URL yozilmaydi.
- EXE ishga tushganda brauzer avtomatik ochiladi. Agar brauzer
  ochilmasa, mahalliy manzil faqat Windows xabarida chiqadi.
- Build_EXE.cmd yangi EXE'ni yig‘ib bo‘lgach, --self-test bilan
  haqiqiy yig‘ilgan EXE'ni tekshiradi: modullar, HTML, vaqtinchalik
  SQLite va mahalliy HTTP. ATI yoki Telegram akkauntga ulanmaydi.
  Build xatosi chiqsa, startup.log ni tekshiring.
- Windowsda qayta build va jonli akkaunt sinovi shu muhitda
  bajarilmagan. Boshqa kompyuterlarda Python o‘rnatish kerak emas.

3.2 DAN SAQLANGAN: QIDIRUV VA PROGRESS
- ATI · Yuklar yangi moslashuvchan, quyuq Liquid Glass paneli.
  Qayerdan/qayerga mamlakat, shahar, viloyat; ATI lug'atidan
  shahar va radius (km, geografik to'g'ri chiziq) tanlanadi.
  Vazn, hajm, sana oralig'i, yuk nomi, bir nechta kuzov,
  yuklash usuli, yuk turi, to'lov, masofa, yangilik va
  gabarit/firma filtrlari. API maydon bermasa, shu parametr
  bo'yicha mosligi tasdiqlanmagan e'lon chiqarilmaydi.
- Odatiy hudud: barcha ruxsatli yo‘nalishlar; Rossiya/MDH xalqaro, alohida MDH ichki
  va xalqaro, O'zbekistonga va barcha ruxsatli yo'nalishlar bor.
  "Barcha ruxsatli yo‘nalishlar" faqat yopiq maydonchalardagi
  ishonch filtridan o'tgan natijalar; ATI birjasining to'liq bazasi emas.
- "Yuklarni topish" hozirgi tekshirilgan keshni filtrlaydi.
  "ATI’dan yangilash" yangi API tekshiruvini boshlaydi. Auto
  yangilash fon rejimida ishlaydi. Yuklar kelishi bilan natijalar
  yangilanadi, barcha sahifalar tugashini kutish shart emas.
- To'liq ekran progress: olingan xom e'lon, tekshirilgan
  sahifa, jami, mos natija, ishlayotgan bosqich, o'tgan vaqt,
  taxminiy qolgan vaqt. ETA tekshirilgan sahifalar tezligidan
  hisoblanadi; birinchi sahifa tekshirilmaguncha noma'lum.
  "Fonda davom ettirish" ekranni yopadi, yuklashni emas.
  "To‘xtatish" joriy tarmoq so'rovi tugagach ishlaydi.
- Shahar/mamlakat/viloyat va kuzov lug'atlari, firma tekshiruvi
  paketlab olinadi; ochiq geografik lug'at uchun 7 kunlik disk
  keshi, bir sessiyada topilmagan ID uchun qayta so'rov kamayadi.
- Qaysi sababdan e'lon o'tmagani: geografiya, hudud, eskirgan,
  stavka so'rovi, firma ma'lumoti, reyting, pretenziya, ЧС,
  tasdiq va boshqa xavf belgisi. Ishonch mezonlari pasaytirilmagan.
- Mavjud Windows startup log/self-test, alohida yuk/mashina
  tablari, Telegram va eski baza saqlangan. Build skriptidagi
  noto'g'ri Python versiya yozuvlari to'g'rilandi.

3.3 (tarixiy): REAL E’LONLAR VA KONTAKTLAR
- 3.2 skrinshotida 100 ta tekshiruvdan 44 ta stavka so‘rovi chiqarilgan,
  56 ta ishonchli yuk esa tanlangan Rossiya → MDH hududidan tashqari.
  Endilikda default hudud barcha ruxsatli yo‘nalishlar. Qidirish
  shartlari saqlanadi; 0 ta mos bo‘lsa, boshqa tekshirilgan yuklar
  3.3 da namuna sifatida ko‘rsatilgan; 3.7 da bu xatti-harakat olib tashlandi. Barcha tekshirilgan yuklar tugmasi filtrlarni aniq
  tozalaydi. Yo‘nalish hisoblari ko‘rinadi. 56 ta yukni mos deb
  hisoblamaydi. API’da Rossiya → Toshkent yuk yo‘q bo‘lsa, to‘qimaydi.
- Rossiya, Russia, Toshkent, Tashkent va ruscha nomlar bilan
  lokal qidiruv; radius kerak bo'lmasa Topish tugmasi shart emas.
  Rasmiy geografik IDlar keshlangan bo‘lsa tezda foydalanadi.
- Har tekshirilgan sahifa darhol chiqadi. Keyingi bitta sahifa
  oldindan fonda olinadi; bitta skip=0 snapshot saqlanadi,
  dastur ichidagi ATI mijozlari bitta so‘rov pacing/429 pauzasi
  bilan ishlaydi. Server yoki internet vaqtini kafolatlamaydi.
- Ixtiyoriy kuzov/valyuta va viloyat lug'ati vaqtinchalik xatoda
  har sahifada takroran so‘ralmaydi; kuzovni qayta olish tugmasi bor.
- Birinchi tekshirilgan yuk paydo bo‘lganda to‘liq ekran yuklash
  oynasi avtomatik yopiladi. Fondagi progress va ETA yangilanadi.
- E’lonni tanlang: kontakt avtomatik alohida API so‘rovi bilan
  olinadi. Navbatdagi sahifani kutmaydi. Telefon yoki ism faqat
  ATI ruxsat bilan qaytargan ma’lumot. Kontakt ID bo'lmasa yoki
  403/402 bo'lsa, aniq holat chiqadi. Olingan kontakt qisqa muddat
  xotirada, diskka yozilmaydi; kontakt olish ommaviy bajarilmaydi.
- 3.2 dagi .build_venv mavjud bo‘lsa shu papkaga yangi fayllarni
  ko‘chiring (oldindan zaxira oling); Build_EXE mos o‘rnatilgan
  kutubxonalarni tekshiradi va pip yuklashni takrorlamaydi.
  Kerak bo‘lsa timeout 90 soniya, 3 qayta urinish.
- 55 Python testi va UI mock testi Linuxda muvaffaqiyatli.
  56+44 skrinshot stsenariysi, lotincha qidiruv, kontakt
  keyingi sahifa yuklanayotganda, kontakt ruxsat xatosi va
  ixtiyoriy lug‘at timeout takrorlanmasligi alohida testlangan.
  Jonli ATI akkaunti va Windows EXE sinovi bajarilmagan.

3.4: RUB → USD AVTOMATIK STAVKA
- Yuklar va transportda RUB stavkalari taxminiy USD ekvivalentida
  ko‘rinadi. Asl RUB summasi qavsda, QQS bilan, QQSsiz va naqd
  stavkalari alohida. Asl yuk qiymatlari va Telegram matni o‘zgarmaydi.
- Kurs manbasi: O‘zbekiston Markaziy bankining rasmiy JSON API.
  https://cbu.uz/uz/arkhiv-kursov-valyut/json/
  USD = RUB summa × (RUB uchun UZS kursi / nominal) /
  (USD uchun UZS kursi / nominal). Har ikki kurs bir xil amaldagi
  sanadan olinadi. Bu rasmiy hisob-kitob ekvivalenti, real bank
  ayirboshlash/bitim kursi emas.
- Kurs fonda so‘raladi; har soatda yangilanadi. Xatoda 2 daqiqadan
  keyin qayta urinadi. Sarlavhada 1 USD ≈ RUB kursi va amal qilish
  sanasi, kerak bo‘lsa saqlangan kurs belgisi ko‘rinadi.
  "Kursni yangilash" tugmasi bor. Faqat tekshirilgan so‘nggi 7
  kalendar kun ichidagi kurs keshdan ishlatiladi, sanasi bilan.
  Yaroqli kurs yo‘q bo‘lsa konvertatsiya qilinmaydi.
- Valyuta kodi ATI rasmiy valyuta lug‘atidan aniqlanadi, IDni
  taxmin qilish yo‘q. USD miqdori o‘zgarmaydi; EUR, UZS, boshqa
  valyutalar konvertatsiya qilinmaydi. Valyutasi noma’lum
  e’lon USD deb belgilab yuborilmaydi.
- Telegram e'lonlari va Stavkalar tabidagi aniq RUB miqdorlari
  ham USD ekvivalenti bilan chiqadi. Asl valyutalar va yuk/mashina
  statistikasi alohida; boshqa valyutalar bilan median aralashtirilmaydi.
- Faqat ommaviy RUB/USD kurs qiymatlari alohida lokal keshdagi
  cbu_rub_usd_cache.json faylida saqlanadi. CBUga ATI kaliti yoki
  yuk, kontakt, Telegram ma’lumotlari yuborilmaydi.
- Yangi tashqi Python kutubxonasi kerak emas. 3.3 papkasidagi
  .build_venv ni saqlang, yangi arxiv ichidagi fayllarni ko‘chiring
  va Build_EXE.cmd ni ishga tushiring.
- 61 ta Python testi va JS UI testi Linuxda o‘tdi; testdagi
  1 USD = 80 RUB — faqat sun'iy test kursi, joriy kurs emas.
  Jonli CBU/ATI ulanishi va Windows EXE bu muhitda sinovdan o‘tmagan.

1. BIR MARTA EXE YIG'ISH
- ZIP arxivni butunlay Extract All qiling, ichidagi faylni arxivdan
  to'g'ridan-to'g'ri ishga tushirmang.
- Faqat build kompyuterida Windows 64-bit Python 3.13 (yoki 3.12),
  Tkinter va internet bo'lsin. Python 3.15 majburiy emas.
- Build_EXE.cmd faylini oching. Kutubxonalar o'rnatiladi,
  parser va ATI fixture testlari ishlaydi, bitta EXE yig'iladi.
- Tayyor fayl: dist\Logistic_Finder_PRO_4_0.exe
- Muqobil: toza manbani o'zingizning GitHub repozitoriyingizga
  yuklab, Actions → Build Logistic Finder for Windows → Run workflow.
  Ish tugagach, Artifacts → Logistic_Finder_PRO_3_6_Windows.
  Repozitoriyga maxfiy kalit, sessiya yoki lokal baza joylamang.
  Workflow shu yerda GitHub yoki Windowsda ishga tushirilmagan.

2. 40 TA KOMPYUTERGA TARQATISH
- Avval bitta toza Windows 10/11 x64 kompyuterda EXE ni sinang:
  ochilishi, token kiritish, yopiq maydoncha yuklari, demo,
  haqiqiy mashina ruxsati, Telegram login, eski baza va qayta ochish.
- Keyin EXE'ni USB fleshkadan ish kompyuterlariga nusxalang.
  Administrator kerak emas. Har bir dispetcher o'z Windows profilida
  EXE ni ochadi. Odatdagi brauzerda 127.0.0.1 lokal UI ochiladi.
  Bu lokal dastur, ommaviy sayt emas.
- Boshqa kompyuterga token, Telegram config.json/session, SQLite,
  2FA yoki login kodlarini ko'chirmang.
- Har bir dispetcher ATI.SU kontaktiga tegishli ruxsatli token bilan
  kiradi. ATI litsenziyalari va limitlari akkaunt bo'yicha saqlanadi.
- Dasturda 40 dona EXE ishga tushirishga maxsus aktivatsiya cheklovi
  qo'yilmagan. Markaziy 40-o'rinli litsenziya serveri mavjud emas.
- Har kompyuterdagi Telegram bazasi alohida; jamoa sinxronizatsiyasi yo'q.
- Windows SmartScreen ogohlantirishi chiqsa, tashkilotning IT
  xavfsizlik tartibi bo'yicha faylni tekshiring (EXE imzolanmagan).
- Eski Truck Finder oynalarini oldin yoping. Dasturni menyudagi
  "Dasturni yopish" tugmasi orqali to'liq to'xtating.

3. ATI TOKEN VA RUXSAT
https://ati.su/developers/tokens/
https://ati.su/developers/auth/auth/
- Dastur ichida ATI · Sozlamalar → access_token maydoniga
  o'zingizga tegishli amaldagi Bearer access_token kiriting.
  Bu client_id yoki client_secret o'rni emas.
- Maxfiy ma'lumot chatda tarqalgan bo'lsa, ATI orqali yangilang.
- "Windowsda xavfsiz saqlash" yoqilsa, token Windows DPAPI
  current-user himoyasi bilan %LOCALAPPDATA%\TruckFinderPRO\ati_access_token.dpapi
  fayliga shifrlanib saqlanadi. O'chirilsa, faqat dastur xotirasida.
  Linux manba testida ham faqat xotira rejimi ishlaydi.
- Tokenni EXE, Git, log yoki umumiy SQLite bazasiga yozmang.
- "Ulanishni tekshirish" yuklar va haqiqiy transport API holatini
  mustaqil tekshiradi. Xato bo'lsa bir-biriga ta'sir qilmaydi.
- Haqiqiy transport qidiruvi pullik ruxsat talab qiladi.
  https://ati.su/developers/api/trucks-search-api/
  ATI.SU savdo bo'limi orqali tegishli API ruxsatini oling.
- Demo: ATI · Mashinalar → shaharlarni ATI lug'atidan tanlang
  → Demo (faqat sinov) → Qidirish. Demo real ma'lumot emas;
  unda haqiqiy aloqa ko'rsatilmaydi. Ruxsat xatosida yashirin
  Demo rejimiga o'tilmaydi.
- Access token bilan jonli API so'rovlari bu buildda bajarilmadi.
  Integratsiya hujjatlardagi schema asosida mock test qilingan.

4. YUK TOPISH
ATI · Yuklar — faqat ruxsatli yopiq maydonchalar
GET /gw/search_loads/integration/v1/loads/search/by-boards
https://ati.su/developers/api/loads/search/
- Rossiya va MDH konfiguratsiyadagi mamlakatlar orasidagi xalqaro
  yo‘nalishlar (RU, UZ, KZ, KG, TJ, TM, BY, AM, AZ, MD).
  Manzil yoki jo‘nash mamlakatini matn bilan ham filtrlash mumkin.
  O‘zbekiston, faqat Rossiyadan va barcha xalqaro MDH filtrlari bor.
- E’lonlarni barcha sahifalarga (100 tadan) fonda tekshiradi.
  Ko‘rilgan/umumiy e’lon soni va rad etish sabablari ko‘rsatiladi.
  API 10 000 va 15 daqiqalik snapshot chekloviga ega.
- Qidirish joriy natijalarni filtrlashni darhol boshlaydi;
  ATI’dan yangilash fon yuklashini boshlaydi. To‘xtatish joriy
  so‘rov tugagach ishlaydi; Davom ettirish qolgan sahifalarni oladi.
- Avtomatik yangilash brauzer ochiq va oldingi tekshiruv tugaganida
  3 daqiqalik intervalda ishlaydi. 429 qaytsa, limit sababi
  ko‘rsatiladi; token va ruxsat xatosi bo‘sh natijaga yashirilmaydi.
- cargo_id bo'yicha yangilanadi; kelgan eski versiya yangisini bosmaydi.
  Stavka so'rovi (route.loading.dates.type yoki payment.type rate-request)
  va eskirgan yuklar chiqariladi. Xavfli yuklar chiqarib tashlanadi.
- Yuk egasiga tegishli ATI ID, reyting, nom, vazn, kuzov,
  yuklash sanasi, stavka valyutasi va mavjud kontaktlar.
  Yuklar API odatda faqat kontakt ID qaytaradi; kerak bo'lsa
  e’lonni tanlash bilan ruxsatli kontakt API avtomatik chaqiriladi.
  Natija yoki ruxsat xatosi tafsilotlarda ko‘rsatiladi. API bermagan telefon to'qib chiqarilmaydi.
- Yukni tanlang → "Shu yukga mashina topish" → transport tabiga
  jo'nash/manzil, kuzov, minimal vazn, hajm va sana o'tadi.
  Ma'lumot yetishmasa maydonni qo'lda to'ldiring.

5. ISHONCH FILTRI
- ATI firmalar /v1.0/firms/summaries: score > 4.5, claims_count=0,
  leveled_claims_count=0, ATI reytingida musbat o'rin yoki
  passport tasdiqlash balli. ATI rasmiy reytingiga tasdiqlangan
  akkauntlar kiritiladi.
- /scrolls/v1/firms — foydalanuvchi kira oladigan qora (type=2)
  ro'yxatlar. Agar ro'yxat yoki firma ma'lumotini tekshirishga
  ruxsat bo'lmasa, ishonchli natija ko'rsatilmaydi.
- Bu global firibgarlik bazasi emas. Hamma qora ro'yxatlarni yoki
  yopilgan pretenziyalar tarixini API orqali kafolatlab bo'lmaydi.
- Qora ro'yxat va firma reputatsiyasi yangilash vaqtida tekshiriladi;
  firma ma'lumoti 3 daqiqa keshlanadi. Kontakt so'rashda
  qayta tekshiriladi. Ma'lumotlar yetishmasa natija rad etiladi.
- ATI haqiqiy transport API natijasi: aniq tanlangan shahar/viloyat/mamlakat, kerakli
  kuzov, minimal vazn/hajm, sana intervali va kompaniya mezonlari.
  Dublikat truck_id bo'yicha bir marta ko'rsatiladi.
- Demo alohida. Real natijada mashina haqiqatan bo'sh ekanligini
  dastur kafolatlamaydi. ATI pasportini ochib, transport mavjudligi,
  aloqa, hujjat, yuklash va shartlarini tasdiqlang.

6. TELEGRAM
- Eski config.json va telegram.session shu Windows profilida bo'lsa,
  qayta ishlatiladi; umumiy paketga shaxsiy kalitlar kiritilmagan.
- Telegramga kirish oynasida o'zingiz foydalanishga ruxsatli
  API ID/API HASH, telefon, kod va talab bo'lsa 2FA kiriting.
- Faqat ruxsat berilgan logistika guruhlari va kanallarni tanlang.
  Tarixni yuklash yoki jonli kuzatish. Hech qanday avtomatik
  yuborish, guruhga qo'shilish yoki shaxsiy chat o'qish yo'q.
- Telegram yuk va transport e'lonlari ATI'dan ajratilgan.
  AI ishlatilmaydi. Noma'lum e'lonlar "Aniqlanmagan"ga kiradi.
- Eski 15 ta yuk/mashina chalkashligi uchun regression testlari mavjud.
- Oldingi v2/index_v2.sqlite3 qayta tahlil qilinadi va mavjud bo'lsa
  CRM yozuvlari + qidiruv tarixi ko'chiriladi. Agar bitta xabar bir nechta
  e'longa bo'linsa, eski CRM yozuvi birinchi saqlangan variantga o'tadi.
  Oldingi baza o'z holicha saqlanadi; 2.8 bazasi mavjud bo'lsa ishlatiladi.
- Oldingi AI suhbatlar ko'chirilmaydi. Maxsus yoki aralash e'lonlar
  operational natijaga chiqmaydi; parser hamma shahar va tilni
  100% tushunishi kafolatlanmaydi.

7. SAQLASH VA MAXFIYLIK
%LOCALAPPDATA%\TruckFinderPRO\index_v28.sqlite3
%LOCALAPPDATA%\TruckFinderPRO\config.json
%LOCALAPPDATA%\TruckFinderPRO\telegram.session
%LOCALAPPDATA%\TruckFinderPRO\ati_access_token.dpapi
- ATI yuk va mashinalar keshidagi ruxsatli ma'lumotlar faqat
  dastur xotirasida, token almashtirilganda tozalanadi.
- HTTP server faqat 127.0.0.1 random port, maxsus sessiya manzili,
  Origin tekshiruvi bilan ishlaydi. Lokal brauzer manzilini
  boshqalarga yubormang.
- Boshqa Windows profili tokenni o'qiy olmaydi; Windows joriy
  foydalanuvchisi va uning kompyuter xavfsizligi muhim.

8. SINOV HOLATI
- 16 parser/SQLite regression, 35 ATI fixture/migratsiya,
  4 startup regression test (Linuxda 55 ta o‘tdi; Windowsda
  subprocess sinovi o‘rniga build qilingan EXE self-test ishlaydi).
- Lokal HTTP va JavaScript sintaksisi/DOM mock testlari.
  2610 ta e’lonli fixture oxirgi sahifani topdi; parallel
  transport qidiruvi, Belarus va kuzov tanlovi tekshirildi.
  Vizual brauzer testi va Windows oyna sinovi bajarilmagan.
- Haqiqiy ATI akkaunti, haqiqiy transport litsenziyasi,
  Windows DPAPI, Windows EXE build, Telegram jonli ulanishi sinovdan
  o'tkazilmagan. Fixture ma'lumotlari haqiqiy yuk/mashina emas.
- Source kod: app/; testlar tests.py va tests_ati.py.
- PyInstaller hujjati: https://pyinstaller.org/en/stable/

Keyingi bosqich: saqlangan yo'nalishlar, bildirishnoma sozlamalari,
markaziy "Kim ishlayapti?" CRM va jamoa uchun ruxsatli server.
