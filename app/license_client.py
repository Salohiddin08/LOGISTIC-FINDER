"""Desktop-side permission enforcement. The server is the authority, never browser state."""
import json, os, threading, urllib.request, urllib.error, urllib.parse
from pathlib import Path
class LicenseError(Exception):
    def __init__(self,code,status=403):
        self.code,self.status=code,status;super().__init__(code)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
class License:
    def __init__(self,data,base):
        self.data=Path(data);self.token='';self.lock=threading.RLock()
        try:cfg=json.loads((Path(base)/'license_endpoint.json').read_text(encoding='utf-8-sig'))
        except (OSError,ValueError):cfg={}
        self.url=os.environ.get('LF_LICENSE_URL',cfg.get('url','')).rstrip('/')
        p=urllib.parse.urlsplit(self.url)
        if p.username or p.password or p.query or p.fragment or not (p.scheme=='https' and p.hostname or os.environ.get('LF_DEV_HTTP')=='1' and p.scheme=='http' and p.hostname in ('127.0.0.1','localhost')):
            self.url=''
        self.opener=urllib.request.build_opener(NoRedirect())
    def request(self,op,data=None,token=None):
        if not self.url:raise LicenseError('license_server_not_configured',503)
        token=self.token if token is None else token
        req=urllib.request.Request(self.url+'/v1/rpc',data=json.dumps({'op':op,'data':data or {}}).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
        try:
            with self.opener.open(req,timeout=10) as r:return json.loads(r.read(6_000_000))
        except urllib.error.HTTPError as e:
            try:code=json.loads(e.read(4000)).get('code','license_server_error')
            except Exception:code='license_server_error'
            if e.code==401 and token==self.token:self.token=''
            raise LicenseError(code,e.code)
        except (OSError,ValueError) as e:raise LicenseError('license_server_unavailable',503) from None
    def call(self,op,data=None):
        with self.lock:
            if op=='login':
                r=self.request(op,data,token='');token=r.pop('token')
                # Existing local data belong to one central user; do not expose it to another.
                owner=self.data/'license_owner.json'
                identity={'server':self.url,'id':r['id']}
                if owner.exists():
                    try:old=json.loads(owner.read_text())
                    except (OSError,ValueError):old=None
                    if old!=identity:
                        self.request('logout',token=token);raise LicenseError('local_profile_bound',403)
                else:
                    tmp=owner.with_suffix('.tmp');tmp.write_text(json.dumps(identity));os.replace(tmp,owner)
                self.token=token;return r
            if op=='logout':
                try:return self.request(op,data)
                finally:self.token=''
            if op in ('register','plans'):return self.request(op,data,token='')
            if not self.token:raise LicenseError('login_required',401)
            return self.request(op,data)
    def me(self):
        if not self.token:return {'user':None,'features':[],'status':'none','configured':bool(self.url)}
        try:return self.call('me')
        except LicenseError as e:return {'user':None,'features':[],'status':'unavailable','code':e.code,'configured':bool(self.url)}
    def require(self,feature):
        if not self.token:raise LicenseError('login_required',401)
        return self.call('access',{'feature':feature})
