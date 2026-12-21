"""Central subscription authority. All amounts are integer UZS; UTC epoch milliseconds.
SQLite transactions serialize every mutation; clients never choose access flags or prices."""
import base64, hashlib, hmac, json, math, os, re, secrets, sqlite3, time, uuid
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

DAY=86_400_000
FEATURES={'trial':{'ati','telegram','verified','pro'},'basic':{'ati'},'pro':{'ati','telegram','verified','pro'}}
PAY_FIELDS='id,user_id,plan,amount,currency,kind,provider,status,created_ms,decided_ms,reason'
class Fault(Exception):
    def __init__(self,code,status=400):
        self.code,self.status=code,status
        super().__init__(code)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def uid():return str(uuid.uuid4())
def now_ms():return time.time_ns()//1_000_000
def encode_password(password):
    if not isinstance(password,str) or not 12<=len(password)<=128:raise Fault('password_length')
    salt=secrets.token_hex(16)
    key=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=65536,r=8,p=2,maxmem=128*1024*1024)
    return salt+':'+key.hex()
def verify_password(password,stored):
    if not isinstance(password,str) or not 12<=len(password)<=128:return False
    salt,expected=stored.split(':')
    key=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=65536,r=8,p=2,maxmem=128*1024*1024)
    return hmac.compare_digest(key.hex(),expected)
def row(r):return dict(r) if r else None
def iso(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat() if ms is not None else None
def receipt_data(q):
    try:raw=base64.b64decode(q.get('receipt',''),validate=True)
    except Exception:raise Fault('invalid_receipt')
    if not 1<=len(raw)<=4*1024*1024:raise Fault('invalid_receipt')
    if raw.startswith(b'\x89PNG\r\n\x1a\n'):typ='image/png'
    elif raw.startswith(b'\xff\xd8\xff'):typ='image/jpeg'
    elif raw.startswith(b'%PDF-'):typ='application/pdf'
    else:raise Fault('invalid_receipt')
    return raw,typ,hashlib.sha256(raw).hexdigest()

class Core:
    def __init__(self,path,clock=now_ms):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.clock=clock
        # Apply additive, versioned schema inside one transaction, preserve existing rows.
        c=sqlite3.connect(self.path,timeout=15,isolation_level=None)
        try:
            c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA journal_mode=WAL')
            c.executescript('BEGIN IMMEDIATE;\n'+Path(__file__).with_name('schema.sql').read_text()+'\nCOMMIT;')
        finally:c.close()
        if os.name!='nt':self.path.chmod(0o600)
        # No default administrator or password.
        self.dummy=encode_password(secrets.token_urlsafe(24))
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path,timeout=15,isolation_level=None);c.row_factory=sqlite3.Row
        try:
            c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=15000')
            c.execute('BEGIN IMMEDIATE')
            yield c
            if c.in_transaction:c.commit()
        except Exception:
            if c.in_transaction:c.rollback()
            raise
        finally:c.close()
    def audit(self,c,actor,user,action,detail,n):
        c.execute('INSERT INTO subscription_logs(actor_id,user_id,action,detail,created_ms) VALUES(?,?,?,?,?)',(actor,user,action,json.dumps(detail,ensure_ascii=False),n))
    def notify(self,c,user,key,kind,n):
        return c.execute('INSERT OR IGNORE INTO subscription_notifications(user_id,event_key,kind,created_ms) VALUES(?,?,?,?)',(user,key,kind,n)).rowcount==1
    def register(self,q,role='user'):
        name=str(q.get('username','')).strip().lower()
        if not re.fullmatch(r'[a-z0-9_.-]{3,40}',name):raise Fault('invalid_username')
        lang=q.get('lang','uz')
        if lang not in ('uz','ru'):raise Fault('invalid_language')
        password=encode_password(q.get('password'));n=self.clock();user=uid()
        try:
            with self.tx() as c:
                c.execute('INSERT INTO users(id,username,password_hash,role,lang,created_ms) VALUES(?,?,?,?,?,?)',(user,name,password,role,lang,n))
                self.audit(c,user,user,'register',{'role':role},n)
        except sqlite3.IntegrityError:raise Fault('username_exists',409)
        return {'id':user}
    def login(self,q):
        name=str(q.get('username','')).strip().lower()
        with self.tx() as c:u=row(c.execute('SELECT * FROM users WHERE username=?',(name,)).fetchone())
        ok=verify_password(q.get('password'),u['password_hash'] if u else self.dummy)
        if not ok or not u or u['disabled']:raise Fault('invalid_credentials',401)
        n=self.clock();token=secrets.token_urlsafe(32)
        with self.tx() as c:
            if c.execute('SELECT disabled FROM users WHERE id=?',(u['id'],)).fetchone()[0]:raise Fault('invalid_credentials',401)
            c.execute('DELETE FROM sessions WHERE expires_ms<=?',(n,))
            c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),u['id'],n+7*DAY))
        return {'token':token,'id':u['id']}
    def auth(self,c,token,n):
        u=row(c.execute('SELECT u.id,u.username,u.role,u.lang,u.disabled FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_ms>?',(digest(token),n)).fetchone())
        if not u or u['disabled']:raise Fault('login_required',401)
        return u
    def sub(self,c,user):
        return row(c.execute('SELECT * FROM user_subscriptions WHERE user_id=?',(user,)).fetchone())
    def active(self,s,n):
        return bool(s and s['state']=='active' and s['expires_ms']>n)
    def features(self,s,n):
        return sorted(FEATURES[s['plan']]) if self.active(s,n) else []
    def plans(self,c):
        return [dict(r) for r in c.execute("SELECT * FROM subscription_plans ORDER BY CASE code WHEN 'trial' THEN 0 WHEN 'basic' THEN 1 ELSE 2 END")]
    def advance(self,c,s,n):
        if not s or s['state']!='active':return
        remaining=s['expires_ms']-n;user=s['user_id'];prefix=f"sub:{s['version']}:"
        if remaining<=0:
            if self.notify(c,user,prefix+'expired','trial_expired' if s['plan']=='trial' else 'subscription_expired',n):self.audit(c,None,user,'subscription_expired',{'plan':s['plan'],'expires_ms':s['expires_ms']},n)
        elif s['plan']=='trial' and remaining<=3600000:self.notify(c,user,prefix+'1h','trial_1h',n)
        elif s['plan']!='trial':
            if remaining<=DAY:self.notify(c,user,prefix+'1d','subscription_1d',n)
            elif remaining<=3*DAY:self.notify(c,user,prefix+'3d','subscription_3d',n)
    def tick(self):
        with self.tx() as c:
            n=self.clock()
            for s in c.execute('SELECT * FROM user_subscriptions').fetchall():self.advance(c,s,n)
    def activate(self,c,actor,user,plan,start,end,action,n,detail=None):
        s=self.sub(c,user);version=(s['version'] if s else 0)+1
        c.execute('INSERT INTO user_subscriptions VALUES(?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET plan=excluded.plan,started_ms=excluded.started_ms,expires_ms=excluded.expires_ms,state=excluded.state,version=excluded.version',(user,plan,start,end,'active',version))
        self.audit(c,actor,user,action,{'plan':plan,'started_ms':start,'expires_ms':end,**(detail or {})},n)
        self.notify(c,user,f'sub:{version}:activated','trial_activated' if plan=='trial' else 'subscription_activated',n)
    def quote(self,c,user,plan,n):
        if plan not in ('basic','pro'):raise Fault('invalid_plan')
        prices={r['code']:r['price'] for r in self.plans(c)};s=self.sub(c,user)
        kind='purchase';amount=prices[plan]
        if s and s['state']=='suspended':raise Fault('subscription_suspended',403)
        if self.active(s,n) and s['plan']!='trial':
            if s['plan']==plan:kind='renew'
            elif s['plan']=='basic' and plan=='pro':
                kind='upgrade';amount=(max(0,prices['pro']-prices['basic'])*(s['expires_ms']-n)+30*DAY-1)//(30*DAY)
            else:raise Fault('downgrade_after_expiry')
        return {'plan':plan,'amount':amount,'currency':'UZS','kind':kind,'version':s['version'] if s else 0,'expiry':s['expires_ms'] if s else 0}
    def payment(self,c,pid):
        p=row(c.execute(f'SELECT {PAY_FIELDS} FROM payments WHERE id=?',(pid,)).fetchone())
        if not p:raise Fault('payment_not_found',404)
        return p
    def me(self,c,u,n):
        s=self.sub(c,u['id']);self.advance(c,s,n)
        status=('active' if self.active(s,n) else ('expired' if s and s['state']=='active' else s['state'] if s else 'none'))
        if s:s.update(started_at=iso(s['started_ms']),expires_at=iso(s['expires_ms']))
        return {'user':u,'subscription':s,'status':status,'features':self.features(s,n),'server_ms':n,
                'can_trial':not bool(c.execute('SELECT 1 FROM trial_history WHERE user_id=?',(u['id'],)).fetchone()) and not self.active(s,n) and not (s and s['state']=='suspended'),
                'plans':self.plans(c),'payments':[dict(r) for r in c.execute(f'SELECT {PAY_FIELDS} FROM payments WHERE user_id=? ORDER BY created_ms DESC LIMIT 200',(u['id'],))],
                'notifications':[dict(r) for r in c.execute('SELECT id,kind,created_ms,read_ms FROM subscription_notifications WHERE user_id=? ORDER BY id DESC LIMIT 200',(u['id'],))],
                'telegram_available':bool(os.environ.get('LF_NOTIFICATION_BOT_TOKEN')), 'telegram_linked':bool(c.execute('SELECT 1 FROM telegram_links WHERE user_id=?',(u['id'],)).fetchone())}
    def call(self,op,q=None,token=''):
        q=q or {}
        if op=='register':return self.register(q)
        if op=='login':return self.login(q)
        with self.tx() as c:
            n=self.clock()
            if op=='plans':return {'plans':self.plans(c)}
            u=self.auth(c,token,n);user=u['id'];s=self.sub(c,user)
            if op=='logout':
                c.execute('DELETE FROM sessions WHERE token_hash=?',(digest(token),));return {'ok':True}
            if op=='access':
                feature=q.get('feature')
                if feature not in self.features(s,n):raise Fault('subscription_required' if not self.active(s,n) else 'feature_forbidden',403)
                return {'ok':True,'expires_ms':s['expires_ms']}
            if op=='me':return self.me(c,u,n)
            if op=='language':
                if q.get('lang') not in ('uz','ru'):raise Fault('invalid_language')
                c.execute('UPDATE users SET lang=? WHERE id=?',(q['lang'],user));return {'ok':True}
            if op=='trial':
                if self.active(s,n) or (s and s['state']=='suspended'):raise Fault('trial_unavailable',409)
                if c.execute('SELECT 1 FROM trial_history WHERE user_id=?',(user,)).fetchone():raise Fault('trial_unavailable',409)
                if c.execute("SELECT 1 FROM payments WHERE user_id=? AND status='Pending'",(user,)).fetchone():raise Fault('pending_payment',409)
                c.execute('INSERT INTO trial_history VALUES(?,?)',(user,n));self.activate(c,user,user,'trial',n,n+DAY,'trial',n);return self.me(c,u,n)
            if op=='quote':
                quote=self.quote(c,user,q.get('plan'),n);qid=uid()
                c.execute('DELETE FROM payment_quotes WHERE valid_until<=?',(n,))
                c.execute('INSERT INTO payment_quotes VALUES(?,?,?,?,?,?,?,?)',(qid,user,quote['plan'],quote['amount'],quote['kind'],quote['version'],quote['expiry'],n+900000))
                return {**quote,'quote_id':qid,'valid_until':n+900000,'instructions':os.environ.get('LF_PAYMENT_INSTRUCTIONS_RU' if u['lang']=='ru' else 'LF_PAYMENT_INSTRUCTIONS_UZ','')[:2000]}
            if op=='payment_request':
                key=q.get('key','')
                if not isinstance(key,str) or not re.fullmatch(r'[A-Za-z0-9_-]{16,100}',key):raise Fault('invalid_key')
                from .providers import get_provider
                provider=get_provider(q.get('provider','manual'));raw,typ,rhash=provider.validate_receipt(q)
                old=c.execute('SELECT id,plan,receipt_hash FROM payments WHERE user_id=? AND request_key=?',(user,key)).fetchone()
                if old:
                    if old['plan']!=q.get('plan') or old['receipt_hash']!=rhash:raise Fault('idempotency_conflict',409)
                    return self.payment(c,old['id'])
                if c.execute("SELECT 1 FROM payments WHERE user_id=? AND status='Pending'",(user,)).fetchone():raise Fault('pending_payment',409)
                quote=row(c.execute('SELECT * FROM payment_quotes WHERE id=? AND user_id=? AND valid_until>?',(q.get('quote_id'),user,n)).fetchone())
                current=self.quote(c,user,q.get('plan'),n)
                if not quote or quote['plan']!=current['plan'] or quote['version']!=current['version'] or quote['kind']!=current['kind'] or q.get('amount')!=quote['amount']:raise Fault('quote_changed',409)
                # The authenticated server quote locks the amount for 15 minutes.
                if current['kind']!='upgrade' and current['amount']!=quote['amount']:raise Fault('quote_changed',409)
                pid=uid();c.execute("INSERT INTO payments(id,user_id,plan,amount,kind,status,request_key,receipt,receipt_type,receipt_hash,quoted_version,quoted_expiry,created_ms) VALUES(?,?,?,?,?,'Pending',?,?,?,?,?,?,?)",(pid,user,quote['plan'],quote['amount'],quote['kind'],key,raw,typ,rhash,quote['version'],quote['expiry'],n))
                self.audit(c,user,user,'payment_requested',{'payment':pid,'amount':quote['amount']},n);return self.payment(c,pid)
            if op=='receipt':
                p=c.execute('SELECT user_id,receipt,receipt_type FROM payments WHERE id=?',(q.get('id'),)).fetchone()
                if not p or (p['user_id']!=user and u['role']!='admin'):raise Fault('payment_not_found',404)
                if u['role']=='admin' and p['user_id']!=user:self.audit(c,user,p['user_id'],'admin_receipt_view',{'payment':q.get('id')},n)
                return {'type':p['receipt_type'],'data':base64.b64encode(p['receipt']).decode()}
            if op=='cancel_payment':
                p=self.payment(c,q.get('id'))
                if p['user_id']!=user:raise Fault('payment_not_found',404)
                if p['status']!='Pending':raise Fault('payment_not_pending',409)
                c.execute("UPDATE payments SET status='Cancelled',decided_ms=? WHERE id=?",(n,p['id']))
                self.audit(c,user,user,'payment_cancelled',{'payment':p['id']},n);return self.payment(c,p['id'])
            if op=='read_notifications':
                c.execute('UPDATE subscription_notifications SET read_ms=? WHERE user_id=? AND read_ms IS NULL',(n,user));return {'ok':True}
            if op=='telegram_code':
                code=secrets.token_urlsafe(18)
                c.execute('INSERT INTO telegram_codes VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET code_hash=excluded.code_hash,expires_ms=excluded.expires_ms',(user,digest(code),n+900000));return {'code':code,'expires_ms':n+900000}
            if op=='telegram_unlink':
                c.execute('DELETE FROM telegram_links WHERE user_id=?',(user,));c.execute('DELETE FROM telegram_codes WHERE user_id=?',(user,));return {'ok':True}
            if op.startswith('admin_'):
                if u['role']!='admin':raise Fault('admin_required',403)
                return self.admin(c,u,op,q,n)
            raise Fault('unknown_action',404)
    def admin(self,c,u,op,q,n):
        actor=u['id'];reason=str(q.get('reason','')).strip()[:1000]
        if op=='admin_dashboard':
            users=[dict(r) for r in c.execute('SELECT u.id,u.username,u.role,u.disabled,s.plan,s.state,s.started_ms,s.expires_ms FROM users u LEFT JOIN user_subscriptions s ON u.id=s.user_id ORDER BY u.created_ms DESC')]
            active=[x for x in users if not x['disabled'] and x['state']=='active' and x['expires_ms']>n]
            start=datetime.fromtimestamp(n/1000,timezone.utc).replace(day=1,hour=0,minute=0,second=0,microsecond=0)
            stats={'users':len(users),'pro':sum(x['plan']=='pro' for x in active),'basic':sum(x['plan']=='basic' for x in active),'trial':sum(x['plan']=='trial' for x in active),'expired':sum(x['state']=='active' and x['expires_ms']<=n for x in users),'pending':c.execute("SELECT COUNT(*) FROM payments WHERE status='Pending'").fetchone()[0],'revenue':c.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='Paid' AND decided_ms>=?",(int(start.timestamp()*1000),)).fetchone()[0]}
            return {'stats':stats,'users':users,'payments':[dict(r) for r in c.execute(f'SELECT {PAY_FIELDS} FROM payments ORDER BY created_ms DESC LIMIT 500')],'logs':[dict(r) for r in c.execute('SELECT * FROM subscription_logs ORDER BY id DESC LIMIT 500')],'plans':self.plans(c)}
        if op=='admin_history':
            target=q.get('user_id');before=q.get('before',2**63-1)
            if type(before) is not int or not 0<before<=2**63-1:raise Fault('invalid_cursor')
            return {'logs':[dict(r) for r in c.execute('SELECT * FROM subscription_logs WHERE user_id=? AND id<? ORDER BY id DESC LIMIT 200',(target,before))]}
        if not reason:raise Fault('reason_required')
        if op=='admin_price':
            plan=q.get('plan');amount=q.get('amount')
            if plan not in ('basic','pro') or type(amount) is not int or not 0<amount<=100000000:raise Fault('invalid_price')
            other=c.execute("SELECT price FROM subscription_plans WHERE code=?",('pro' if plan=='basic' else 'basic',)).fetchone()[0]
            if (plan=='basic' and amount>other) or (plan=='pro' and amount<other):raise Fault('price_order')
            c.execute('UPDATE subscription_plans SET price=? WHERE code=?',(amount,plan));self.audit(c,actor,None,op,{'plan':plan,'amount':amount,'reason':reason},n);return {'ok':True}
        if op in ('admin_approve','admin_reject','admin_refund'):
            p=c.execute('SELECT * FROM payments WHERE id=?',(q.get('id'),)).fetchone()
            if not p:raise Fault('payment_not_found',404)
            user=p['user_id']
            if op=='admin_refund':
                if p['status']=='Refunded':return self.payment(c,p['id'])
                if p['status']!='Paid':raise Fault('payment_not_paid',409)
                status='Refunded'
            elif op=='admin_reject':
                if p['status']=='Rejected':return self.payment(c,p['id'])
                if p['status']!='Pending':raise Fault('payment_not_pending',409)
                status='Rejected'
            else:
                if p['status']=='Paid':return self.payment(c,p['id'])
                if p['status']!='Pending':raise Fault('payment_not_pending',409)
                if c.execute('SELECT disabled FROM users WHERE id=?',(user,)).fetchone()[0]:raise Fault('user_disabled',409)
                s=self.sub(c,user)
                if (s['version'] if s else 0)!=p['quoted_version']:raise Fault('subscription_changed',409)
                if p['kind']=='upgrade':
                    if not self.active(s,n) or s['plan']!='basic' or s['expires_ms']!=p['quoted_expiry']:raise Fault('subscription_changed',409)
                    start,end=s['started_ms'],s['expires_ms']
                elif p['kind']=='renew' and self.active(s,n):start,end=s['started_ms'],s['expires_ms']+30*DAY
                else:start,end=n,n+30*DAY
                self.activate(c,actor,user,p['plan'],start,end,'payment_activation',n,{'payment':p['id']});status='Paid'
            c.execute('UPDATE payments SET status=?,decided_ms=?,reason=? WHERE id=?',(status,n,reason,p['id']))
            self.audit(c,actor,user,op,{'payment':p['id'],'reason':reason},n)
            if status in ('Paid','Rejected'):self.notify(c,user,'payment:'+p['id']+':'+status,'payment_approved' if status=='Paid' else 'payment_rejected',n)
            return self.payment(c,p['id'])
        target=q.get('user_id');tu=c.execute('SELECT * FROM users WHERE id=?',(target,)).fetchone()
        if not tu:raise Fault('user_not_found',404)
        s=self.sub(c,target)
        if op in ('admin_grant','admin_extend'):
            days=q.get('days')
            if type(days) is not int or not 1<=days<=3650:raise Fault('invalid_days')
            if op=='admin_extend':
                if not self.active(s,n) or s['plan']=='trial':raise Fault('active_paid_required',409)
                plan=s['plan'];start=s['started_ms'];end=s['expires_ms']+days*DAY
            else:
                plan=q.get('plan')
                if plan not in ('basic','pro'):raise Fault('invalid_plan')
                start=n;end=n+days*DAY
            self.activate(c,actor,target,plan,start,end,op,n,{'reason':reason})
        elif op in ('admin_suspend','admin_cancel'):
            if not s:raise Fault('subscription_not_found',404)
            c.execute('UPDATE user_subscriptions SET state=?,version=version+1 WHERE user_id=?',('suspended' if op=='admin_suspend' else 'cancelled',target))
            self.audit(c,actor,target,op,{'reason':reason},n)
        elif op in ('admin_disable','admin_enable'):
            if target==actor or tu['role']=='admin':raise Fault('cannot_disable_admin',403)
            c.execute('UPDATE users SET disabled=? WHERE id=?',(int(op=='admin_disable'),target));c.execute('DELETE FROM sessions WHERE user_id=?',(target,))
            self.audit(c,actor,target,op,{'reason':reason},n)
        else:raise Fault('unknown_action',404)
        return {'ok':True}
