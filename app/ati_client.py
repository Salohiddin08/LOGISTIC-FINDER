"""Read-only ATI integration. HTTP errors are sanitized; no token or raw response logging."""
import json,time,threading,socket,ssl,urllib.request,urllib.error,urllib.parse
from datetime import datetime,timezone,date
from math import isfinite
from engine import classify,norm,latin,ALIASES as CITY_ALIASES
from difflib import SequenceMatcher
from functools import lru_cache
from fx import currency_from_attributes
BASE_URL='https://api.ati.su'
LOADS='/gw/search_loads/integration/v1/loads/search/by-boards'
TRUCKS='/v1.0/trucks/search/by-filter'
CITIES='/gw/gis-dict/v1/cities/by-ids'
COUNTRIES='/gw/gis-dict/v1/countries/by-ids'
REGIONS='/gw/gis-dict/v1/regions/by-ids'
SUGGEST='/gw/gis-dict/v1/autocomplete/suggestions'
FIRMS='/v1.0/firms/summaries'
LISTS='/scrolls/v1/firms'
CAR_TYPES='/gw/dictionaries/v1/cartypes'
LOADING_TYPES='/gw/dictionaries/v1/load_type'
CURRENCY='/gw/marshak/v1/currency'
CIS={'UZ','KZ','KG','TJ','TM','BY','AM','AZ','MD'}
class ATIError(Exception):
    def __init__(self,code,message):
        self.code=code;super().__init__(message)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
class RequestGate:
    """Conservative per-process shared pacing for one ATI contact."""
    def __init__(self):
        self.lock=threading.Lock();self.next_at=0;self.blocked_until=0
    def enter(self):
        with self.lock:
            now=time.monotonic()
            if now<self.blocked_until:raise ATIError('rate_limit','ATI.SU so‘rov limiti. Keyinroq qayta urining.')
            delay=max(0,self.next_at-now)
            if delay:time.sleep(delay)
            self.next_at=time.monotonic()+.18
    def pause(self,seconds):
        with self.lock:self.blocked_until=max(self.blocked_until,time.monotonic()+seconds)
class ATIClient:
    def __init__(self,token,transport=None,gate=None):
        self.token=token;self.transport=transport;self.blocked_until=0;self.gate=gate or RequestGate()
        self.opener=urllib.request.build_opener(NoRedirect())
    def request(self,method,path,params=None,body=None):
        if not self.token:raise ATIError('no_token','ATI.SU access_token kiriting.')
        if time.monotonic()<self.blocked_until:raise ATIError('rate_limit','ATI.SU so‘rov limiti. Keyinroq qayta urining.')
        if not path.startswith('/') or path.startswith('//'):raise ATIError('invalid_path','Noto‘g‘ri API manzili.')
        if self.transport:return self.transport(method,path,params or {},body)
        self.gate.enter()
        url=BASE_URL+path+(('?'+urllib.parse.urlencode(params,doseq=True)) if params else '')
        raw=json.dumps(body,ensure_ascii=False).encode('utf-8') if body is not None else None
        req=urllib.request.Request(url,data=raw,method=method,headers={'Authorization':'Bearer '+self.token,'Accept':'application/json','Content-Type':'application/json'})
        try:
            with self.opener.open(req,timeout=12) as res:
                b=res.read(12_000_001)
                if len(b)>12_000_000:raise ATIError('response','API javobi juda katta.')
                return json.loads(b)
        except urllib.error.HTTPError as e:
            code=e.code
            if code==401:raise ATIError('unauthorized','Token noto‘g‘ri, bekor qilingan yoki muddati tugagan.') from None
            if code==402:raise ATIError('payment_required','Ushbu xizmat uchun ATI.SU pullik ruxsati kerak.') from None
            if code==403:raise ATIError('forbidden','Ushbu API uchun ruxsat yo‘q.') from None
            if code==429:
                try:delay=max(60,int(e.headers.get('Retry-After','180')))
                except (ValueError,TypeError):delay=180
                self.blocked_until=time.monotonic()+delay;self.gate.pause(delay)
                raise ATIError('rate_limit',f'ATI.SU so‘rov limiti. {delay} soniyadan keyin urinib ko‘ring.') from None
            if code==400:raise ATIError('validation','ATI.SU qidiruv parametrlarini qabul qilmadi.') from None
            if code==404:raise ATIError('not_found','API obyekt topilmadi.') from None
            raise ATIError('http',f'ATI.SU HTTP {code} xatosi.') from None
        except (urllib.error.URLError,socket.timeout,TimeoutError,ssl.SSLError,OSError):
            raise ATIError('network','ATI.SU bilan aloqa o‘rnatilmadi. Internetni tekshiring.') from None
        except (ValueError,UnicodeError):raise ATIError('response','ATI.SU javob formati kutilganidan farq qiladi.') from None
    def loads(self,skip=0,take=100):
        return self.request('GET',LOADS,{'skip':skip,'take':take})
    def trucks(self,query,demo=False):
        return self.request('POST',TRUCKS,{'demo':'true' if demo else 'false'},query)

def asdict(value):return value if isinstance(value,dict) else {}
def aslist(value):return value if isinstance(value,list) else []
def number(value):
    if isinstance(value,bool):return None
    try:
        v=float(value)
        return v if isfinite(v) else None
    except (TypeError,ValueError,OverflowError):return None
def ident(v):
    try:
        n=int(v)
        return n if n>0 else None
    except (ValueError,TypeError,OverflowError):return None
def parse_day(s):
    try:return date.fromisoformat(str(s)[:10])
    except (ValueError,TypeError):return None
def date_text(dates):
    dates=asdict(dates);a=str(dates.get('first_date') or '')[:10];b=str(dates.get('last_date') or '')[:10]
    return a+(' – '+b if b and b!=a else '') if a else ('Tayyor' if dates.get('type')=='ready' else 'Doimiy' if dates.get('type')=='permanent' else '')
def fresh_date(dates,today=None):
    today=today or date.today()
    end=parse_day(asdict(dates).get('last_date'))
    return not end or end>=today
def batches(items,size=100):
    items=list(items)
    for i in range(0,len(items),size):yield items[i:i+size]
def names_of_contact(c):
    # No phone discovery beyond the response itself.
    if not isinstance(c,dict):return ''
    return ' · '.join(dict.fromkeys(str(c.get(k)) for k in ['name','phone','mobile_phone','telephone','mobile','messenger_phone'] if isinstance(c.get(k),str) and c[k].strip()))

COUNTRY_ALIASES={
 'rossiya':'Россия','russia':'Россия','rus':'Россия','ru':'Россия','uzb':'Узбекистан','uz':'Узбекистан','uzbekiston':'Узбекистан','ozbekiston':'Узбекистан','uzbekistan':'Узбекистан',
 'belarus':'Беларусь','belorussiya':'Беларусь','белоруссия':'Беларусь','беларус':'Беларусь','by':'Беларусь','kazakhstan':'Казахстан','qozogiston':'Казахстан','kz':'Казахстан','kyrgyzstan':'Кыргызстан','qirgiziston':'Кыргызстан','kg':'Кыргызстан','tajikistan':'Таджикистан','tojikiston':'Таджикистан','tj':'Таджикистан',
 'turkmenistan':'Туркменистан','tm':'Туркменистан','armenia':'Армения','armaniston':'Армения','am':'Армения','azerbaijan':'Азербайджан','ozarbayjon':'Азербайджан','az':'Азербайджан','moldova':'Молдова','md':'Молдова'}
# Never extract one city from a multi-word region query. Aliases are for
# suggestions only; a selected ATI geography ID determines filtering.
REGION_ALIASES={
    'moskva ob':'Московская область','moskva obl':'Московская область',
    'moskovskaya ob':'Московская область','moskovskaya oblast':'Московская область',
    'moscow region':'Московская область','moskva viloyati':'Московская область',
    'москва обл':'Московская область','москва об':'Московская область',
    'моск обл':'Московская область','моск. обл.':'Московская область',
    'sankt peterburg ob':'Ленинградская область','piter obl':'Ленинградская область',
    'toshkent viloyati':'Ташкентская область','tashkent region':'Ташкентская область',
}
def place_key(value):
    return ' '.join(latin(str(value or '').replace('’','').replace('‘','').replace("'",'').replace('ʻ','')).replace('-',' ').split())
def compact_place(value):return ''.join(c for c in place_key(value) if c.isalnum())
PLACE_ALIASES={**{place_key(k):v for k,v in CITY_ALIASES.items()},**{place_key(k):v for k,v in COUNTRY_ALIASES.items()},**{place_key(k):v for k,v in REGION_ALIASES.items()}}
@lru_cache(maxsize=4096)
def location_query(query):
    key=place_key(query)
    return PLACE_ALIASES.get(key,COUNTRY_ALIASES.get(compact_place(query),str(query).strip()))
@lru_cache(maxsize=4096)
def suggestion_keys(query):
    q=place_key(query);canonical=place_key(location_query(query))
    exact={canonical,q}
    prefix={place_key(v) for k,v in PLACE_ALIASES.items() if len(q)>=2 and k.startswith(q)}
    return q,exact,prefix
def cyrillic_prefix(value):
    # Approximate transliteration for the official prefix endpoint; not a
    # selection or proof that a location exists.
    table={'shch':'щ','sch':'щ','zh':'ж','ch':'ч','sh':'ш','yo':'ё','yu':'ю','ya':'я','ts':'ц','kh':'х','iy':'ий','oy':'ой','ey':'ей','ay':'ай','yy':'ый'}
    import re
    letters=dict(zip('abvgdezijklmnoprstufhcywqx','абвгдезийклмнопрстуфхцыйкх'))
    return re.sub(r'shch|sch|zh|ch|sh|yo|yu|ya|ts|kh|iy|oy|ey|ay|yy|[a-z]',lambda m:table.get(m[0],letters.get(m[0],m[0])),value.lower())
def remote_prefix(query):
    c=location_query(query)
    if c!=query or not c.isascii():return c
    q,exact,prefix=suggestion_keys(query)
    if len(prefix)==1:
        k=next(iter(prefix))
        names={v for v in PLACE_ALIASES.values() if place_key(v)==k}
        if len(names)==1:return next(iter(names))
    # A typo in a well-known alias can be used to ask for suggestions;
    # no fuzzy match is ever silently applied to a shipment filter.
    if len(q)>=5 and ' ' not in q:
        candidates={}
        for k,v in PLACE_ALIASES.items():
            if len(k)<4 or k[0]!=q[0] or abs(len(k)-len(q))>2:continue
            r=SequenceMatcher(None,q,k).ratio()
            if r>=.84:candidates[v]=max(candidates.get(v,0),r)
        ranked=sorted(candidates.items(),key=lambda x:-x[1])
        if ranked and (len(ranked)==1 or ranked[0][1]-ranked[1][1]>=.06):return ranked[0][0]
    return cyrillic_prefix(c)
def suggestion_rank(query,row):
    q,exact,prefix=suggestion_keys(query);name=place_key(row.get('name'))
    if not name:return None
    if name in exact:return (0,0)
    if name in prefix or any(name.startswith(k) for k in exact if k):return (1,0)
    if len(q)>=4 and name[0]==q[0] and abs(len(name)-len(q))<=3:
        score=SequenceMatcher(None,q,name).ratio()
        if score>=.70:return (2,-score)
    return None

class Catalogs:
    def __init__(self,client):
        self.client=client;self.cities={};self.countries={};self.regions={};self.bodies={};self.currencies={};self.body_loaded=False;self.currency_loaded=False;self.loading_types={};self.loading_loaded=False;self.missing_cities=set();self.missing_countries=set();self.missing_regions=set();self.region_retry_at=0
    def resolve(self,city_ids,progress=lambda _:None):
        ids={ident(i) for i in city_ids};ids.discard(None)
        for batch in batches(ids-set(self.cities)-self.missing_cities,500):
            progress('ATI shahar lug‘ati · '+str(len(batch))+' ta ID')
            data=self.client.request('POST',CITIES,body={'ids':batch})
            if not isinstance(data,dict) or not isinstance(data.get('cities'),list):raise ATIError('response','Shahar ma’lumotnomasi formati noto‘g‘ri.')
            for item in data['cities']:
                if ident(asdict(item).get('city_id')):self.cities[int(item['city_id'])]=item
            self.missing_cities.update(set(batch)-set(self.cities))
        ids2={ident(self.cities[i].get('country_id')) for i in ids if i in self.cities};ids2.discard(None)
        for batch in batches(ids2-set(self.countries)-self.missing_countries,500):
            progress('ATI mamlakat lug‘ati · '+str(len(batch))+' ta ID')
            data=self.client.request('POST',COUNTRIES,body={'ids':batch})
            if not isinstance(data,dict) or not isinstance(data.get('countries'),list):raise ATIError('response','Mamlakat ma’lumotnomasi formati noto‘g‘ri.')
            for item in data['countries']:
                if ident(asdict(item).get('country_id')):self.countries[int(item['country_id'])]=item
            self.missing_countries.update(set(batch)-set(self.countries))
        ids3={ident(self.cities[i].get('region_id')) for i in ids if i in self.cities};ids3.discard(None)
        for batch in batches(ids3-set(self.regions)-self.missing_regions,500) if time.monotonic()>=self.region_retry_at else []:
            # region is a display filter only; failure does not fabricate region names.
            try:
                progress('ATI viloyat lug‘ati · '+str(len(batch))+' ta ID')
                data=self.client.request('POST',REGIONS,body={'ids':batch})
                for item in aslist(asdict(data).get('regions')):
                    if ident(asdict(item).get('region_id')):self.regions[int(item['region_id'])]=item
                self.missing_regions.update(set(batch)-set(self.regions))
            except ATIError as e:
                if e.code in ('unauthorized','rate_limit'):raise
                self.region_retry_at=time.monotonic()+180;break
    def city(self,city_id):
        id=ident(city_id);c=asdict(self.cities.get(id))
        ctr=asdict(self.countries.get(ident(c.get('country_id'))));reg=asdict(self.regions.get(ident(c.get('region_id'))))
        return {'id':id,'type':2,'name':c.get('name') or '', 'region':reg.get('name') or '', 'region_id':ident(c.get('region_id')), 'country_id':ident(c.get('country_id')), 'country':str(ctr.get('iso_3166_alpha2') or '').upper(),'country_name':ctr.get('name') or '', 'lat':number(asdict(c.get('geo_point')).get('lat')), 'lon':number(asdict(c.get('geo_point')).get('lon'))}
    def resolve_countries(self,ids):
        ids={ident(i) for i in ids};ids.discard(None)
        for batch in batches(ids-set(self.countries),500):
            data=self.client.request('POST',COUNTRIES,body={'ids':batch})
            if not isinstance(data,dict) or not isinstance(data.get('countries'),list):raise ATIError('response','Mamlakat ma’lumotnomasi formati noto‘g‘ri.')
            for item in data['countries']:
                if ident(asdict(item).get('country_id')):self.countries[int(item['country_id'])]=item
    def resolve_regions(self,ids):
        ids={ident(i) for i in ids};ids.discard(None)
        for batch in batches(ids-set(self.regions),500):
            data=self.client.request('POST',REGIONS,body={'ids':batch})
            if not isinstance(data,dict) or not isinstance(data.get('regions'),list):raise ATIError('response','Viloyat ma’lumotnomasi formati noto‘g‘ri.')
            for item in data['regions']:
                if ident(asdict(item).get('region_id')):self.regions[int(item['region_id'])]=item
        self.resolve_countries([self.regions[i].get('country_id') for i in ids if i in self.regions])
    def geo(self,typ,i):
        i=ident(i)
        if typ==2:return self.city(i)
        obj=asdict((self.countries if typ==0 else self.regions).get(i))
        ctr=obj if typ==0 else asdict(self.countries.get(ident(obj.get('country_id'))))
        return {'id':i,'type':typ,'name':obj.get('name') or '', 'region':obj.get('name') or '' if typ==1 else '', 'region_id':i if typ==1 else None, 'country_id':i if typ==0 else ident(obj.get('country_id')), 'country':str(ctr.get('iso_3166_alpha2') or '').upper(),'country_name':ctr.get('name') or ''}
    def resolve_geo(self,points):
        self.resolve([i for t,i in points if t==2])
        self.resolve_regions([i for t,i in points if t==1])
        self.resolve_countries([i for t,i in points if t==0])
    def cached_suggestions(self,query):
        if len(place_key(query))<2:return []
        out=[]
        for typ,items in ((0,self.countries),(1,self.regions),(2,self.cities)):
            for i in list(items):
                rank=suggestion_rank(query,items[i].get('name') and {'name':items[i]['name']} or {})
                if rank is None:continue
                r=self.geo(typ,i)
                if r.get('country'):out.append((rank,r))
        out.sort(key=lambda x:(x[0],x[1]['type'],x[1]['name']))
        return [r for _,r in out[:20]]
    def suggestions(self,query):
        query=str(query).strip()[:100]
        if len(query)<2:return []
        data=self.client.request('POST',SUGGEST,body={'prefix':remote_prefix(query),'suggestion_types':7,'limit':20})
        points=[]
        for s in aslist(asdict(data).get('suggestions')):
            s=asdict(s);typ={1:2,2:1,4:0}.get(s.get('type'))
            if typ is None:continue
            obj=asdict(s.get({2:'city',1:'region',0:'country'}[typ]))
            i=ident(obj.get('id'))
            if i and (typ,i) not in points:points.append((typ,i))
        self.resolve_geo(points)
        return [g for t,i in points if (g:=self.geo(t,i))['name'] and g['country']]
    def load_bodies(self):
        if self.body_loaded:return
        # Current dictionary returns BOTH unique TypeId and its bit mask.
        data=self.client.request('GET',CAR_TYPES)
        if not isinstance(data,list):raise ATIError('response','Kuzov ma’lumotnomasi formati noto‘g‘ri.')
        for r in data:
            if not isinstance(r,dict):continue
            try:
                a=r['attributes'];i=int(r['dictionary_item_id']);mask=int(a['mask']);name=str(a['car_type'])
                if mask>0:self.bodies[i]={'id':i,'mask':mask,'name':name}
            except (KeyError,ValueError,TypeError):continue
        if not self.bodies:raise ATIError('response','ATI kuzov turlari olinmadi.')
        self.body_loaded=True
    def load_loading_types(self):
        if self.loading_loaded:return
        data=self.client.request('GET',LOADING_TYPES)
        if not isinstance(data,list):raise ATIError('response','Yuklash usullari lug‘ati olinmadi.')
        for x in data:
            if not isinstance(x,dict):continue
            i=x.get('dictionary_item_id')
            if not isinstance(i,int):continue
            attrs=asdict(x.get('attributes')) or asdict(x.get('attributes_dictionary'))
            name=next((str(attrs[k]) for k in ('load_type','name','Name','load_type_name','name_rus','name_ru') if attrs.get(k)),None)
            if not name:
                name=next((v for v in attrs.values() if isinstance(v,str) and any(c.isalpha() for c in v)),None)
            if name:self.loading_types[i]={'id':i,'name':name}
        self.loading_loaded=True
    def load_currencies(self):
        if self.currency_loaded:return
        data=self.client.request('GET',CURRENCY,{'attributeFieldFormat':2})
        if not isinstance(data,list):raise ATIError('response','Valyuta lug‘ati formati noto‘g‘ri.')
        for item in data:
            try:
                i=int(item['dictionary_item_id'])
                a=asdict(item.get('attributes_dictionary')) or asdict(item.get('attributes'))
                code=currency_from_attributes(a)
                if code:self.currencies[i]=code
            except (TypeError,KeyError,ValueError):pass
        if not self.currencies:raise ATIError('response','ATI valyuta lug‘ati aniqlanmadi.')
        self.currency_loaded=True
    def body_names(self,ids):
        return [self.bodies[i]['name'] if i in self.bodies else f'ATI #{i}' for i in ids]
    def currency(self,i):
        return self.currencies.get(i,'ATI valyuta #'+str(i) if i is not None else '')
    def mask(self,ids):
        val=0
        for i in ids:
            if i not in self.bodies:raise ATIError('validation','Kuzov turini ATI ro‘yxatidan tanlang.')
            val|=self.bodies[i]['mask']
        return val
