"""Offline subscription regression tests; real SQLite transactions and local HTTP enforcement."""
import base64, concurrent.futures, json, os, sys, tempfile, threading, unittest, uuid
from pathlib import Path
from unittest.mock import MagicMock
from http.server import ThreadingHTTPServer
from http.client import HTTPConnection
from server.core import Core, Fault, DAY
from server.telegram_notify import Bot
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from license_client import LicenseError
RECEIPT=base64.b64encode(b'%PDF-1.4\n% test fixture\n%%EOF').decode()
PASSWORD='Test-only-password-123'
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.n=1_800_000_000_000
        cls.core=Core(Path(cls.tmp.name)/'test.sqlite3',lambda:cls.n)
        cls.core.register({'username':'administrator','password':PASSWORD},role='admin')
        cls.admin=cls.core.login({'username':'administrator','password':PASSWORD})['token']
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        type(self).n+=100*DAY
        self.admin=self.core.login({'username':'administrator','password':PASSWORD})['token']
        name=self.name='u'+uuid.uuid4().hex[:12]
        self.user=self.core.register({'username':name,'password':PASSWORD})['id']
        self.token=self.core.login({'username':name,'password':PASSWORD})['token']
    def refresh_tokens(self):
        self.admin=self.core.login({'username':'administrator','password':PASSWORD})['token']
        self.token=self.core.login({'username':self.name,'password':PASSWORD})['token']
    def call(self,op,q=None,token=None):return self.core.call(op,q,self.token if token is None else token)
    def adm(self,op,q=None):return self.call(op,{'reason':'Verified test',**(q or {})},self.admin)
    def err(self,code,fn):
        with self.assertRaises(Fault) as ctx:fn()
        self.assertEqual(ctx.exception.code,code)
    def req(self,plan):
        q=self.call('quote',{'plan':plan});body={'plan':plan,'quote_id':q['quote_id'],'amount':q['amount'],'key':uuid.uuid4().hex,'receipt':RECEIPT}
        return self.call('payment_request',body),body
    def activate(self,plan='basic'):
        p,_=self.req(plan);self.adm('admin_approve',{'id':p['id']});return self.call('me')['subscription']
    def test_trial_exact_boundary_and_repeat(self):
        s=self.call('trial')['subscription'];self.assertEqual(s['expires_ms']-s['started_ms'],DAY)
        for f in ['ati','telegram','verified','pro']:self.assertTrue(self.call('access',{'feature':f})['ok'])
        type(self).n=s['expires_ms']-1;self.assertTrue(self.call('access',{'feature':'ati'})['ok'])
        type(self).n+=1;self.err('subscription_required',lambda:self.call('access',{'feature':'ati'}))
        self.err('trial_unavailable',lambda:self.call('trial'));self.assertEqual(self.call('me')['status'],'expired')
    def test_concurrent_trial(self):
        def run(_):
            try:self.call('trial');return True
            except Fault:return False
        with concurrent.futures.ThreadPoolExecutor(8) as pool:self.assertEqual(sum(pool.map(run,range(8))),1)
    def test_basic_and_admin_authorization(self):
        self.activate()
        self.assertTrue(self.call('access',{'feature':'ati'})['ok'])
        for f in ['telegram','verified','pro','unknown']:self.err('feature_forbidden',lambda:self.call('access',{'feature':f}))
        self.err('admin_required',lambda:self.call('admin_price',{'plan':'basic','amount':1,'reason':'fake'}))
        self.err('login_required',lambda:self.call('me',token=''))
    def test_pending_receipt_not_public_or_activation(self):
        p,b=self.req('pro')
        self.assertEqual(self.call('me')['status'],'none');self.assertEqual(p['status'],'Pending')
        self.assertEqual(self.call('receipt',{'id':p['id']})['data'],RECEIPT)
        other=self.core.register({'username':'x'+uuid.uuid4().hex,'password':PASSWORD})['id']
        with self.core.tx() as c:c.execute('INSERT INTO sessions VALUES(?,?,?)',(__import__('hashlib').sha256(b'other').hexdigest(),other,self.n+DAY))
        self.err('payment_not_found',lambda:self.call('receipt',{'id':p['id']},'other'))
        self.err('admin_required',lambda:self.call('admin_approve',{'id':p['id'],'reason':'fake'}))
        self.assertEqual(self.adm('admin_approve',{'id':p['id']})['status'],'Paid')
        self.assertEqual(self.call('me')['subscription']['plan'],'pro')
    def test_renew_and_idempotency(self):
        initial=self.activate();p,body=self.req('basic')
        self.assertEqual(self.call('payment_request',body)['id'],p['id'])
        def approve(_):return self.adm('admin_approve',{'id':p['id']})['status']
        with concurrent.futures.ThreadPoolExecutor(5) as pool:self.assertEqual(list(pool.map(approve,range(5))),['Paid']*5)
        s=self.call('me')['subscription'];self.assertEqual(s['expires_ms'],initial['expires_ms']+30*DAY)
        self.assertEqual(s['started_ms'],initial['started_ms'])
    def test_upgrade_prorated_and_preserved_expiry(self):
        s=self.activate();type(self).n+=15*DAY;self.refresh_tokens()
        p,b=self.req('pro');self.assertEqual(p['amount'],10000)
        self.adm('admin_approve',{'id':p['id']})
        now=self.call('me')['subscription'];self.assertEqual(now['expires_ms'],s['expires_ms']);self.assertEqual(now['plan'],'pro')
        self.assertTrue(self.call('access',{'feature':'telegram'})['ok'])
    def test_quote_tamper_and_expired_quote(self):
        q=self.call('quote',{'plan':'pro'});b={'plan':'pro','quote_id':q['quote_id'],'amount':1,'key':uuid.uuid4().hex,'receipt':RECEIPT}
        self.err('quote_changed',lambda:self.call('payment_request',b))
        type(self).n+=900001;b['amount']=q['amount'];self.err('quote_changed',lambda:self.call('payment_request',b))
    def test_stale_upgrade_payment(self):
        s=self.activate();p,_=self.req('pro')
        type(self).n=s['expires_ms'];self.refresh_tokens();self.err('subscription_changed',lambda:self.adm('admin_approve',{'id':p['id']}))
        self.assertEqual(self.adm('admin_reject',{'id':p['id']})['status'],'Rejected')
    def test_cancel_refund_and_suspension(self):
        p,_=self.req('pro');self.assertEqual(self.call('cancel_payment',{'id':p['id']})['status'],'Cancelled')
        self.err('payment_not_pending',lambda:self.adm('admin_approve',{'id':p['id']}))
        p,_=self.req('pro');self.adm('admin_approve',{'id':p['id']})
        self.assertEqual(self.adm('admin_refund',{'id':p['id']})['status'],'Refunded')
        self.adm('admin_suspend',{'user_id':self.user})
        self.err('subscription_required',lambda:self.call('access',{'feature':'telegram'}))
        self.err('trial_unavailable',lambda:self.call('trial'))
    def test_admin_grant_extend_disable_history(self):
        self.adm('admin_grant',{'user_id':self.user,'plan':'pro','days':5});s=self.call('me')['subscription']
        self.adm('admin_extend',{'user_id':self.user,'days':2});self.assertEqual(self.call('me')['subscription']['expires_ms'],s['expires_ms']+2*DAY)
        self.adm('admin_disable',{'user_id':self.user});self.err('login_required',lambda:self.call('me'))
        self.assertGreaterEqual(len(self.adm('admin_history',{'user_id':self.user})['logs']),4)
    def test_notification_dedup_and_telegram_link(self):
        s=self.call('trial')['subscription'];type(self).n=s['expires_ms']-3600000
        self.core.tick();self.core.tick()
        n=self.call('me')['notifications'];self.assertEqual(sum(x['kind']=='trial_1h' for x in n),1)
        code=self.call('telegram_code')['code'];bot=Bot(self.core,'test');sent=[]
        bot.request=lambda method,data: {'result':[{'update_id':1,'message':{'chat':{'type':'private','id':77},'text':'/start '+code}}]} if method=='getUpdates' else (sent.append(data) or {'ok':True})
        bot.tick();type(self).n=s['expires_ms'];self.core.tick();bot.tick();bot.tick()
        self.assertEqual(len(sent),1);self.assertEqual(sum(x['kind']=='trial_expired' for x in self.call('me')['notifications']),1)
    def test_expired_session(self):
        type(self).n+=7*DAY;self.err('login_required',lambda:self.call('me'))
    def test_migration_preserves_data(self):
        # Reopening additive schema never resets custom price or user state.
        s=self.activate()
        other=Core(self.core.path,lambda:self.n)
        self.assertEqual(other.call('me',{},self.token)['subscription']['expires_ms'],s['expires_ms'])
    def test_local_http_backend_gates(self):
        self.activate()
        # Real local HTTP Handler; only central transport is replaced by direct Core call.
        os.environ['TRUCK_FINDER_DATA']=self.tmp.name
        import app
        service=MagicMock()
        def require(f):
            try:return self.call('access',{'feature':f})
            except Fault as e:raise LicenseError(e.code,e.status)
        service.license.require.side_effect=require;service.license.me.side_effect=lambda:self.call('me')
        service.ui_preferences.return_value={'theme':'dark','lang':'uz'};service.ati.state.return_value={'configured':True,'cached_loads':12};service.exchange.snapshot.return_value={}
        service.ati.dispatch.return_value={'rows':[]};service.state.return_value={'groups':['PRIVATE-FIXTURE']}
        old_s,old_server=app.S,app.SERVER
        app.S=service;app.SERVER=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);server=app.SERVER
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        def send(route,body=None):
            conn=HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                conn.request('GET' if body is None else 'POST','/'+app.TOKEN+'/'+route,None if body is None else json.dumps(body),{'Origin':f'http://127.0.0.1:{server.server_port}','Content-Type':'application/json'})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            self.assertEqual(send('ati',{'action':'loads'})[0],200)
            for route,q in [('search',{'kind':'truck'}),('action',{'action':'login'}),('rates',{}),('parse',{}),('ati',{'action':'poll_loads','verified_keyword':''}),('ati',{'action':'verified_loads'})]:self.assertEqual(send(route,q)[0],403,(route,q))
            self.assertFalse(service.search.called);self.assertFalse(service.action.called)
            self.assertEqual(send('state')[1]['groups'],[])
            type(self).n+=30*DAY;self.refresh_tokens();self.assertEqual(send('ati',{'action':'loads'})[0],403)
            self.assertFalse(send('state')[1]['ati']['configured'])
        finally:
            server.shutdown();server.server_close();worker.join(3);app.S=old_s;app.SERVER=old_server
if __name__=='__main__':unittest.main(verbosity=2)
