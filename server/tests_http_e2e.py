"""Runs an actual ASGI server and two local desktop HTTP servers with temporary data.
No real ATI/Telegram credentials, network calls or payments."""
import base64, contextlib, json, os, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error, uuid
from pathlib import Path
from server.core import Core
ROOT=Path(__file__).resolve().parents[1]
PASSWORD='Fixture-password-123'
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def call(url,route,data=None,origin=None):
    req=urllib.request.Request(url+route,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json',**({'Origin':origin} if origin else {})})
    try:
        with urllib.request.urlopen(req,timeout=15) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
def run():
    with tempfile.TemporaryDirectory() as td,contextlib.ExitStack() as stack:
        temp=Path(td);db=temp/'server.sqlite3';c=Core(db);c.register({'username':'fixture_admin','password':PASSWORD},role='admin')
        def proc(args,env):
            p=subprocess.Popen(args,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            def cleanup():
                if p.poll() is None:p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill();p.wait()
                p.stdout.close();p.stderr.close()
            stack.callback(cleanup);return p
        url='http://127.0.0.1:'+str(port());p=proc([sys.executable,'-m','uvicorn','server.api:app','--host','127.0.0.1','--port',url.rsplit(':',1)[1],'--no-access-log'],{**os.environ,'LF_DB':str(db)})
        for _ in range(80):
            try:
                if call(url,'/health')[0]==200:break
            except OSError:time.sleep(.15)
        else:raise RuntimeError('Authority startup failed')
        def desktop(name):
            p=proc([sys.executable,str(ROOT/'app/bootstrap.py'),'--no-browser'],{**os.environ,'LF_LICENSE_URL':url,'LF_DEV_HTTP':'1','TRUCK_FINDER_DATA':str(temp/name)})
            for line in p.stdout:
                if line.startswith('http://127.0.0.1:'):
                    link=line.strip();origin=link.split('/',3)[0]+'//'+link.split('/',3)[2]
                    return lambda route,body=None:call(link,route,body,origin)
            raise RuntimeError('Desktop startup failed')
        a=desktop('client');admin=desktop('admin')
        def rpc(client,op,data=None,expected=200):
            status,body=client('license',{'op':op,'data':data or {}})
            assert status==expected,(op,status,body);return body
        assert a('state')[1]['license']['user'] is None
        assert a('search',{'kind':'truck'})[0]==401
        rpc(a,'register',{'username':'fixture_user','password':PASSWORD})
        assert 'token' not in rpc(a,'login',{'username':'fixture_user','password':PASSWORD})
        q=rpc(a,'quote',{'plan':'basic'})
        pay=rpc(a,'payment_request',{'plan':'basic','quote_id':q['quote_id'],'amount':q['amount'],'key':uuid.uuid4().hex,'receipt':base64.b64encode(b'%PDF-1.4 fixture').decode()})
        assert rpc(a,'me')['status']=='none'
        rpc(a,'admin_approve',{'id':pay['id'],'reason':'test'},403)
        rpc(admin,'login',{'username':'fixture_admin','password':PASSWORD})
        rpc(admin,'admin_approve',{'id':pay['id'],'reason':'fixture receipt checked'})
        assert rpc(a,'me')['features']==['ati']
        assert a('search',{'kind':'truck'})[0]==403
        assert a('ati',{'action':'poll_loads','verified_keyword':''})[0]==403
        assert a('state')[1]['groups']==[]
        assert a('ui_preferences',{'theme':'light','lang':'ru'})[1]=={'theme':'light','lang':'ru'}
        assert a('state')[1]['ui_preferences']['theme']=='light'
        rpc(admin,'admin_disable',{'user_id':pay['user_id'],'reason':'fixture termination'})
        assert a('search',{'kind':'truck'})[0]==401
        assert a('state')[1]['license']['user'] is None
        # Independent trial profile, with full access; no real message messages or contacts.
        trial=desktop('trial');rpc(trial,'register',{'username':'fixture_trial','password':PASSWORD});rpc(trial,'login',{'username':'fixture_trial','password':PASSWORD})
        t=rpc(trial,'trial');assert 'telegram' in t['features']
        assert trial('search',{'kind':'truck'})[0]==200
        assert rpc(trial,'trial',expected=409)['code']=='trial_unavailable'
        print('HTTP E2E OK: real server + three desktop processes, login, payment request, approval, feature protection, trial, termination, theme persistence')
if __name__=='__main__':run()
