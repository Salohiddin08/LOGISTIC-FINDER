"""Session-scoped ATI caches and separate API status; no private ATI data written in SQLite."""
import threading,time,json,os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from ati_client import *
from ati_matcher import *
from ati_auth import TokenVault
from fx import rate_display

def status(code,message):return {'code':code,'message':message}
class ATIService:
    def __init__(self,base,transport=None,exchange=None):
        self.exchange=exchange;self._filter_cache=None
        self.vault=TokenVault(base);self.transport=transport;self.lock=threading.RLock();self.route_lock=threading.RLock();self.suggest_lock=threading.RLock();self.contact_lock=threading.RLock();self.catalog_lock=threading.RLock();self.scan_guard=threading.RLock();self.scan_stop=threading.Event();self.scan_thread=None;self.scanning=False;self.load_view=();self.rejections={};self.phase='';self.phase_at=0;self.scan_started=0;self.scan_baseline=0;self.downloaded=0;self.last_scan_end=0;self.geo_cache=Path(base)/'ati_public_geo_cache.json';self.cache_enabled=transport is None;self._geo_saved=0;self._geo_size=None
        self.gate=RequestGate();self.body_retry_at=self.currency_retry_at=0;self.client=ATIClient(self.vault.get(),transport,self.gate);self.cat=Catalogs(self.client);self.truck_client=ATIClient(self.vault.get(),transport,self.gate);self.truck_cat=Catalogs(self.truck_client);self.truck_firms={};self.contact_client=ATIClient(self.vault.get(),self.transport,self.gate);self.contact_firms={};self.contact_cache={};self.suggest_cat=Catalogs(ATIClient(self.vault.get(),self.transport,self.gate));self.ui_cat=Catalogs(ATIClient(self.vault.get(),self.transport,self.gate))
        self.load_status=status('idle','Hali tekshirilmagan');self.truck_status=status('idle','Hali tekshirilmagan')
        self.rows={};self.skip=0;self.total=0;self.snapshot_time=0;self.refreshed=0;self.last_refresh=0
        self.firms={};self.blocked=None;self.checked_at=0;self.new_count=0
        self.restore_geo()
    def restore_geo(self):
        if not self.cache_enabled:return
        try:
            if time.time()-self.geo_cache.stat().st_mtime>86400*7 or self.geo_cache.stat().st_size>4000000:return
            data=json.loads(self.geo_cache.read_text(encoding='utf-8'))
            for k in ('cities','countries','regions'):
                rows={int(i):r for i,r in asdict(data.get(k)).items() if str(i).isdigit() and isinstance(r,dict)}
                getattr(self.cat,k).update(rows);getattr(self.truck_cat,k).update(rows)
            bodies={int(i):{'id':int(i),'name':r['name'],'mask':r['mask']} for i,r in asdict(data.get('bodies')).items() if str(i).isdigit() and isinstance(r,dict) and isinstance(r.get('name'),str) and isinstance(r.get('mask'),int) and r['mask']>0}
            currencies={int(i):v for i,v in asdict(data.get('currencies')).items() if str(i).isdigit() and isinstance(v,str) and len(v)==3 and v.isascii() and v.isalpha()}
            for cat in (self.cat,self.truck_cat,self.ui_cat):
                if bodies:cat.bodies.update(bodies);cat.body_loaded=True
                if currencies:cat.currencies.update(currencies);cat.currency_loaded=True
        except (OSError,ValueError,TypeError):pass
    def save_geo(self):
        if not self.cache_enabled:return
        try:
            keys={'cities':('city_id','name','region_id','country_id','geo_point'),'countries':('country_id','name','iso_3166_alpha2'),'regions':('region_id','country_id','name')}
            data={k:{i:{n:v[n] for n in fields if n in v} for i,v in getattr(self.cat,k).items()} for k,fields in keys.items()}
            data['bodies']={i:{k:r[k] for k in ('name','mask')} for i,r in self.cat.bodies.items() if 'name' in r and 'mask' in r} if self.cat.body_loaded else {}
            data['currencies']=dict(self.cat.currencies) if self.cat.currency_loaded else {}
            raw=json.dumps(data,ensure_ascii=False,separators=(',',':'))
            if len(raw.encode('utf-8'))<=4000000:
                tmp=self.geo_cache.with_suffix('.tmp');tmp.write_text(raw,encoding='utf-8');os.replace(tmp,self.geo_cache)
        except (OSError,ValueError,TypeError):pass
    def set_phase(self,message):
        self.phase=message;self.phase_at=time.monotonic()
    def scan_progress(self):
        now=time.monotonic();end=now if self.scanning else (self.last_scan_end or now)
        elapsed=max(0,end-self.scan_started) if self.scan_started else 0
        done=min(self.skip,self.total);remaining=max(0,min(self.total,10000)-done)
        completed=max(0,done-self.scan_baseline)
        estimate=round(elapsed/completed*remaining) if completed and remaining and self.scanning else (0 if self.total and not remaining else None)
        return {'elapsed':round(elapsed),'eta':estimate,'downloaded':min(self.downloaded,self.total),'received':self.rejections.get('received',0),'phase_seconds':round(now-self.phase_at) if self.scanning and self.phase_at else 0}
    def state(self):
        return {'configured':bool(self.vault.get()),'loads':dict(self.load_status),'trucks':dict(self.truck_status),
                'cached_loads':len(self.rows),'total':self.total,'scanned':min(self.skip,self.total),'new_count':self.new_count,'updated':self.refreshed,'scanning':self.scanning,'phase':self.phase,'rejections':dict(self.rejections),**self.scan_progress()}
    def reset(self):
        self._filter_cache=None
        self.gate=RequestGate();self.body_retry_at=self.currency_retry_at=0;self.client=ATIClient(self.vault.get(),self.transport,self.gate);self.cat=Catalogs(self.client);self.truck_client=ATIClient(self.vault.get(),self.transport,self.gate);self.truck_cat=Catalogs(self.truck_client);self.truck_firms={};self.contact_client=ATIClient(self.vault.get(),self.transport,self.gate);self.contact_firms={};self.contact_cache={};self.suggest_cat=Catalogs(ATIClient(self.vault.get(),self.transport,self.gate));self.ui_cat=Catalogs(ATIClient(self.vault.get(),self.transport,self.gate));self.rows={};self.load_view=();self.rejections={};self.phase='';self.skip=self.total=self.downloaded=0;self.scan_started=self.phase_at=0;self.last_scan_end=0
        self.snapshot_time=self.refreshed=self.last_refresh=0;self.firms={};self.blocked=None;self.checked_at=0;self.new_count=0
        self.load_status=status('idle','Hali tekshirilmagan');self.truck_status=status('idle','Hali tekshirilmagan')
        self.restore_geo()
    def configure(self,q):
        with self.scan_guard:
            self.scan_stop.set()
            if self.scan_thread and self.scan_thread.is_alive():self.scan_thread.join()
            with self.lock,self.route_lock,self.suggest_lock,self.catalog_lock,self.contact_lock:
                if q.get('clear'):self.vault.clear()
                else:self.vault.set(q.get('token',''),bool(q.get('remember',False)))
                self.reset();return self.state()
    def check(self):
        # A skip=0 probe invalidates ATI's current pagination snapshot; do not
        # perform it during an active scan. Truck check uses independent lock.
        with self.scan_guard:
            if not self.scanning:
                with self.lock:
                    try:
                        self.client.loads(0,1);self.load_status=status('ok','Yuklar API ishlayapti.')
                        self.rows={};self.load_view=();self.skip=self.total=0;self.snapshot_time=self.refreshed=self.last_refresh=0
                    except ATIError as e:
                        self.load_status=status(e.code,str(e));self.rows={};self.load_view=();self.refreshed=0
            with self.route_lock:
                try:
                    self.truck_client.trucks({'page':1,'items_per_page':10,'filter':{}},False)
                    self.truck_status=status('ok','Haqiqiy mashinalar API ishlayapti.')
                except ATIError as e:self.truck_status=status(e.code,str(e))
            return self.state()
    def refresh_blacklist(self,client=None,store=True):
        client=client or self.client
        try:data=client.request('GET',LISTS,{'withArchived':'false'})
        except ATIError as e:
            if e.code in ('unauthorized','rate_limit','network'):raise
            raise ATIError('trust_unavailable','ЧС (qora ro‘yxat) ma’lumotlariga ruxsat yo‘q. Ishonchli yuk/mashina ko‘rsatilmaydi.') from None
        if not isinstance(data,list):raise ATIError('trust_unavailable','Qora ro‘yxatni tekshirib bo‘lmadi.')
        blocked=set()
        for row in data:
            if not isinstance(row,dict) or 'type' not in row:raise ATIError('trust_unavailable','Firma ro‘yxati formati noma’lum.')
            if row.get('type') not in (2,'2'):continue
            if 'elements' not in row or not isinstance(row.get('elements'),list):
                listid=str(row.get('id') or '')
                import uuid
                try:uuid.UUID(listid)
                except (ValueError,AttributeError):raise ATIError('trust_unavailable','Qora ro‘yxat identifikatori yo‘q.') from None
                detail=client.request('GET',LISTS+'/'+listid)
                row=asdict(detail)
                if not isinstance(row.get('elements'),list):raise ATIError('trust_unavailable','Qora ro‘yxat a’zolarini olish imkoni bo‘lmadi.')
            for e in row['elements']:
                ati=str(asdict(e).get('ati_id') or '')
                if not ati:raise ATIError('trust_unavailable','Qora ro‘yxat a’zosi aniqlanmadi.')
                blocked.add(ati)
        if store:self.blocked=blocked;self.checked_at=time.monotonic()
        return blocked
    def firm_details(self,ids,client=None,cache=None):
        client=client or self.client;cache=self.firms if cache is None else cache
        now=time.monotonic()
        valid={str(i) for i in ids if str(i).isdigit()}
        unknown=[i for i in valid if i not in cache or now-cache[i][0]>180]
        for batch in batches(unknown,100):
            data=client.request('POST',FIRMS,body=batch)
            if not isinstance(data,list):raise ATIError('trust_unavailable','Firmalar reputatsiyasi formati noma’lum.')
            got={str(x.get('ati_id')):x for x in data if isinstance(x,dict) and str(x.get('ati_id')) in batch}
            for i in batch:cache[i]=(now,got.get(i,{}))
        return {i:cache[i][1] for i in valid if i in cache}
    def get_catalog(self):
        with self.catalog_lock:
            if self.cat.body_loaded:return {'bodies':list(self.cat.bodies.values())}
            self.ui_cat.load_bodies()
            return {'bodies':list(self.ui_cat.bodies.values())}
    def loading_catalog(self):
        with self.catalog_lock:
            self.ui_cat.load_loading_types()
            return {'types':list(self.ui_cat.loading_types.values())}
    def suggestions(self,q):
        query=str(q.get('query','')).strip()[:100]
        if q.get('local_only'):
            # Independent immutable dictionary snapshot: a slow external
            # autocomplete request cannot block the initial local dropdown.
            cat=Catalogs(self.client)
            for k in ('cities','countries','regions'):
                getattr(cat,k).update(getattr(self.suggest_cat,k).copy())
                getattr(cat,k).update(getattr(self.cat,k).copy())
            return {'cities':cat.cached_suggestions(query),'cached':True}
        with self.suggest_lock:
            for k in ('cities','countries','regions'):
                getattr(self.suggest_cat,k).update(getattr(self.cat,k).copy())
            local=self.suggest_cat.cached_suggestions(query)
            if not q.get('full_search') and local and any(suggestion_rank(query,x)==(0,0) for x in local):
                return {'cities':local,'cached':True}
            try:
                remote=self.suggest_cat.suggestions(query)
                merged={(x['type'],x['id']):x for x in local+remote}
                return {'cities':sorted(merged.values(),key=lambda x:(suggestion_rank(query,x) or (3,0),x['type'],x['name']))[:20],'cached':False}
            except ATIError as e:
                if local and e.code in ('network','http','rate_limit'):return {'cities':local,'cached':True,'partial':True}
                raise
    def reject(self,key,n=1):
        self.rejections[key]=self.rejections.get(key,0)+n
    def publish(self):
        self.load_view=tuple(self.rows.values())
    def _contact_key(self,r):
        return (r['id'],r['ati_id'],r['updated'],tuple(r.get('contact_ids',[])))
    def display_row(self,r,cat=None,snapshot=None):
        if snapshot is None:snapshot=self.exchange.snapshot() if self.exchange else {}
        currency=(cat or self.cat).currency(r.get('rate_currency_id')) if 'rate_currency_id' in r else None
        return rate_display(r,snapshot,currency)
    def _with_contact(self,r,snapshot=None):
        cached=self.contact_cache.get(self._contact_key(r))
        if cached and time.monotonic()-cached[0]<120:
            r=dict(r,contact=cached[1]['contact'],contact_status=cached[1]['status'])
        return self.display_row(r,snapshot=snapshot)
    def poll_loads(self,q):
        # A stable snapshot is filtered only once per query; pagination is local
        # and does not issue another ATI request or rerun currency formatting.
        view=self.load_view
        key=json.dumps({k:v for k,v in q.items() if k not in ('action','ui_page','ui_size')},sort_keys=True,ensure_ascii=False)
        # Recent-hours filters age with the clock; allow at most 5 seconds
        # between refreshes of relative-date filters.
        clock=int(time.time()/5) if number(q.get('recent_hours')) else 0
        key=(key,clock,self.cat.body_loaded,len(self.cat.bodies))
        cache=self._filter_cache
        if cache is not None and cache[0] is view and cache[1]==key:
            rows,other,routes,outside,other_filters=cache[2:]
        else:
            rows=[];other=[];route_counts={};outside=0;other_filters=0
            for r in view:
                if local_load_filter(r,q,self.cat):rows.append(r)
                else:
                    other.append(r)
                    if not cargo_scope(r,q.get('scope','cis')):outside+=1
                    else:other_filters+=1
                a,b=r['origin'],r['dest']
                k=(a.get('country') or '?',b.get('country') or '?')
                route_counts[k]=route_counts.get(k,0)+1
            rows.sort(key=lambda r:r['updated'],reverse=True)
            other.sort(key=lambda r:r['updated'],reverse=True)
            routes=[{'origin':a,'dest':b,'count':n} for (a,b),n in sorted(route_counts.items(),key=lambda x:(-x[1],x[0]))[:12]]
            self._filter_cache=(view,key,rows,other,routes,outside,other_filters)
        count=len(rows)
        # Existing programmatic clients can still request the full result;
        # the desktop UI always uses 60-row pagination.
        try:size=max(1,min(120,int(q['ui_size']))) if 'ui_size' in q else max(1,count)
        except (TypeError,ValueError,OverflowError):size=60
        pages=max(1,(count+size-1)//size)
        try:page=max(1,min(pages,int(q.get('ui_page',1))))
        except (TypeError,ValueError,OverflowError):page=1
        visible=rows[(page-1)*size:page*size]
        snapshot=self.exchange.snapshot() if self.exchange else {}
        rej=dict(self.rejections)
        if outside:rej['route']=outside
        if other_filters:rej['filters']=other_filters
        return {'rows':[self._with_contact(r,snapshot) for r in visible],'other_rows':[],'other_count':len(other),'route_counts':routes,'scanned':min(self.skip,self.total),'total':self.total,'has_more':self.skip<min(self.total,10000),'limited':self.total>10000,'updated':self.refreshed,'new_count':self.new_count,'filtered_count':count,'verified_total':len(view),'ui_page':page,'ui_pages':pages,'ui_size':size,'scanning':self.scanning,'phase':self.phase,'status':dict(self.load_status),'rejections':rej,**self.scan_progress()}
    def stop_loads(self):
        self.scan_stop.set();return {'stopping':self.scanning}
    def start_loads(self,q):
        with self.scan_guard:
            if not self.vault.get():raise ATIError('no_token','ATI.SU access_token kiriting.')
            if self.scan_thread and self.scan_thread.is_alive():return {'started':False,'scanning':True}
            if self.last_scan_end and time.monotonic()-self.last_scan_end<15 and self.refreshed and self.skip>=min(self.total,10000):
                return {'started':False,'scanning':False}
            self.scan_stop=threading.Event();stop=self.scan_stop
            self.scanning=True;self.scan_started=time.monotonic();self.scan_baseline=self.skip if q.get('resume') else 0;self.set_phase('Yuklar API bilan bog‘lanmoqda')
            self.load_status=status('loading','ATI.SU yuklari tekshirilmoqda…')
            self.scan_thread=threading.Thread(target=self._scan_loop,args=(stop,bool(q.get('resume'))),daemon=True)
            self.scan_thread.start()
            return {'started':True,'scanning':True}
    def _scan_loop(self,stop,resume):
        try:
            with self.lock:
                if stop.is_set():return
                previous=set(self.rows)
                if not resume or not self.snapshot_time or time.monotonic()-self.snapshot_time>830 or self.blocked is None:
                    self.rows={};self.load_view=();self.rejections={};self.new_count=0;self.skip=self.total=self.downloaded=self.scan_baseline=0
                    self.snapshot_time=time.monotonic();self.last_refresh=time.monotonic();self.refreshed=0
                    self.set_phase('Qora ro‘yxat tekshirilmoqda')
                    self.refresh_blacklist()
                else:
                    self.set_phase('Qora ro‘yxat qayta tekshirilmoqda')
                    self.refresh_blacklist()
                    self.rows={k:r for k,r in self.rows.items() if r['ati_id'] not in self.blocked};self.publish()
            with ThreadPoolExecutor(max_workers=1,thread_name_prefix='ati-page') as pool, ThreadPoolExecutor(max_workers=1,thread_name_prefix='ati-firm') as trust_pool:
                pending=None
                while not stop.is_set():
                    with self.lock:
                        if stop.is_set():break
                        if self.skip and self.skip>=min(self.total,10000):break
                        if time.monotonic()-self.snapshot_time>830:raise ATIError('stale','ATI snapshot muddati tugadi. Yangilashni qayta bosing.')
                        end=self.skip+min(100,10000-self.skip)
                        self.set_phase(f'ATI yuklar sahifasi {self.skip//100+1} olinmoqda')
                        data=pending.result() if pending is not None else self.client.loads(self.skip,end-self.skip)
                        self.validate_load_page(data)
                        total=max(0,int(data['total']))
                        # Only one additional request, after the initial snapshot exists.
                        pending=pool.submit(self.client.loads,end,min(100,10000-end)) if not stop.is_set() and end<min(total,10000) else None
                        self._load_page(1,stop,prefetched=data,trust_pool=trust_pool)
                        self.refreshed=time.time()
                        self.new_count=len(set(self.rows)-previous)
                        self.publish()
                    if stop.wait(.025):break
            with self.lock:
                if stop.is_set():self.load_status=status('paused','Yuklash to‘xtatildi. Qidirishni davom ettirishingiz mumkin.')
                else:self.load_status=status('ok','Yuklar tekshirildi.')
                self.phase=''
        except Exception as e:
            with self.lock:
                if stop.is_set():return
                if isinstance(e,ATIError):
                    self.load_status=status(e.code,str(e)+' · Bosqich: '+self.phase)
                    if e.code in ('unauthorized','no_token','trust_unavailable','forbidden'):
                        self.rows={};self.load_view=();self.firms={};self.blocked=None
                else:self.load_status=status('error','ATI ma’lumotini qayta ishlash xatosi: '+type(e).__name__+' · Bosqich: '+self.phase)
                self.phase=''
        finally:
            self.save_geo();self.scanning=False;self.last_scan_end=time.monotonic()
    @staticmethod
    def validate_load_page(data):
        if not isinstance(data,dict) or not isinstance(data.get('cargos'),list) or number(data.get('total')) is None:
            raise ATIError('response','Yuklar API javobi noto‘g‘ri.')
    def _load_page(self,page_count=1,stop=None,prefetched=None,trust_pool=None):
        end=self.skip;raw_pages=[]
        # First page is processed immediately. Subsequent batches reduce repeated
        # geographic lookups, while preserving ATI's 100-item pagination snapshot.
        for _ in range(page_count):
            if end and end>=min(self.total,10000):break
            if stop is not None and stop.is_set() and raw_pages:break
            take=min(100,10000-end)
            if take<=0:break
            self.set_phase(f'ATI yuklar sahifasi {end//100+1} olinmoqda')
            data=prefetched if prefetched is not None else self.client.loads(end,take)
            prefetched=None
            self.validate_load_page(data)
            self.total=max(0,int(data['total']));raw_pages.extend(data['cargos'])
            end+=take;self.downloaded=end;self.reject('received',len(data['cargos']))
        if end==self.skip:return
        raw=[]
        for r in raw_pages:
            reason=cargo_rejection(r)
            if reason:
                self.reject(reason)
                if isinstance(r,dict):
                    key=str(r.get('cargo_id'));old=self.rows.get(key)
                    if old and str(r.get('updated_at') or '')>=old['updated']:self.rows.pop(key,None)
            else:raw.append(r)
        if not raw:self.skip=end;return
        ids=[]
        for r in raw:
            route=asdict(r.get('route'));ids.extend([asdict(route.get('loading')).get('city_id'),asdict(route.get('unloading')).get('city_id')])
        # Required company trust and geography checks are independent.
        # Overlap them while preserving the shared request pacing and fail-closed rules.
        firm_future=trust_pool.submit(self.firm_details,[r.get('ati_id') for r in raw]) if trust_pool else None
        self.set_phase('Shahar va mamlakatlar tekshirilmoqda')
        self.cat.resolve(ids,self.set_phase)
        geo_size=tuple(len(getattr(self.cat,k)) for k in ('cities','countries','regions'))
        if geo_size!=self._geo_size and time.monotonic()-self._geo_saved>=30:
            self.save_geo();self._geo_saved=time.monotonic();self._geo_size=geo_size
        relevant=[]
        for r in raw:
            route=asdict(r.get('route'));a=self.cat.city(asdict(route.get('loading')).get('city_id'));b=self.cat.city(asdict(route.get('unloading')).get('city_id'))
            if a.get('name') and a.get('country') and b.get('name') and b.get('country'):relevant.append(r)
            else:
                self.reject('geo_missing')
                key=str(r.get('cargo_id'));old=self.rows.get(key)
                if old and str(r.get('updated_at') or '')>=old['updated']:self.rows.pop(key,None)
        if not relevant:
            if firm_future is not None:firm_future.result()
            self.skip=end;return
        self.set_phase('Kuzov va valyuta ma’lumotlari')
        try:
            if self.ui_cat.body_loaded:
                self.cat.bodies.update(self.ui_cat.bodies);self.cat.body_loaded=True
            elif time.monotonic()>=self.body_retry_at:self.cat.load_bodies()
        except ATIError as e:
            if e.code in ('unauthorized','rate_limit'):raise
            self.body_retry_at=time.monotonic()+180
        try:
            if time.monotonic()>=self.currency_retry_at:self.cat.load_currencies()
        except ATIError as e:
            if e.code in ('unauthorized','rate_limit'):raise
            self.currency_retry_at=time.monotonic()+180
        self.set_phase('Kompaniya reytingi va pretenziyalar · '+str(len({str(r.get('ati_id')) for r in relevant}))+' ta firma')
        info=firm_future.result() if firm_future is not None else self.firm_details([r.get('ati_id') for r in relevant])
        for r in relevant:
            key=str(r['cargo_id']);f=info.get(str(r.get('ati_id')),{})
            old=self.rows.get(key)
            if old and str(r.get('updated_at') or '')<old['updated']:continue
            reason=firm_rejection(f,self.blocked)
            if reason:
                self.reject(reason);self.rows.pop(key,None);continue
            row=normalize_cargo(r,self.cat,f)
            if row:self.rows[key]=row
            else:self.reject('geo_missing');self.rows.pop(key,None)
        self.skip=end
    def browse_loads(self,q):
        with self.lock:
            action=q.get('mode','refresh');previous=set(self.rows)
            if action not in ('refresh','more','filter'):raise ATIError('validation','Noma’lum yuk amali.')
            if action=='filter' and not self.refreshed:action='refresh'
            # Prevent repeated automatic requests across 40 desks; explicit refresh remains possible after 30 seconds.
            if action=='refresh' and self.last_refresh and time.monotonic()-self.last_refresh<30 and self.refreshed:action='filter'
            try:
                if action in ('refresh','more'):
                    self.load_status=status('loading','ATI.SU yuklari tekshirilmoqda…')
                    if action=='refresh' or time.monotonic()-self.snapshot_time>840:
                        self.rows={};self.load_view=();self.rejections={};self.skip=self.total=0;self.snapshot_time=time.monotonic()
                        self.refresh_blacklist();self.last_refresh=time.monotonic()
                    elif self.blocked is None or time.monotonic()-self.checked_at>180:
                        self.refresh_blacklist()
                        for k,r in list(self.rows.items()):
                            if r['ati_id'] in self.blocked:self.rows.pop(k,None)
                    # First three pages; more pages can be requested, snapshot stays fixed.
                    for _ in range(3 if action=='refresh' else 3):
                        if self.skip and self.skip>=min(self.total,10000):break
                        self._load_page()
                    self.save_geo();self.refreshed=time.time();self.publish();self.new_count=len(set(self.rows)-previous) if previous else 0
                    self.load_status=status('ok','Yuklar API ishlayapti.')
                # Never display cached contact-specific data after authorization was revoked.
                if not self.vault.get():raise ATIError('no_token','ATI.SU access_token kiriting.')
                if self.load_status['code']!='ok':raise ATIError(self.load_status['code'],self.load_status['message'])
                if time.monotonic()-self.snapshot_time>840:raise ATIError('stale','Yangilash tugmasini bosing.')
                rows=[r for r in self.rows.values() if local_load_filter(r,q,self.cat)]
                rows.sort(key=lambda r:r['updated'],reverse=True)
                snapshot=self.exchange.snapshot() if self.exchange else {}
                return {'rows':[self.display_row(r,snapshot=snapshot) for r in rows],'scanned':min(self.skip,self.total),'total':self.total,'has_more':self.skip<min(self.total,10000),'limited':self.total>10000,'updated':self.refreshed,'new_count':self.new_count,'filtered_count':len(rows)}
            except ATIError as e:
                self.load_status=status(e.code,str(e));self.rows={};self.load_view=();self.skip=self.total=0;self.refreshed=0
                if e.code=='unauthorized':self.firms={};self.blocked=None
                raise
    def search_trucks(self,q):
        with self.route_lock:
            demo=q.get('demo') is True
            try:
                self.truck_status=status('loading','Transport qidirilmoqda…')
                query,a,b=truck_query(q,self.truck_cat)
                data=self.truck_client.trucks(query,demo)
                if not isinstance(data,dict) or not isinstance(data.get('trucks'),list):raise ATIError('response','Mashinalar API javobi noto‘g‘ri.')
                raw=[r for r in data['trucks'] if isinstance(r,dict) and r.get('truck_id')]
                accounts=asdict(data.get('accounts'));points=[]
                for r in raw:
                    points.append((2,asdict(r.get('loading')).get('city_id')))
                    points.extend((asdict(x).get('point_type'),asdict(x).get('point_id')) for x in aslist(r.get('unloading_list')) if asdict(x).get('point_type') in (0,1,2))
                self.truck_cat.resolve_geo(points);self.truck_cat.load_bodies()
                try:self.truck_cat.load_currencies()
                except ATIError as e:
                    if e.code in ('unauthorized','rate_limit'):raise
                if not demo:
                    blocked=self.refresh_blacklist(self.truck_client,False)
                    info=self.firm_details([r.get('ati_id') for r in raw],self.truck_client,self.truck_firms)
                else:info={}
                rows={};rejects={}
                for r in raw:
                    ati=str(r.get('ati_id') or '');firm=info.get(ati,{})
                    account=asdict(accounts.get(ati))
                    if not account:
                        # accounts mapping keys can differ; match actual ati_id.
                        account=next((x for x in accounts.values() if isinstance(x,dict) and str(x.get('ati_id'))==ati),{})
                    passport=asdict(account.get('passport'))
                    if not demo:
                        reason=firm_rejection(firm,blocked)
                        if not reason and (number(passport.get('negative_points_sum')) or 0)!=0:reason='risk'
                        if not reason and not truck_matches(r,q,self.truck_cat):reason='route'
                        if reason:
                            rejects[reason]=rejects.get(reason,0)+1;continue
                    row=normalize_truck(r,self.truck_cat,firm,account,q,demo)
                    if not demo and (not row['origin']['name'] or not row['dest']['name']):continue
                    key=row['id']
                    if key not in rows or row['updated']>=rows[key]['updated']:rows[key]=row
                snapshot=self.exchange.snapshot() if self.exchange else {}
                results=sorted((self.display_row(r,self.truck_cat,snapshot) for r in rows.values()),key=lambda x:x['updated'],reverse=True)
                self.truck_status=status('demo' if demo else 'ok','Demo · sinov natijalari' if demo else 'Haqiqiy transport API ishlayapti.')
                total=int(number(data.get('total_count')) or len(raw))
                return {'rows':results,'demo':demo,'total':total,'page':query['page'],'has_more':query['page']*query['items_per_page']<total,'hidden':max(0,int(number(data.get('hidden_count')) or 0)),'received':len(raw),'rejections':rejects}
            except ATIError as e:
                self.truck_status=status(e.code,str(e))
                if e.code=='forbidden':
                    message='Mashinalar API uchun ruxsat yo‘q (403). ATI.SU haqiqiy transport qidiruviga alohida ruxsat kerak. Demo avtomatik yoqilmaydi.'
                    self.truck_status=status(e.code,message)
                    raise ATIError(e.code,message) from None
                raise
    def load_contact(self,q):
        if not self.contact_lock.acquire(blocking=False):
            return {'contact':'','status':'busy','message':'Oldingi kontakt so‘rovi davom etmoqda. Birozdan keyin qayta bosing.'}
        try:
            key=str(q.get('id',''))
            r=next((x for x in self.load_view if x['id']==key),None)
            if not r:raise ATIError('stale','Bu yuk joriy tekshirilgan ro‘yxatda yo‘q. Yangilang.')
            cache_key=self._contact_key(r)
            cached=self.contact_cache.get(cache_key)
            if cached and time.monotonic()-cached[0]<120:return dict(cached[1])
            if r.get('contact'):
                return {'contact':r['contact'],'status':'available'}
            if not r.get('contact_ids'):
                return {'contact':'','status':'not_listed','message':'Yukda kontakt ID berilmagan.'}
            # Use recent trust results, otherwise verify independently of scan.
            now=time.monotonic()
            blocked=self.blocked if self.blocked is not None and now-self.checked_at<180 else self.refresh_blacklist(self.contact_client,False)
            prior=self.firms.get(r['ati_id'])
            firm=prior[1] if prior and now-prior[0]<180 else self.firm_details([r['ati_id']],self.contact_client,self.contact_firms).get(r['ati_id'])
            if not safe_firm(firm,blocked):raise ATIError('trust_unavailable','Kompaniya tekshiruvdan o‘tmadi.')
            out=[];names=[];denied=False
            ids={int(i) for i in r.get('contact_ids',[])}
            path=f'/v1.0/firms/{r["ati_id"]}/contacts'
            # Official firm-summary endpoint returns contact IDs; only the
            # IDs present on the selected freight listing may be displayed.
            try:
                if len(ids)>1:
                    data=self.contact_client.request('GET',path+'/summary')
                    if not isinstance(data,list):raise ATIError('response','ATI kontaktlar javobi noto‘g‘ri.')
                    contacts=[c for c in data if isinstance(c,dict) and ident(c.get('contact_id')) in ids]
                else:
                    data=self.contact_client.request('GET',path+'/'+str(next(iter(ids)))+'/summary')
                    contacts=[data] if isinstance(data,dict) else []
                for c in contacts:
                    value=names_of_contact(c)
                    if value and any(isinstance(c.get(k),str) and c[k].strip() for k in ('phone','mobile_phone','telephone','mobile','messenger_phone')):
                        out.append(value)
                    elif isinstance(c.get('name'),str) and c['name'].strip():
                        names.append(c['name'].strip())
            except ATIError as e:
                if e.code in ('forbidden','payment_required'):denied=True
                elif e.code!='not_found':raise
            value='; '.join(dict.fromkeys(out))
            name_text='; '.join(dict.fromkeys(names))
            result={'contact':value,'status':'available' if value else 'forbidden' if denied else 'name_only' if names else 'unavailable',
                    'message':'' if value else 'ATI kontaktga ruxsat bermadi.' if denied else name_text+' · Telefon raqamini ATI API bermadi.' if names else 'ATI ushbu e’lon kontaktini qaytarmadi.'}
            # The listing may have changed while the contact API was responding.
            if not any(self._contact_key(x)==cache_key for x in self.load_view):
                raise ATIError('stale','Yuk yangilandi yoki o‘chirildi. Uni qayta tanlang.')
            self.contact_cache[cache_key]=(time.monotonic(),result)
            # In-memory, short lifetime. Never persist private contact data.
            if len(self.contact_cache)>512:
                self.contact_cache={k:v for k,v in self.contact_cache.items() if time.monotonic()-v[0]<120}
            return result
        finally:self.contact_lock.release()
    def dispatch(self,q):
        action=q.get('action')
        if action=='settings':return self.configure(q)
        if action=='check':return self.check()
        if action=='catalog':return self.get_catalog()
        if action=='loading_catalog':return self.loading_catalog()
        if action=='suggest':return self.suggestions(q)
        if action=='loads':return self.browse_loads(q)
        if action=='start_loads':return self.start_loads(q)
        if action=='poll_loads':return self.poll_loads(q)
        if action=='stop_loads':return self.stop_loads()
        if action=='trucks':return self.search_trucks(q)
        if action=='contact':return self.load_contact(q)
        raise ATIError('validation','Noma’lum ATI amali.')
