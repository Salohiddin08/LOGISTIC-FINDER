"""Local rule-based logistics analysis. No network or AI API."""
import re, unicodedata, hashlib
from datetime import datetime, timezone
from difflib import SequenceMatcher
from functools import lru_cache

# A seed vocabulary, not a route allowlist. Search also matches arbitrary raw text.
CITY_DATA = '''Москва|RU|moscow moskva moskiva maskva moskv moskiv moscow
Ташкент|UZ|tashkent toshkent toshknt tashk toshk ташкент тошкент
Минск|BY|minsk
Рига|LV|riga
Солигорск|BY|soligorsk
Термез|UZ|termez termiz
Бекабад|UZ|bekabad bekobod
Брест|BY|brest
Алматы|KZ|almaty almati almaata алмата
Астана|KZ|astana
Шымкент|KZ|shymkent chimkent shimkent чимкент
Нижнекамск|RU|nizhnekamsk nijnekamsk
Бишкек|KG|bishkek
Маньчжурия|CN|manzhouli manchuria manjuriya manchjuriya manchzhuriya манчжурия маньчжурия манчжур маньчжур
Екатеринбург|RU|yekaterinburg ekaterinburg
Алашанькоу|CN|alashankou alashenkou alashenka alash alashankow алашанькоу алашенкоу
Махачкала|RU|makhachkala mahachkala
Сарапул|RU|sarapul
Уфа|RU|ufa
Челябинск|RU|chelyabinsk chelabinsk
Самарканд|UZ|samarkand samarqand самарканд самарқанд
Навои|UZ|navoi navoiy навоий
Ургенч|UZ|urgench urganch
Наманган|UZ|namangan
Новосибирск|RU|novosibirsk
Тула|RU|tula
Тульская область|RU|tulskaya тульская
Энгельс|RU|engels
Смоленск|RU|smolensk
Подольск|RU|podolsk
Раменское|RU|ramenskoye ramenski раменски
Любань||lyuban luban любан
Драхтен|NL|drachten
Душанбе|TJ|dushanbe
Вайен|DK|vejen вайен вейен
Дармштадт|DE|darmstadt
Лодзь|PL|lodz łódź лодзь
Варшава|PL|warsaw varshava
Познань|PL|poznan
Гомель|BY|gomel
Бобруйск|BY|bobruisk
Слуцк|BY|slutsk
Кобрин|BY|kobrin
Казань|RU|kazan
Набережные Челны|RU|naberezhnye челны
Тверь|RU|tver
Рязань|RU|ryazan
Калуга|RU|kaluga
Владимир|RU|vladimir
Санкт-Петербург|RU|petersburg peterburg spb питер спб
Пермь|RU|perm
Омск|RU|omsk
Иркутск|RU|irkutsk
Чита|RU|chita
Забайкальск|RU|zabaikalsk zabaykalsk
Хабаровск|RU|khabarovsk
Владивосток|RU|vladivostok
Барнаул|RU|barnaul
Иваново|RU|ivanovo
Саратов|RU|saratov
Фергана|UZ|fergana fargona фаргона фарғона
Андижан|UZ|andijan andijon
Бухара|UZ|bukhara buxoro
Коканд|UZ|kokand qoqon
Карши|UZ|karshi qarshi
Джизак|UZ|jizzakh jizzax
Ангрен|UZ|angren
Олмалык|UZ|almalyk olmaliq алмалык
Нукус|UZ|nukus
Ош|KG|osh
Караганда|KZ|karaganda
Актобе|KZ|aktobe
Атырау|KZ|atyrau
Хоргос|CN|khorgos horgos
Кашгар|CN|kashgar qashqar
Урумчи|CN|urumqi urumchi
Пекин|CN|beijing pekin
Шанхай|CN|shanghai
Гуанчжоу|CN|guangzhou
Иу|CN|yiwu
Стамбул|TR|istanbul istanbul
Анкара|TR|ankara
Тегеран|IR|tehran
Баку|AZ|baku
Тбилиси|GE|tbilisi
Берлин|DE|berlin
Гамбург|DE|hamburg
Мюнхен|DE|munich
Вильнюс|LT|vilnius
Каунас|LT|kaunas
Таллин|EE|tallinn
Гданьск|PL|gdansk
Прага|CZ|prague
Будапешт|HU|budapest
Милан|IT|milan
Париж|FR|paris
Роттердам|NL|rotterdam'''
COUNTRY_DATA = '''RU|Россия|россия россии россию russia rus rossiya rossiyaga рф
UZ|Узбекистан|узбекистан узбекистана узбекистане узбекистану uzbekistan ozbekiston uzb
BY|Беларусь|беларусь беларуси belarus belorussia by
KZ|Казахстан|казахстан казахстана казахстане kazakhstan qozogiston kz
KG|Кыргызстан|кыргызстан киргизия киргизию kyrgyzstan qirgiziston kg
CN|Китай|китай китая китае china xitoy chn
TJ|Таджикистан|таджикистан tajikistan tojikiston
PL|Польша|польша польши poland polsha
LV|Латвия|латвия латвии latvia latviya
DE|Германия|германия германии germany germaniya
DK|Дания|дания дании denmark daniya
NL|Нидерланды|нидерланды нидерландов netherlands holland
TR|Турция|турция турции турцию turkey turkiya
IR|Иран|иран ирана iran eron
LT|Литва|литва литвы lithuania
EE|Эстония|эстония estonia
IT|Италия|италия italy
FR|Франция|франция france
AZ|Азербайджан|азербайджан azerbaijan
GE|Грузия|грузия georgia
CZ|Чехия|чехия czechia
HU|Венгрия|венгрия hungary'''
TRANSLIT = str.maketrans({'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'e','ж':'zh','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'ts','ч':'ch','ш':'sh','щ':'sh','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya','қ':'q','ғ':'g','ў':'o','ҳ':'h','ł':'l'})
def norm(s):
    s=unicodedata.normalize('NFKC',str(s or '')).casefold().replace('ё','е')
    return re.sub(r'[^\w\s+@→➜➡–—-]',' ',s,flags=re.UNICODE)
def latin(s): return norm(s).translate(TRANSLIT)
def tokens(s): return re.findall(r'\b[^\W\d_]+\b',norm(s),re.UNICODE)
CITIES={}; ALIASES={}; COUNTRIES={}; COUNTRY_ALIASES={}
for line in CITY_DATA.splitlines():
    city,country,aliases=line.split('|'); CITIES[city]=country
    for a in [city,latin(city),*aliases.split()]: ALIASES[norm(a).strip()]=city
for line in COUNTRY_DATA.splitlines():
    code,name,aliases=line.split('|'); COUNTRIES[code]=name
    for a in [name,latin(name),*aliases.split()]: COUNTRY_ALIASES[norm(a).strip()]=code
SUFFIXES=('лардан','ларига','дан','га','да','ни','ning','lardan','lariga','dan','ga','da','ni','danam','gacha','danman','danmi','ского','ской','ском','ами','ях','ом','ем','у','е','а','ы','и','ой','ю')
@lru_cache(maxsize=40000)
def canonical(word):
    w=norm(word).strip(); l=latin(w)
    for z in (w,l):
        if z in ALIASES:return ALIASES[z]
        for suff in SUFFIXES:
            if z.endswith(suff) and len(z)>len(suff)+2:
                stem=z[:-len(suff)]
                if stem in ALIASES:return ALIASES[stem]
                for end in ('а','ь','я','a','y'):
                    if stem+end in ALIASES:return ALIASES[stem+end]
    # Fuzzy only against sufficiently long city spellings, and never arbitrary short words.
    if len(l)>=6 and l not in {'mashina','moshina','machine','transport','perevozka','gruzoperevozki','refrizherator','svobodnaya','pogruzka','toshkentga'}:
        best=(0,None)
        for a,c in ALIASES.items():
            a=latin(a)
            if len(a)>=5 and abs(len(a)-len(l))<=2 and a[0]==l[0]:
                score=SequenceMatcher(None,a,l).ratio()
                if score>best[0]:best=(score,c)
        if best[0]>=.88:return best[1]
    return None

def locations(text):
    out=[]; ws=list(re.finditer(r'[^\W\d_]+',norm(text),re.UNICODE))
    for i,m in enumerate(ws):
        w=m.group(); city=None
        if i+1<len(ws):city=ALIASES.get(w+' '+ws[i+1].group())
        city=city or canonical(w)
        country=COUNTRY_ALIASES.get(w) or COUNTRY_ALIASES.get(latin(w))
        if city: value=city
        elif country and len(w)>2: value=COUNTRIES[country]
        else:continue
        if out and value in CITIES and out[-1][0] in COUNTRIES.values() and CITIES[value] and COUNTRIES.get(CITIES[value])==out[-1][0]:out.pop()
        if out and value in COUNTRIES.values() and out[-1][0] in CITIES and COUNTRIES.get(CITIES[out[-1][0]])==value:continue
        if not out or out[-1][0]!=value:out.append((value,m.start(),w))
    return out
NEAR=[['Минск','Солигорск','Слуцк','Бобруйск'],['Брест','Кобрин'],['Рига','Вильнюс','Каунас'],['Москва','Подольск','Раменское','Тула','Калуга','Тверь','Рязань','Владимир'],['Уфа','Сарапул','Нижнекамск','Казань','Набережные Челны','Челябинск'],['Самарканд','Навои','Бухара'],['Ташкент','Ангрен','Олмалык'],['Наманган','Андижан','Фергана','Коканд'],['Лодзь','Варшава','Познань'],['Алашанькоу','Хоргос'],['Маньчжурия','Забайкальск','Чита']]
def nearby(a,b):return a!=b and any(a in g and b in g for g in NEAR)
BODY_PAT={'tent':r'\b(?:тент\w*|tent\w*|tentov\w*|tautliner|curtainsider)\b','ref':r'\b(?:реф\w*|ref\w*|refrij\w*|refriger\w*|izoterm\w*)\b','mega':r'\b(?:мега\w*|mega\w*)\b','tral':r'\b(?:трал\w*|tral\w*|lowbed)\b','avtopoezd':r'\b(?:паровоз\w*|паравоз\w*|parovoz\w*|paravoz\w*|avtopoezd\w*|автопоезд\w*)\b','container':r'\b(?:контейнер\w*|container\w*)\b','flatbed':r'\b(?:бортов\w*|flatbed)\b'}
TRUCK=r'(?:машин\w*|мощин\w*|мошин\w*|машын\w*|авто\w*|фур\w*|тент\w*|реф\w*|мега\w*|паравоз\w*|паровоз\w*|m[oa]sh[io]n\w*|m[oa]sh[io]na\w*|moshin\w*|moshn\w*|mashina\w*|fura\w*|tent\w*|ref\w*|mega\w*|paravoz\w*|parovoz\w*|truck\w*)'
FREE=r'(?:свобод\w*|освобож\w*|пуст\w*|порожн\w*|bo[\W_]*sh\w*|bosh\w*|б[оў]ш\w*|available|empty)'
CARGO=r'(?:груз\w*|юк\w*|yuk\w*|cargo|load)'

def extract_rate(text):
    # Accept explicit currency or a labelled freight rate; never infer a currency.
    amount=r"(?:\d{1,3}(?:[ \u00a0\u202f.,]\d{3})+|\d{3,9})"
    currency=r"(?:US\$|USD|\$|EUR|€|RUB|₽|руб(?:лей|ля|ль)?|UZS|сум|so['’]?m|KZT|₸|CNY|RMB|¥|доллар\w*|долл\.?)"
    for line in text.splitlines():
        if re.search(r'аванс|предоплат|остаток|страхов|залог|комисси',line,re.I) and not re.search(r'ставка|стоимость|rate|narx',line,re.I):continue
        if re.search(r'запрос|предлагайте|договорн|уточняется',line,re.I):continue
        m=re.search(rf'(?<![\w+\d])({amount})\s*({currency})(?!\w)|({currency})\s*({amount})(?!\d)',line,re.I)
        if m:
            value=m.group(1) or m.group(4);cur=(m.group(2) or m.group(3)).casefold()
            unit='$' if cur in ('usd','$','us$') or cur.startswith('долл') else 'EUR' if cur in ('eur','€') else 'RUB' if cur in ('rub','₽') or cur.startswith('руб') else 'UZS' if cur in ('uzs','сум',"so'm",'so’m','som') else 'KZT' if cur in ('kzt','₸') else 'CNY'
            return re.sub(r'\D','',value)+' '+unit
        m=re.search(rf'(?:ставка|стоимость|rate|narx|stavka|нарх)\s*[:=–—-]?\s*({amount})(?![\d%])',line,re.I)
        if m:return re.sub(r'\D','',m.group(1))+' ?'
    return ''

def rate_only(text):
    return len(text.strip())<=55 and bool(re.fullmatch(r'\s*(?:ставка\s*[:=]?\s*)?(?:USD|EUR|\$|€|₽)?\s*(?:\d{3,7}|\d{1,3}(?:[ \u00a0]\d{3})+)\s*(?:USD|EUR|RUB|\$|€|₽|руб)?\s*[.!]?\s*',text,re.I)) and bool(extract_rate(text))

@lru_cache(maxsize=8192)
def legacy_classify(text):
    n=norm(text); t=latin(text)
    if re.search(r'(?:опасная химия|опасный груз|\bадр\s*[- ]?\d|\badr\s*[- ]?\d)',n) and not re.search(r'неопасная химия|неопасный груз',n):return 'special'
    # Structured cargo requests win over truck keywords anywhere in the post.
    # A description of required capacity is NOT a vehicle availability claim.
    cargo_field = re.search(r"(?im)^\s*[^\w\n]*(?:груз|yuk|юк|cargo)(?:\s+(?:turi|тури|тип))?\s*[:=–—-]\s*\S", text)
    cargo_request = re.search(r"(?im)(?:груз\s+(?:готов|на перевозку)|yuk\s+tayyor|юк\s+тай[её]р|yuk\s+tashish\s+uchun|юк\s+ташиш\s+учун|даты\s+погрузки|yuklash\s+sanalari|распределение\s+машин|avtomobillar\s+taqsimoti|количество\s+авто|avtomobillar\s+soni)", text)
    if cargo_field or cargo_request:return 'cargo'
    # Do not treat vehicle requests or negative availability as positive offers.
    if re.search(rf"{TRUCK}\s+(?:yo\s*q|yoq|йук|йок|нет|band|занят\w*)|(?:нет|не\s+имеется)\s+{TRUCK}",n):return 'other'
    # Plain availability and local colloquial spelling; questions never become offers.
    if re.search(r'\b(?:kimda|кмда|кимда|у кого|bormi|борми|есть ли)\b',n) and re.search(TRUCK,n) and not re.search(rf'{CARGO}\s*(?:bormi|борми|bor mi)',n):return 'other'
    # Questions seeking a vehicle are not vehicle offers.
    if re.search(rf'(?:нуж\w*|требу\w*|ищ\w*|поиск|kerak|kere|keremi|top\w*)\s+(?:\S+\s+){{0,2}}{TRUCK}|{TRUCK}\s+(?:kerak|kere|keremi|нуж\w*)|(?:кмда|kimda|у кого|кто имеет).{{0,90}}{TRUCK}|{TRUCK}\s+(?:bormi|борми)',n):return 'cargo' if re.search(CARGO,n) or re.search(r'нуж|требу|ищ|kerak|kere',n) else 'other'
    if re.search(rf'{CARGO}\s*(?:bormi|борми|bor mi|есть ли|нуж\w*|kerak|kere)|(?:ищу|ищем|ищет|возьму|заберу)\s+{CARGO}|есть ли\s+{CARGO}',n):return 'truck'
    if re.search(rf'{FREE}.{{0,60}}{TRUCK}|{TRUCK}.{{0,60}}{FREE}|{TRUCK}\s+(?:bor\b|por\b|бор\b|есть\b|имеется\b)|(?:есть|имеется|bor|бор)\s+(?:\d+\s+)?{TRUCK}|{TRUCK}.{{0,45}}(?:yuradi|юради|едет|ходит|oladi|олади|бошайди|boshaydi|освободится)',n):
        if re.search(r'груз\s*[:\-]|требуется машина|нужен реф|ищем машину',text.casefold()):return 'cargo'
        return 'truck'
    if re.search(r'груз\s*[:\-]|груз готов|погрузк|загрузк|груз на перевозку|yuk tayyor',text.casefold()) and (re.search(CARGO,n) or re.search(TRUCK,n)):return 'cargo'
    if re.search(r'\b(?:tent|ref|mega|тент|реф|мега)\b',n) and re.search(r'\d+\s*(?:та|ta|шт)',n):return 'truck'
    if re.search(TRUCK,n) and re.search(r'\b(?:yuradi|юради|олади|oladi|едет|ходит|бошайди|boshaydi|bo‘shaydi|bo\s+shaydi)\b',n):return 'truck'
    if re.search(r'\b(?:bor|por|бор|есть|bo\s+sh|bosh|бош)\b',n) and re.search(TRUCK,n) and not re.search(CARGO,n):return 'truck'
    if re.search(CARGO,n) and re.search(r'\b(?:olaman|olamiz|oladi|olish|возьму|заберу|ищем|ищу|поиск)\b',n) and locations(text):return 'truck'
    return 'other'

# Precision-first: only explicit supply evidence qualifies as a vehicle offer.
# Normalize Uzbek Cyrillic and apostrophe variants; whitespace includes newlines.
VEH = r'(?:mashin\w*|moshin\w*|moshn\w*|moshin\w*|moshna\w*|moshina\w*|mashyn\w*|moshchin\w*|moshch\w*|moshin\w*|fura\w*|fur\b|tent\w*|ref\w*|mega\w*|par[ao]voz\w*|avtopoezd\w*|truck\w*|transport\w*|avto\w*|konteyner\w*|container\w*)'
NEED = r'(?:kerak\w*|kere\w*|kk|k k|nuzh\w*|trebu\w*|ishchem|ishchu|ishchut|ishchet|ishch\w*|srochna shaf\w*|shaf\w*\s+kk)'
GOODS = r'(?:yuk\w*|yuk|gruz\w*|cargo|load|tuz|mdf|kukuruz\w*|metallom\w*|kartoshka\w*|armatura\w*|kepak\w*|karom\w*|plita\w*)'
@lru_cache(maxsize=24000)
def classify(text):
    old=legacy_classify(text)
    if old=='special':return old
    n=re.sub(r'\s+',' ',latin(text)).strip()
    n=re.sub(r'\bshch','sh',n)
    # Explicit cargo fields and demand signals are vetoes, including across line breaks.
    if old=='cargo' or re.search(rf'\b{VEH}\s+(?:{NEED})\b|\b{NEED}\s+(?:\w+\s+){{0,2}}{VEH}\b',n):return 'cargo'
    if re.search(r'\b(?:shafyor\w*|shaf\w*|shopr\w*|shopyor\w*|voditel\w*)\s+(?:aloqa\w*|kk|kerak\w*)\b',n):return 'cargo'
    if re.search(rf'\b{GOODS}\s+(?:bor|por|est|gotov\w*|tayyor\w*)\b|\b(?:est|imeetsya)\s+{GOODS}\b',n):return 'cargo'
    if re.search(r'\b(?:yuk|gruz)\s+(?:tashish|na perevozku)\b',n):return 'cargo'
    if re.search(r'\b(?:kimda|kmda|u kogo|est li|bormi|bor mi|keremi)\b',n) and not re.search(r'\b(?:yuk|gruz)\s+(?:bormi|bor mi)\b',n):return 'other'
    if re.search(rf'\b{VEH}\s+(?:yo\s*q|yoq|yuk|net|band|zanyat\w*)\b|\bnet\s+{VEH}\b',n):return 'other'
    # Explicit vehicle availability or carrier seeking cargo. Mere vehicle names/quantity never qualify.
    if re.search(r'\b(?:yuk|gruz)\s+(?:bormi|bor mi)\b|\b(?:ishu|ishchu|ischem|ishchem|vozmu|zaberu)\s+gruz\w*\b|\b(?:yuk|gruz)\s+(?:olaman|olamiz|oladi|izlayman|qidiraman)\b',n):return 'truck'
    if re.search(rf'\b{VEH}\s+(?:bor|por|est|imeetsya|boshaydi|bo\s+shaydi|bosh|bo\s+sh|svobod\w*|osvobozh\w*)\b|\b(?:svobod\w*|osvobozh\w*|porozhn\w*|pust\w*|bo\s+sh|bosh|est|imeetsya)\s+(?:\d+\s+(?:ta\s+)?)?{VEH}\b',n):return 'truck'
    if re.search(rf'\b{VEH}\b.{{0,35}}\b(?:yuradi|oladi|edet|khodit|boshaydi|bo\s+shaydi|osvoboditsya)\b',n):return 'truck'
    return 'other'

def contact(text):
    nums=[]
    for m in re.finditer(r'(?<!\d)(?:\+?\d[\d ()-]{7,19}\d)(?!\d)',text):
        raw=m.group().strip(); digits=re.sub(r'\D','',raw)
        if 9<=len(digits)<=15 and (raw.startswith('+') or len(digits) in (9,10,11,12,13) and not re.search(r'\d{4}-\d{2}-\d{2}',raw)):
            n=('+'+digits if raw.startswith('+') or digits.startswith(('998','375','996','992')) else digits)
            if n not in nums:nums.append(n)
    users=[]
    for m in re.finditer(r'(?<![\w@])@([a-zA-Z][a-zA-Z0-9_]{4,31})\b|(?:https?://)?t\.me/([a-zA-Z][a-zA-Z0-9_]{4,31})(?![\w/])',text):
        name=m.group(1) or m.group(2)
        if name.lower() not in ('joinchat','share','addstickers') and '@'+name not in users:users.append('@'+name)
    return ', '.join(nums),', '.join(users)

def parse(text):
    n=norm(text); loc=locations(text); kind=classify(text)
    origin=loc[0][0] if loc else ''; dest=loc[1][0] if len(loc)>1 else ''
    # Explicit arrow / destination markers take priority over incidental transit cities.
    arrow=re.search(r'→|➜|➡|⟶|⬇|\s(?:—|–|->)\s',text)
    if arrow:
        lhs=text[:arrow.start()].split('\n')[-1];rhs=text[arrow.end():].split('\n')[0]
        left=locations(lhs); right=locations(rhs)
        def rawplace(v):
            v=re.sub(r'^.*?:','',v);v=re.split(rf'\b(?:{FREE}|{TRUCK}|груз|cargo)\b',v,maxsplit=1,flags=re.I)[0];v=re.sub(r'[^\w\s.-]','',v).strip()
            return v if 2<=len(v)<=50 else ''
        origin=left[-1][0] if left else rawplace(lhs) or origin
        dest=right[0][0] if right else rawplace(rhs) or dest
    if kind=='truck' and len(loc)>1:
        for city,_,word in loc:
            if word.endswith(('dan','дан')):origin=city;break
        for city,_,word in loc:
            if word.endswith(('ga','га','gacha','гача')) and city!=origin:dest=city;break
    if not origin or not dest:
        # Preserve arbitrary explicit route names without requiring them in the dictionary.
        for line in text.splitlines():
            a=re.search(r'([^\n:]{2,55}?)\s*(?:→|➜|➡|->|\s—\s|\s–\s)\s*([^\n:]{2,55})',line)
            if a:
                for idx,v in enumerate(a.groups()):
                    val=re.sub(r'[^\w\s.-]','',v).strip()
                    if val and len(val)<50:
                        if idx==0 and not origin:origin=val
                        if idx==1 and not dest:dest=val
                break
    bodies=[k for k,p in BODY_PAT.items() if re.search(p,n)]
    if 'mega' in bodies and 'tent' not in bodies:bodies.append('tent')
    phone,user=contact(text)
    weight=re.search(r'(?<!\d)(\d{1,2}(?:[.,]\d+)?)\s*(?:тонн\w*|тон\b|t\b|т\b|ton\w*)',text,re.I)
    volume=re.search(r'(?<!\d)(\d{2,3}(?:[.,]\d+)?)\s*(?:м[³3]|m[³3]|куб\w*|kub\w*)',text,re.I)
    price=re.search(r'(?<!\d)(\d{3,5}|\d{1,2}[ .]\d{3})\s*(\$|usd|eur|€|долл\w*)|(?:\$|usd|eur|€)\s*(\d{3,5}|\d{1,2}[ .]\d{3})',text,re.I)
    temp=re.search(r'([+-]\s*\d{1,2})\s*(?:[°cс]*\s*(?:\.\.\.|…|\.\.|[-–—/]|до)?\s*([+-]\s*\d{1,2}))?\s*(?:°\s*[CcСс])?',text)
    # Phone numbers and dates must not be interpreted as temperatures.
    tempval=''
    for line in text.splitlines():
        if re.search(r'температур|режим|реж\.|°|\+\d{1,2}\s*\.\.|\+\d{1,2}\s+\+\d{1,2}',line,re.I):
            t=re.search(r'(?<!\d)([+-]\s*\d{1,2})(?!\d)(?:\s*(?:…|\.\.\.|\.\.|[-–—/]|до)?\s*([+-]\s*\d{1,2})(?!\d))?',line)
            if t:tempval=' / '.join(x.replace(' ','') for x in t.groups() if x);break
    def num(m):return float(m.group(1).replace(',','.')) if m else None
    rate=extract_rate(text)
    return dict(kind=kind,origin=origin,dest=dest,bodies=bodies,phone=phone,user=user,weight=num(weight),volume=num(volume),rate=rate,temp=tempval)

@lru_cache(maxsize=4096)
def city_query(q):return canonical(q) or (locations(q)[0][0] if locations(q) else q.strip())
def country_of(s):return CITIES.get(s) or COUNTRY_ALIASES.get(norm(s).strip()) or next((k for k,v in COUNTRIES.items() if v==s),None)
def contains(q,text):
    a=latin(q).strip(); b=latin(text);return bool(a and a in b)
def match_place(q,value,text,allow_near=False):
    if not q.strip():return 30,'kiritilmagan'
    q=city_query(q); v=city_query(value) if value else ''
    if q==v or (v and norm(q)==norm(v)):return 40,'aniq'
    if country_of(q) and q in COUNTRIES.values() and country_of(q)==country_of(v):return 35,'mamlakat'
    if v in COUNTRIES.values() and country_of(q) and country_of(q)==country_of(v):return 22,'faqat mamlakat ko‘rsatilgan'
    if allow_near and nearby(q,v):return 22,'yaqin hudud (tekshiring)'
    if v and len(latin(q).strip())>=4 and contains(q,v):return 32,'matn mosligi'
    if not v and contains(q,text):return 18,'matnda bor (yo‘nalishni aniqlang)'
    return 0,'mos emas'
def score_query(row,origin='',dest='',body='all',near=True):
    a,ar=match_place(origin,row.get('origin',''),row.get('text',''),near)
    b,br=match_place(dest,row.get('dest',''),row.get('text',''),False)
    if origin and not a:return 0,''
    if dest and not b:
        if row.get('kind')=='truck' and not row.get('dest'):b=10;br='yo‘nalish ko‘rsatilmagan'
        else:return 0,''
    bodies=row.get('bodies',[])
    if body=='all':c=20
    elif body in bodies:c=20
    elif not bodies:c=5
    else:return 0,''
    return min(100,a+b+c),f'Qayerdan: {ar}; qayerga: {br}'+('; kuzov ko‘rsatilmagan' if body!='all' and not bodies else '')
def pair(truck,cargo,near=True):
    if truck['kind']!='truck' or cargo['kind']!='cargo' or not cargo.get('origin') or not cargo.get('dest'):return 0,''
    cb=cargo.get('bodies',[]); tb=truck.get('bodies',[])
    if cb and tb and not set(cb)&set(tb):return 0,''
    body=next((x for x in cb if x in tb),cb[0] if cb else 'all')
    s,why=score_query(truck,cargo['origin'],cargo['dest'],body,near)
    if not s:return 0,''
    # Published weights in vehicle ads may be capacity, not confirmed legal payload.
    if truck.get('weight') is not None and cargo.get('weight') is not None and truck['weight']<cargo['weight']:return 0,''
    if truck.get('volume') is not None and cargo.get('volume') is not None and truck['volume']<cargo['volume']:return 0,''
    why+='; sana, mavjudlik, hujjatlar va haroratni tasdiqlang'
    if cargo.get('temp') and truck.get('temp') and cargo['temp']!=truck['temp']:s=max(1,s-15);why+='; harorat farq qiladi'
    return s,why

def fingerprint(text):return hashlib.sha256(re.sub(r'\s+',' ',norm(text)).strip().encode()).hexdigest()

# Version 28: evidence-based classification and directed route extraction.
# Never treat a vehicle noun, weight, or capacity alone as availability.
ALIASES.update({'toshken':'Ташкент','toshkent':'Ташкент','towkent':'Ташкент','toshkand':'Ташкент','moskva':'Москва','moskiv':'Москва','moskv':'Москва','moskiva':'Москва','chelyabinsk':'Челябинск','samarqan':'Самарканд','toshknt':'Ташкент','namangan':'Наманган','tulskaya oblast':'Тульская область','tульская область':'Тульская область','denov':'Денау','denau':'Денау','денов':'Денау','денау':'Денау','to ytepa':'Тойтепа','toytepa':'Тойтепа','тойтепа':'Тойтепа','quyliq':'Куйлюк','kuy lik':'Куйлюк','куйлик':'Куйлюк','kuy lik':'Куйлюк','kosonsoy':'Касансай','косонсой':'Касансай','chust':'Чуст','чуст':'Чуст','segeli':'Сергели','sergeli':'Сергели','yangi yol':'Янгиюль','янгиюль':'Янгиюль','surxandaryo':'Сурхандарьинская область','сурхандарьё':'Сурхандарьинская область','surhandaryo':'Сурхандарьинская область','jizzah':'Джизак','жиззах':'Джизак','qoqon':'Коканд','кукон':'Коканд','yaypan':'Яйпан','яйпан':'Яйпан','uychi':'Уйчи','уйчи':'Уйчи'})
for name in ['Денау','Тойтепа','Куйлюк','Касансай','Чуст','Сергели','Янгиюль','Сурхандарьинская область','Яйпан','Уйчи']: CITIES[name]='UZ'
NEAR.append(['Наманган','Касансай','Чуст','Уйчи'])
NEAR.append(['Ташкент','Тойтепа','Куйлюк','Сергели','Янгиюль'])
_classify27=classify
_parse27=parse
def folded(text):
    return re.sub(r"\s+", " ", latin(re.sub(r"['’‘ʻʼ`]", "",text))).strip()
@lru_cache(maxsize=24000)
def classify(text):
    n=folded(text)
    safe = re.sub(r"\b(?:neopasn\w*|xavfsiz|xavfli bolmagan|havfli bolmagan|ne opasn\w*)\b", "", n)
    if re.search(r"\b(?:adr|ad r|opasn\w*|dangerous goods|xavfli|havfli|hazmat)\b",safe) or re.search(r"\b(?:benzin|benz[in]?\w*|dizel\w*|diesel|petrol|vzrivchat\w*|explosiv\w*|pestitsid\w*|radioaktiv\w*|yadro\w*)\b",safe):return 'special'
    # Exclude age-restricted consignments from operational searches.
    restricted_text=re.sub(r"\b(?:non[ -]alcoholic|alcohol[ -]free)\b","",safe)
    if re.search(r"\b(?:alkogol\w*|alcohol\w*|spirt\w*|vodka\w*|pivo|pivn\w*|vino|vinn\w*|konyak\w*|viski|whisky|whiskey|beer|wine|tabak\w*|sigaret\w*|cigarette\w*|nikotin\w*|nicotine\w*)\b",restricted_text):
        return 'special'
    old=_classify27(text)
    if old=='special': return 'special'
    # Ignore quoted replies when classifying a new message.
    if re.search(r"\b(?:mashin\w*|moshin\w*|fura\w*|tent\w*|ref\w*)\s+(?:band|zanyat\w*|yopildi|ketdi|yoq|net)\b|\b(?:yuk|gruz)\s+(?:yopildi|ketdi|zakryt\w*)\b",n): return 'other'
    if re.search(r"\b(?:mashina|moshina|fura|tent|ref)\s+(?:topildi|nayd\w*)\b",n):return 'other'
    cargo_field=bool(re.search(r"(?im)^\s*[^\w\n]*(?:gruz|груз|yuk|юк|cargo)(?:\s+(?:turi|тури|тип))?\s*[:=–—-]\s*\S",text))
    demand=old=='cargo' or cargo_field or bool(re.search(r"\b(?:yuk|gruz)\s+(?:bor|por|est|gotov\w*|tayyor\w*|beraman)\b|\b(?:fura|tent|ref|mashina|moshina|shaf\w*)\s+(?:kk|kerak\w*|kere\w*|nuzh\w*)\b",n))
    supply=bool(re.search(rf"\b{VEH}\s+(?:(?:\w+\s+){{0,2}})?(?:bor|por|est|imeetsya|boshaydi|bosh|svobod\w*|osvobozh\w*)\b|\b(?:svobod\w*|osvobozh\w*|pust\w*|bosh|est|imeetsya)\s+(?:\d+\s+(?:ta\s+)?)?{VEH}\b",n))
    taking=bool(re.search(r"\b(?:ishchu|ishu|ishchem|ischem|vozmu|zaberu)\s+gruz\w*\b|\b(?:yuk|gruz)\s+(?:olaman|olamiz|oladi|izlayman|qidiraman)\b",n))
    question=bool(re.search(r"\b(?:kimda|kmda|u kogo|est li|bormi|bor mi|keremi)\b",n))
    if demand:
        # Positive truck supply AND cargo demand in one unsplit post is ambiguous.
        if supply and not cargo_field and re.search(r"\b(?:yuk|gruz)\s+(?:bor|por|est)\b",n):return 'other'
        return 'cargo'
    if re.search(r'\b(?:kimda|kmda|u kogo|est li|keremi)\b',n):return 'other'
    if question and not (supply or taking):return 'other'
    if '?' in text and re.search(rf'\b{VEH}\s+(?:bor|por|est)\b',n) and not re.search(r'\b(?:yuk|gruz)\s+(?:bormi|bor mi)\b',n):return 'other'
    if supply or taking or (old=='truck' and re.search(rf"\b{VEH}\b.{{0,55}}\b(?:yuradi|oladi|edet|khodit|boshaydi|osvoboditsya)\b",n)):return 'truck'
    return 'other'

ARROW = re.compile(r'(?:→|➜|➡|⟶|➝|->|\s[-–—]+\s)')
EXPORT = re.compile(r'(?m)^\[\d{1,2}\.\d{1,2}\.\d{4}\s+\d{1,2}:\d{2}(?::\d{2})?\]\s*[^\n]*?:\s*')
def clean_quotes(text):
    return '\n'.join(l for l in text.splitlines() if not l.lstrip().startswith(('>','\u200e>')) and not re.match(r'^\s*Forwarded from\b',l,re.I)).strip()
def route_line(line):
    return bool(ARROW.search(line)) and len(line)<165 and not re.search(r'(?i)ставка|вес|температур|дата|оплата|ставка|запрос|телефон|loading date|груз\s*:',line)
def split_ads(text):
    out=[]
    for chunk in EXPORT.split(text) if EXPORT.search(text) else [text]:
        chunk=clean_quotes(chunk)
        if not chunk:continue
        lines=chunk.splitlines()
        starts=[i for i,l in enumerate(lines) if route_line(l) and not re.search(r'(?i)страна|CHN\s*-\s*RUS|RUS\s*-\s*UZB',l)]
        if len(starts)>1:
            blocks=['\n'.join(lines[(0 if k==0 else i):(starts[k+1] if k+1<len(starts) else len(lines))]).strip() for k,i in enumerate(starts)]
            # Only split when each route block has its own evidence. Otherwise keep
            # ambiguous multi-route text isolated instead of attaching wrong contacts.
            if all(classify(x) in ('cargo','truck','special') for x in blocks):out.extend(blocks)
            else:out.append(chunk)
        else:out.append(chunk)
    return out

def place(s):
    s=re.sub(r'(?i)^.*?(?:маршрут|route|yo[‘’\x27]?nalish)\s*:\s*','',s)
    s=re.sub(r'\([^)]*\)',' ',s)
    s=re.sub(r'[^\w\s.-]',' ',s).strip()
    loc=locations(s)
    if loc:
        cities=[x[0] for x in loc if x[0] in CITIES]
        return (cities[0] if cities else loc[0][0])
    s=re.sub(r'\s+',' ',s).strip(' .-')
    return s if 2<=len(s)<=55 and len(s.split())<=5 and re.search(r'[^\W\d_]',s) else ''
def parse(text):
    text=clean_quotes(text)
    p=_parse27(text); p['kind']=classify(text)
    n=folded(text)
    # Explicit pickup/destination fields outrank transit/customs details.
    origin=dest=''
    for line in text.splitlines():
        m=re.search(r'(?i)(?:место\s+загрузки|место\s+погрузки|откуда|yuklash\s+joyi|qayerdan)\s*[:=]\s*(.+)',line)
        if m:origin=place(m.group(1))
        m=re.search(r'(?i)(?:место\s+выгрузки|место\s+разгрузки|куда|tushirish\s+joyi|qayerga)\s*[:=]\s*(.+)',line)
        if m:dest=place(m.group(1))
    routes=[]
    for line in text.splitlines():
        if not route_line(line):continue
        m=ARROW.search(line)
        left,right=place(line[:m.start()]),place(line[m.end():])
        if left and right and left!=right:routes.append((left,right))
    if routes:
        precise=[r for r in routes if r[0] in CITIES and r[1] in CITIES]
        a,b=(precise or routes)[0]
        origin=origin or a;dest=dest or b
    # Uzbek direction markers identify roles even if destination is mentioned first.
    loc=locations(text)
    for city,_,word in loc:
        w=latin(word)
        if w.endswith(('dan','danam','lardan')):origin=origin or city
        elif w.endswith(('ga','gacha','larga')):dest=dest or city
    if not origin:
        for city,_,word in loc:
            if latin(word).endswith(('da','daam')) and not latin(word).endswith('dan'):origin=city;break
    if not origin and loc:origin=loc[0][0]
    if not dest and p['kind']=='cargo' and not routes and len(loc)>1 and not re.search(r'(?i)тамож|транзит|transit',text):
        dest=next((city for city,_,_ in loc if city!=origin),'')
    if not dest and p['kind']=='truck' and len(loc)>1 and not routes:
        # Require an explicit direction marker, not merely a mention of a second city.
        m=re.search(r'(?i)(?:\bв\s+|\bдо\s+|\bна\s+)([^\n,;.]+)',text)
        if m:dest=place(m.group(1))
    if origin==dest:dest=''
    # More than one conflicting same-message route without safe split: hide from exact searches.
    if len(set(routes))>1:
        p['kind']='other';origin=dest=''
    p.update(origin=origin,dest=dest)
    return p

def score_query(row,origin='',dest='',body='all',near=False):
    # Do not search arbitrary mentions, do not reverse routes.
    a=city_query(origin) if origin.strip() else ''
    b=city_query(dest) if dest.strip() else ''
    ra=city_query(row.get('origin','')) if row.get('origin') else ''
    rb=city_query(row.get('dest','')) if row.get('dest') else ''
    def compare(q,v,proximity=False):
        if not q:return 35,'filtr yo‘q'
        if not v:return 0,'ko‘rsatilmagan'
        if norm(q)==norm(v):return 40,'aniq'
        if q in COUNTRIES.values() and country_of(q)==country_of(v):return 40,'mamlakat mos'
        if proximity and nearby(q,v):return 22,'yaqin hudud'
        if proximity and v in COUNTRIES.values() and country_of(q)==country_of(v):return 18,'faqat mamlakat'
        return 0,'mos emas'
    sa,wa=compare(a,ra,near);sb,wb=compare(b,rb,False)
    if not sa:return 0,''
    if not sb and near and b and not rb and row.get('kind')=='truck':sb=8;wb='manzil noma’lum'
    if not sb:return 0,''
    if body=='all' or body in row.get('bodies',[]):sc=20
    elif near and not row.get('bodies'):sc=5
    else:return 0,''
    return min(100,sa+sb+sc),f'Jo‘nash: {wa}; manzil: {wb}'+('; kuzov noma’lum' if sc==5 else '')

# Common Cyrillic spellings and route separators encountered in Uzbek freight chats.
for a,c in {'андижон':'Андижан','andizhon':'Андижан','towken':'Ташкент','toshken':'Ташкент','бухоро':'Бухара','бухара':'Бухара','buhoro':'Бухара','красноярск':'Красноярск','krasnoyarsk':'Красноярск','навасибир':'Новосибирск','новасибир':'Новосибирск','новосибир':'Новосибирск','иркутский':'Иркутск','иркутски':'Иркутск','navasibir':'Новосибирск','красноярский':'Красноярск','денау':'Денау'}.items():ALIASES[a]=c
CITIES['Красноярск']='RU'
canonical.cache_clear()
ARROW=re.compile(r'(?:→|➜|➡|⟶|➝|->|\s*[-–—]{2,}\s*|\s[-–—]+\s|(?<=[^\W\d_])[—–]+(?=[^\W\d_]))')
_parse28=parse
def parse(text):
    p=_parse28(text)
    if p['kind'] not in ('truck','cargo'):return p
    # Normalize standalone Uzbek suffixes ("БУХОРО ДАН") as directional words.
    fixed=re.sub(r'(?i)([^\W\d_]+)\s+(дан|га|dan|ga)\b',r'\1\2',clean_quotes(text))
    loc=locations(fixed)
    origins=list(dict.fromkeys(city for city,_,word in loc if latin(word).endswith(('dan','danam','lardan'))))
    destinations=list(dict.fromkeys(city for city,_,word in loc if latin(word).endswith(('ga','gacha','larga'))))
    if len(origins)>1 or len(destinations)>1:
        p.update(kind='other',origin='',dest='');return p
    if origins:p['origin']=origins[0]
    if destinations:p['dest']=destinations[0]
    # Informal pair at beginning e.g. "Ташкент Бишкек паравоз бор".
    if not p['dest'] and len(loc)==2 and not origins and not destinations:
        first,second=loc
        between=norm(fixed)[first[1]+len(first[2]):second[1]].strip()
        prefix=norm(fixed)[:first[1]].strip()
        if not prefix and not between:
            p['origin'],p['dest']=first[0],second[0]
    if p['origin']==p['dest']:p['dest']=''
    return p
