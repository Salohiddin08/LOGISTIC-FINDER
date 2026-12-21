"""Local, read-only logistics index. No AI, no external web service."""
import os,sys,time,threading,queue,json,secrets,webbrowser,subprocess,re
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from index28 import Index
from monitor import Monitor
from engine import parse,split_ads,country_of
from ati_service import ATIService
from ati_client import ATIError,CIS
from fx import Exchange,rate_display,summary_display
import login_window
from license_client import License,LicenseError
BASE=Path(__file__).resolve().parent
DATA=Path(os.environ['TRUCK_FINDER_DATA']) if os.environ.get('TRUCK_FINDER_DATA') else (Path(os.environ.get('LOCALAPPDATA',str(BASE)))/'TruckFinderPRO' if os.name=='nt' else BASE/'local_data')
DATA.mkdir(parents=True,exist_ok=True)
TOKEN=secrets.token_urlsafe(32)
BODY={'all','tent','ref','mega','tral','avtopoezd','container','flatbed'}
class Service:
    def __init__(self):
        self.license=License(DATA,BASE);self.store=Index(DATA/'index_v28.sqlite3');self.exchange=Exchange(DATA);self.ati=ATIService(DATA,exchange=self.exchange);self.events=queue.Queue();self.monitor=Monitor(DATA,self.store,self.events)
        self.groups=[];self.status='Ulanmagan';self.progress='Tayyor';self.reindex=True;self.scanning=False;self.login_busy=False
        self.lock=threading.RLock();self._counts_cache=None;self.logs=[];self.selected=self.store.setting('selected_groups28',[])
        threading.Thread(target=self.pump,daemon=True).start()
        threading.Thread(target=self.migrate,daemon=True).start()
        threading.Thread(target=self.license_watch,daemon=True).start()
    def migrate(self):
        try:
            old=DATA/'v2'/'index_v2.sqlite3'
            n=self.store.migrate(old,lambda a,b:setattr(self,'progress',f'Eski baza: {a}/{b}'))
            self.progress=f'Baza tayyor. Qayta tahlil: {n} xabar'
        except Exception as e:self.progress='Eski bazani ko‘chirishda xato: '+type(e).__name__
        finally:self.reindex=False
    def license_watch(self):
        while True:
            time.sleep(10)
            if self.ati.scanning:
                try:self.license.require('ati')
                except LicenseError:self.ati.stop_loads()
            if self.monitor.thread and self.monitor.thread.is_alive():
                try:self.license.require('telegram')
                except LicenseError:self.monitor.stop.set()
    def stop_protected(self):
        self.monitor.stop.set()
        self.ati.stop_loads()
    def ui_preferences(self,q=None):
        path=DATA/'ui_preferences.json'
        with self.lock:
            try:old=json.loads(path.read_text(encoding='utf-8'))
            except (OSError,ValueError):old={}
            prefs={'theme':'light' if old.get('theme')=='light' else 'dark','lang':'ru' if old.get('lang')=='ru' else 'uz'}
            if q is not None:
                for key,values in [('theme',('dark','light')),('lang',('uz','ru'))]:
                    if key in q:
                        if q[key] not in values:raise ValueError('Invalid preference')
                        prefs[key]=q[key]
                tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(prefs),encoding='utf-8');os.replace(tmp,path)
            return prefs
    def licensed_rpc(self,q):
        op=q.get('op')
        if not isinstance(op,str):raise ValueError('Invalid action')
        if op=='login' and self.license.token:raise LicenseError('logout_first',409)
        try:result=self.license.call(op,q.get('data',{}))
        finally:
            if op=='logout':self.stop_protected()
        if op=='login' and not self.reindex:
            try:
                self.license.require('telegram')
                if (DATA/'config.json').exists() and (DATA/'telegram.session').exists():self.connect()
            except (LicenseError,ValueError):pass
        return result
    def pump(self):
        while True:
            key,value=self.events.get()
            if key=='groups':
                self.groups=value
                ids={i for i,_ in value};self.selected=[i for i in self.selected if i in ids]
                if self.selected:self.monitor.commands.put(('select',self.selected))
            elif key=='status':self.status=value
            elif key=='progress':self.progress=value
            elif key=='scan_done':self.progress=value;self.scanning=False
            elif key=='offline':self.status='Ulanmagan';self.scanning=False
            elif key=='error':self.progress=str(value);self.scanning=False
            elif key=='log':self.logs=(self.logs+[str(value)])[-50:]
    def connect(self):
        self.license.require('telegram')
        if self.reindex:raise ValueError('Baza qayta tahlil qilinmoqda.')
        if self.login_busy:raise ValueError('Kirish oynasini yakunlang.')
        if not (DATA/'config.json').exists() or not (DATA/'telegram.session').exists():raise ValueError('Avval Telegramga kiring.')
        self.status='Ulanmoqda…';self.monitor.start()
    def login(self):
        self.license.require('telegram')
        with self.lock:
            if self.login_busy:return
            if self.reindex:raise ValueError('Qayta tahlil yakunlanishini kuting.')
            self.login_busy=True
        def run():
            ok=False
            try:
                self.monitor.stop.set()
                t=self.monitor.thread
                if t and t.is_alive():t.join(30)
                if t and t.is_alive():raise RuntimeError('Telegram hali uzilmagan. Qayta urinib ko‘ring.')
                self.status='Telegram kirish oynasi ochildi'
                cmd=[sys.executable,'--login-window',str(DATA)] if getattr(sys,'frozen',False) else [sys.executable,str(BASE/'login_window.py'),str(DATA)]
                ok=subprocess.call(cmd)==0
            except Exception as e:self.progress='Kirish xatosi: '+str(e)
            finally:self.login_busy=False
            if ok:
                self.progress='Telegramga kirildi'
                try:self.connect()
                except LicenseError:self.status='Ulanmagan'
            else:self.status='Ulanmagan'
        threading.Thread(target=run,daemon=True).start()
    def state(self):
        now=time.monotonic();cache=self._counts_cache
        if cache is None or now-cache[0]>=8:
            cache=(now,self.store.counts());self._counts_cache=cache
        g,n,t,c=cache[1]
        return dict(groups_count=g,total=n,trucks=t,cargos=c,unknown=max(0,n-t-c),status=self.status,progress=self.progress,busy=self.reindex,scanning=self.scanning,groups=self.groups,selected=self.selected,login_busy=self.login_busy,logs=self.logs,ati=self.ati.state(),fx=self.exchange.snapshot())
    def search(self,q):
        kind=q.get('kind','cargo')
        if kind not in ('truck','cargo','other','fav'):raise ValueError('Noto‘g‘ri e’lon turi.')
        hours=int(q.get('hours',24))
        if hours not in (0,6,12,24,72,168,720):raise ValueError('Noto‘g‘ri davr.')
        body=q.get('body','all')
        if body not in BODY:raise ValueError('Noto‘g‘ri kuzov.')
        origin=str(q.get('origin',''))[:100].strip();dest=str(q.get('dest',''))[:100].strip()
        params=dict(kind='all' if kind=='fav' else kind,hours=hours,origin=origin,dest=dest,body=body,near=False,keyword=str(q.get('keyword',''))[:200],fav=kind=='fav',limit=500)
        rows=self.store.search(**params)
        if q.get('rus_cis') and kind in ('cargo','truck'):
            rows=[r for r in rows if country_of(r.get('origin'))=='RU' and country_of(r.get('dest')) in CIS]
        possible=[]
        if q.get('near') and (origin or dest or body!='all') and kind=='truck':
            params['near']=True
            possible=[r for r in self.store.search(**params) if r['match']=='possible'][:100]
        snapshot=self.exchange.snapshot()
        return {'rows':[rate_display(r,snapshot) for r in rows],'possible':[rate_display(r,snapshot) for r in possible]}
    def action(self,q):
        action=q.get('action')
        if action=='login':self.login()
        elif action=='connect':self.connect()
        elif action=='disconnect':
            self.monitor.stop.set();self.status='Uzilmoqda…'
        elif action=='cancel':self.monitor.cancel.set()
        elif action in ('select','scan'):
            if not self.monitor.thread or not self.monitor.thread.is_alive():raise ValueError('Avval Telegramga ulaning.')
            valid={i for i,_ in self.groups}
            ids=list(dict.fromkeys(int(x) for x in q.get('ids',[]) if int(x) in valid))
            if not ids:raise ValueError('Kamida bitta logistika guruhini tanlang.')
            self.selected=ids;self.store.set_setting('selected_groups28',ids)
            if action=='scan':
                if self.scanning:raise ValueError('Tekshiruv davom etmoqda.')
                hours=int(q.get('hours',24))
                if hours not in (6,12,24,72,168,720):raise ValueError('Noto‘g‘ri tarix davri.')
                self.scanning=True;self.monitor.commands.put(('scan',(ids,hours)))
            else:self.monitor.commands.put(('select',ids))
        elif action=='favorite':
            chat,mid=int(q['chat']),int(q['mid'])
            with self.store.lock:
                row=self.store.db.execute('SELECT 1 FROM messages WHERE chat=? AND mid=?',(chat,mid)).fetchone()
                if not row:raise ValueError('E’lon topilmadi.')
            with self.store.lock:
                old=self.store.db.execute('SELECT status,note FROM crm WHERE chat=? AND mid=?',(chat,mid)).fetchone()
                self.store.crm({'chat':chat,'mid':mid},old[0] if old else '',old[1] if old else '',bool(q.get('favorite')))
        elif action=='import':
            t=str(q.get('text',''))[:200000]
            if not t.strip():raise ValueError('Matn kiriting.')
            # Import only ordinary logistics messages, preserve provided lines as reference.
            import hashlib
            mid=int(hashlib.sha256(t.encode()).hexdigest()[:12],16)
            self.store.insert(0,mid,time.time(),'Qo‘lda kiritilgan','',t)
        elif action=='exit':
            self.monitor.stop.set();self.ati.stop_loads();threading.Timer(.3,SERVER.shutdown).start()
        else:raise ValueError('Noma’lum amal.')
        return {'ok':True}
S=None;SERVER=None
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,status=200,typ='application/json; charset=utf-8'):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode('utf-8')
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers();self.wfile.write(data)
    def path_ok(self):
        return self.headers.get('Host')==f'127.0.0.1:{SERVER.server_port}' and self.path.startswith('/'+TOKEN+'/')
    def do_GET(self):
        if not self.path_ok():return self.send({'error':'Not found'},404)
        route=urlsplit(self.path).path.split('/')[-1]
        if route=='':return self.send((BASE/'ui.html').read_bytes(),typ='text/html; charset=utf-8')
        if route=='state':
            license=S.license.me();features=license.get('features',[])
            # Never query or expose protected state for an unlicensed user.
            result={'groups_count':0,'total':0,'trucks':0,'cargos':0,'unknown':0,'status':'Ulanmagan','progress':'','busy':False,'scanning':False,'groups':[],'selected':[],'login_busy':False,'logs':[],'ati':{'configured':False,'loads':{},'trucks':{},'cached_loads':0,'total':0,'scanned':0,'new_count':0,'scanning':False},'fx':None}
            if 'telegram' in features:result=S.state()
            elif 'ati' in features:result.update(ati=S.ati.state(),fx=S.exchange.snapshot())
            result['license']=license
            result['ui_preferences']=S.ui_preferences()
            return self.send(result)
        return self.send({'error':'Not found'},404)
    def do_POST(self):
        if not self.path_ok() or self.headers.get('Origin')!=f'http://127.0.0.1:{SERVER.server_port}':return self.send({'error':'Forbidden'},403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<0 or size>6000000:raise ValueError('Matn juda uzun.')
            q=json.loads(self.rfile.read(size));route=urlsplit(self.path).path.split('/')[-1]
            if not isinstance(q,dict):raise ValueError('Invalid request')
            if route=='license':return self.send(S.licensed_rpc(q))
            if route=='ui_preferences':return self.send(S.ui_preferences(q))
            feature=None
            if route=='ati':feature='verified' if q.get('action')=='verified_loads' or 'verified_keyword' in q else 'ati'
            elif route=='fx':feature='ati'
            elif route in ('search','rates','parse') or route=='action' and q.get('action')!='exit':feature='telegram'
            if feature:S.license.require(feature)
            if route=='search':result=S.search(q)
            elif route=='action':result=S.action(q)
            elif route=='ati':
                if q.get('action')=='verified_loads':q={**q,'action':'poll_loads'}
                result=S.ati.dispatch(q)
            elif route=='fx':
                S.exchange.trigger(force=True);result=S.exchange.snapshot(refresh=False)
            elif route=='rates':
                origin=str(q.get('origin',''))[:100];dest=str(q.get('dest',''))[:100];body=q.get('body','all')
                snapshot=S.exchange.snapshot();result={'rates':[summary_display(r,snapshot) for r in S.store.route_rates(origin,dest,body,720)]}
            elif route=='parse':
                parts=split_ads(str(q.get('text',''))[:200000]);parsed=[dict(parse(p),text=p) for p in parts];result={'parts':[p for p in parsed if p['kind']!='special']}
            else:return self.send({'error':'Not found'},404)
            if feature:S.license.require(feature)
            return self.send(result)
        except LicenseError as e:return self.send({'error':e.code,'code':e.code},e.status)
        except ATIError as e:return self.send({'error':str(e),'code':e.code},400)
        except (ValueError,KeyError,TypeError) as e:return self.send({'error':str(e)},400)
        except Exception as e:return self.send({'error':'Dastur xatosi: '+type(e).__name__},500)
def open_browser(url):
    # Windows registered HTTP handler, then default-browser fallback.
    if os.name=='nt':
        try:os.startfile(url);return True
        except OSError:pass
    try:return bool(webbrowser.open(url,new=2))
    except (OSError,webbrowser.Error):return False
def read_instance_url(path):
    if os.name!='nt' or not path.exists():return None
    try:
        from ati_auth import _dpapi
        import http.client
        url=_dpapi(path.read_bytes(),False).decode('utf-8')
        match=re.fullmatch(r'http://127\.0\.0\.1:([0-9]{1,5})/([A-Za-z0-9_-]{43})/',url)
        if not match or not 1<=int(match[1])<=65535:return None
        # Verify the stored URL against the active local server; never follow redirects.
        conn=http.client.HTTPConnection('127.0.0.1',int(match[1]),timeout=2)
        try:
            conn.request('GET','/'+match[2]+'/')
            r=conn.getresponse()
            if r.status!=200 or b'Logistic Finder PRO' not in r.read(4096):return None
        finally:conn.close()
        return url
    except (OSError,ValueError,UnicodeError):return None
    except Exception:return None
def save_instance_url(path,url):
    if os.name!='nt':return
    from ati_auth import _dpapi
    tmp=path.with_suffix('.tmp')
    tmp.write_bytes(_dpapi(url.encode('utf-8'),True))
    os.replace(tmp,path)
def self_test(check_dependencies=True):
    # A build-time test: no ATI/Telegram requests, no access to the user's SQLite data.
    import tempfile,http.client
    if check_dependencies:
        import telethon,tkinter
    from ati_matcher import cargo_card_url
    ui=(BASE/'ui.html').read_text(encoding='utf-8')
    assert all(marker in ui for marker in ('id="atiTruckBody"','id="templatesPanel"','id="templateCopy"','ATI’da yukni ochish','id="dashboardPanel"','id="atiVerifiedPanel"','id="truckCanvas"','id="authPanel"','id="plansPanel"','id="subscriptionAdminPanel"','id="themeToggle"'))
    assert cargo_card_url('d3750153-1275-47b0-80f2-60ea787c35a2')=='https://loads.ati.su/loadinfo/d3750153-1275-47b0-80f2-60ea787c35a2'
    assert not cargo_card_url('invalid')
    with tempfile.TemporaryDirectory() as tmp:
        index=Index(Path(tmp)/'selftest.sqlite3')
        try:assert index.counts()==(0,0,0,0)
        finally:index.db.close()
    global SERVER
    old_server=SERVER;server=ThreadingHTTPServer(('127.0.0.1',0),Handler);SERVER=server
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
    try:
        conn.request('GET','/'+TOKEN+'/');response=conn.getresponse()
        assert response.status==200 and b'Logistic Finder PRO' in response.read(4096)
    finally:
        conn.close();server.shutdown();server.server_close();worker.join(3);SERVER=old_server
def main(log=lambda msg:None,notify=lambda text,error=False:None):
    global S,SERVER
    instance_url=DATA/'instance_url.dpapi';locked=False;server=None;worker=None
    log('Opening single-instance lock')
    # Open without append writes to locked byte. Existing 3.0/3.1 instances
    # use the same lock filename, therefore no concurrent Telegram sessions.
    try:lockfile=open(DATA/'instance.lock','r+b')
    except FileNotFoundError:lockfile=open(DATA/'instance.lock','a+b')
    with lockfile:
        if os.name=='nt':
            import msvcrt
            if os.fstat(lockfile.fileno()).st_size==0:
                try:lockfile.write(b'0');lockfile.flush()
                except OSError:pass
            lockfile.seek(0)
            try:msvcrt.locking(lockfile.fileno(),msvcrt.LK_NBLCK,1);locked=True
            except OSError:
                log('Existing instance or lock unavailable')
                old_url=read_instance_url(instance_url)
                if old_url and open_browser(old_url):
                    log('Existing local browser reopened')
                    return 0
                notify('Logistic Finder ning oldingi nusxasi ishlayapti yoki fayl band.\n\nEski oynadagi Dasturni yopish tugmasini bosing. Agar oyna yo‘q bo‘lsa, Task Manager orqali faqat Logistic Finder jarayonini yoping va qayta oching.')
                return 2
        try:
            log('Opening application database')
            S=Service()
            log('Starting loopback HTTP server')
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler);SERVER=server
            url=f'http://127.0.0.1:{server.server_port}/{TOKEN}/'
            worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            try:save_instance_url(instance_url,url)
            except OSError:log('Encrypted instance URL could not be stored')
            log('Local server READY')
            if '--no-browser' not in sys.argv:
                if open_browser(url):log('Browser launch dispatched')
                else:
                    log('Browser launch failed')
                    notify('Brauzer avtomatik ochilmadi. Mahalliy manzilni brauzerga kiriting:\n'+url+'\n\nBu maxfiy mahalliy manzilni boshqalarga yubormang.',True)
            elif sys.stdout is not None:
                print(url,flush=True) # explicit developer-only flag, not written to logs
            while worker.is_alive():worker.join(.5)
        except KeyboardInterrupt:pass
        finally:
            if S is not None:S.monitor.stop.set();S.ati.stop_loads()
            if server is not None:
                if worker is not None and worker.is_alive():server.shutdown();worker.join(3)
                server.server_close()
            if locked:
                try:instance_url.unlink(missing_ok=True)
                except OSError:pass
                lockfile.seek(0)
                try:msvcrt.locking(lockfile.fileno(),msvcrt.LK_UNLCK,1)
                except OSError:pass
            log('Application stopped')
    return 0
if __name__=='__main__':
    from bootstrap import run
    sys.exit(run() or 0)
