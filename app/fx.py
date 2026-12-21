"""Read-only official CBU reference rates. No ATI credentials or freight sent."""
import json, re, threading, time, urllib.request, os
from pathlib import Path
from datetime import datetime, date, timezone, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CBU_URL='https://cbu.uz/uz/arkhiv-kursov-valyut/json/'
MAX_DAYS=7
TASHKENT=timezone(timedelta(hours=5))
def today_uz():
    return datetime.now(TASHKENT).date()

def dec(v):
    if isinstance(v,bool):return None
    try:
        x=Decimal(str(v).strip().replace(',','.'))
        return x if x.is_finite() and x>0 else None
    except (InvalidOperation,ValueError,TypeError):return None

def parse_cbu(data,today=None):
    """Select latest same effective date; honor Nominal, reject future/old rates."""
    if not isinstance(data,list):raise ValueError('Kurs formati noto‘g‘ri')
    today=today or today_uz();found={}
    for item in data:
        if not isinstance(item,dict) or item.get('Ccy') not in ('USD','RUB'):continue
        try:
            try:d=datetime.strptime(str(item['Date']),'%d.%m.%Y').date()
            except (ValueError,KeyError):continue
            r,n=dec(item.get('Rate')),dec(item.get('Nominal'))
            if r is None or n is None or not 0<r/n<10000000 or not 0<=(today-d).days<=MAX_DAYS:continue
            key=(d,item['Ccy']);val=r/n
            if key in found and found[key]!=val:raise ValueError('Kurslar bir-biriga mos emas')
            found[key]=val
        except (KeyError,TypeError,InvalidOperation,OverflowError):continue
    for d in sorted({d for d,c in found},reverse=True):
        if (d,'USD') in found and (d,'RUB') in found:
            usd,rub=found[d,'USD'],found[d,'RUB']
            ratio=usd/rub
            if not Decimal('0.01')<=ratio<=Decimal('100000'):raise ValueError('Kurs qiymati noto‘g‘ri')
            return {'date':d.isoformat(),'usd_uzs':str(usd),'rub_uzs':str(rub)}
    raise ValueError('USD va RUB bir xil sanadagi kursi topilmadi')

def valid_snapshot(s,today=None):
    if not isinstance(s,dict):return False
    try:
        days=((today or today_uz())-date.fromisoformat(s['date'])).days
        usd,rub=dec(s.get('usd_uzs')),dec(s.get('rub_uzs'))
        return 0<=days<=MAX_DAYS and usd is not None and rub is not None and Decimal('0.01')<=usd/rub<=Decimal('100000')
    except (KeyError,ValueError,TypeError,InvalidOperation):return False

def fetch_cbu():
    req=urllib.request.Request(CBU_URL,headers={'Accept':'application/json','User-Agent':'LogisticFinder/4.0'})
    with urllib.request.urlopen(req,timeout=10) as res:
        body=res.read(1_000_001)
        if len(body)>1_000_000:raise ValueError('Kurs javobi juda katta')
    return json.loads(body)

class Exchange:
    """Refresh asynchronously, with bounded public-only cache. Never blocks search."""
    def __init__(self,base,fetch=fetch_cbu,clock=time.monotonic,today=today_uz):
        self.path=Path(base)/'cbu_rub_usd_cache.json';self.fetch=fetch;self.clock=clock;self.today=today
        self.lock=threading.Lock();self.rate=None;self.status='idle';self.next_at=0;self.worker=None
        try:
            if self.path.stat().st_size<=4096:
                data=json.loads(self.path.read_text(encoding='utf-8'))
                if valid_snapshot(data,self.today()):
                    self.rate={k:data[k] for k in ('date','usd_uzs','rub_uzs')};self.status='cached'
        except (OSError,ValueError,TypeError,KeyError):pass
    def trigger(self,force=False):
        with self.lock:
            if self.worker and self.worker.is_alive():return
            if not force and self.clock()<self.next_at:return
            self.status='refreshing'
            self.worker=threading.Thread(target=self._work,daemon=True,name='cbu-fx')
            self.worker.start()
    def _work(self):
        try:
            parsed=parse_cbu(self.fetch(),self.today())
            try:
                self.path.parent.mkdir(parents=True,exist_ok=True)
                tmp=self.path.with_suffix('.tmp')
                tmp.write_text(json.dumps(parsed),encoding='utf-8')
                os.replace(tmp,self.path)
            except OSError:pass
            with self.lock:self.rate=parsed;self.status='ok';self.next_at=self.clock()+3600
        except Exception:
            # No arbitrary rate, no sensitive error text.
            with self.lock:
                self.status='cached' if valid_snapshot(self.rate,self.today()) else 'unavailable'
                self.next_at=self.clock()+120
    def snapshot(self,refresh=True):
        if refresh:self.trigger()
        with self.lock:
            r=dict(self.rate) if valid_snapshot(self.rate,self.today()) else None
            state=self.status
        if r:
            r['rub_per_usd']=str(Decimal(r['usd_uzs'])/Decimal(r['rub_uzs']))
            r.update(source='CBU',status=state,available=True)
            return r
        return {'source':'CBU','available':False,'status':state}

def usd_amount(value,snapshot):
    v=dec(value)
    if v is None or not isinstance(snapshot,dict) or not snapshot.get('available'):return None
    usd,rub=dec(snapshot.get('usd_uzs')),dec(snapshot.get('rub_uzs'))
    if usd is None or rub is None:return None
    try:return (v*rub/usd).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    except (InvalidOperation,OverflowError):return None

def grouped(v,decimals=False):
    d=dec(v)
    if d is None:return str(v)
    if decimals:return f'{d:,.2f}'.replace(',',' ')
    return f'{d:,.2f}'.rstrip('0').rstrip('.').replace(',',' ')

def currency_code(value):
    """Only explicit codes/symbols/recognized modern currency names; never infer by ID."""
    s=' '.join(str(value or '').strip().casefold().replace('ё','е').split()).strip('.')
    clean=re.sub(r'[^\w$₽€¥₸]','',s)
    aliases={
        'RUB':('rub','₽','руб','рубль','рубли','рублей','российскийрубль','российскиерубли','рубльроссийский','рублирф','рубльрф','российскийруб','рублейрф','рубл','russianruble','russianrouble','russianrubles','russianroubles','rubl','rossiyarubli','россиярубль','руброссии'),
        'USD':('usd','$','us$','доллар','доллары','долларсша','долларысша','долл','usdollar','usdollars','americandollar','aqshdollari'),
        'EUR':('eur','€','евро','euro'), 'UZS':('uzs','сум','сўм','som','sum','uzbeksum','uzbeksom','uzbekistansum'),
        'KZT':('kzt','₸','тенге','kazakhtenge','kazakhstanitenge'), 'CNY':('cny','rmb','¥','юань','chineseyuan','yuan'),
        'BYN':('byn','белорусскийрубль','belarusianruble'), 'KGS':('kgs','киргизскийсом','kyrgyzstani som'),
        'GBP':('gbp','£','фунтстерлингов'), 'JPY':('jpy','иена'), 'AED':('aed',),'TRY':('try',),'TJS':('tjs',),'TMT':('tmt',)
    }
    for code,values in aliases.items():
        if clean in values:return code
    return None

def currency_from_attributes(attrs):
    if not isinstance(attrs,dict):return None
    # Explicit ISO alpha-3 codes take precedence over generic currency symbols.
    normalized={str(k).casefold().replace('_','').replace('-',''):v for k,v in attrs.items() if isinstance(v,str)}
    explicit=[v.strip().upper() for k,v in normalized.items() if k in ('iso4217code','isocode','currencycode','ccy','code','iso4217') and re.fullmatch(r'[A-Za-z]{3}',v.strip())]
    if explicit:
        return explicit[0] if len(set(explicit))==1 else None
    values=[v for k,v in attrs.items() if isinstance(v,str) and not any(z in str(k).casefold() for z in ('vat','percent','nds','ндс','rate','курс','decimal','precision'))]
    candidates={c for v in values if v.strip() not in ('$','¥') and (c:=currency_code(v))}
    if len(candidates)==1:return candidates.pop()
    if len(candidates)>1:return None
    return next((v.strip() for k,v in normalized.items() if k in ('name','currencyname','nameeng','shortname') and v.strip()),None)

def fx_note(snapshot):
    if not snapshot or not snapshot.get('available'):return 'CBU kursi olinmadi — RUB asl qiymati saqlandi.'
    state=snapshot.get('status')
    k=' · saqlangan kurs' if state in ('cached','refreshing') else ''
    return 'CBU · '+snapshot['date']+k+' · 1 USD ≈ '+grouped(snapshot['rub_per_usd'],True)+' RUB'

def rate_display(row,snapshot,currency=None):
    """Structured price rows, without inventing an exchange rate or trip distance."""
    original=row.get('rate') or ''
    options=row.get('rate_options')
    if not isinstance(options,list):
        m=re.fullmatch(r'(\d+(?:\.\d+)?)\s+(RUB|USD|\$)',original.strip(),re.I)
        if not m:return row
        options=[{'amount':m.group(1),'label':''}];currency=m.group(2)
    else:currency=currency or row.get('rate_currency')
    code=currency_code(currency)
    currency_label=code or str(currency or 'Valyuta noma’lum')
    if not options:return row
    distance=dec(row.get('distance'))
    displays=[];cards=[]
    for x in options:
        amount=dec(x.get('amount'))
        if amount is None:continue
        label=str(x.get('label') or '')
        usd=usd_amount(amount,snapshot) if code=='RUB' else amount if code=='USD' else None
        original_amount=grouped(amount)
        # Rate per km is derived from the declared route distance, not an estimate.
        per_km=None;usd_per_km=None
        if distance is not None:
            try:
                per_km=grouped((amount/distance).quantize(Decimal('.01'),rounding=ROUND_HALF_UP),True)
                if code=='RUB' and snapshot and snapshot.get('available'):
                    rub,usd_rate=dec(snapshot.get('rub_uzs')),dec(snapshot.get('usd_uzs'))
                    if rub and usd_rate:
                        usd_per_km=grouped((amount*rub/usd_rate/distance).quantize(Decimal('.01'),rounding=ROUND_HALF_UP),True)
                elif code=='USD':usd_per_km=per_km
            except (InvalidOperation,OverflowError,ZeroDivisionError):pass
        usd_text=f'{usd:,.2f}'.replace(',',' ') if usd is not None else None
        text=original_amount+' '+currency_label
        if code=='RUB' and usd_text is not None:text='≈ '+usd_text+' USD ('+text+')'
        displays.append(text+(' · '+label if label else ''))
        cards.append({'label':label,'currency':currency_label,'amount':original_amount,'usd':usd_text if code=='RUB' else None,'per_km':per_km,'usd_per_km':usd_per_km if code=='RUB' else None})
    if not cards:return row
    result=dict(row,display_rate=' / '.join(displays),price_cards=cards)
    if code=='RUB':result['fx_note']=fx_note(snapshot)
    return result

def summary_display(row,snapshot):
    if row.get('currency')!='RUB':return row
    converted={k:usd_amount(row.get(k),snapshot) for k in ('median','mean','min','max')}
    if any(v is None for v in converted.values()):return dict(row,fx_note=fx_note(snapshot))
    return dict(row,usd={k:f'{v:,.2f}'.replace(',',' ') for k,v in converted.items()},fx_note=fx_note(snapshot))
