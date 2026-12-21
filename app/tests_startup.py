"""Offline startup regressions. No real account or external network."""
import os,sys,tempfile,subprocess,time,json,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
import http.client
# Avoid default app data on the developer machine.
_TEMP=tempfile.TemporaryDirectory()
if os.name!='nt':os.environ['TRUCK_FINDER_DATA']=_TEMP.name
import app,bootstrap
class StartupTests(unittest.TestCase):
    def test_bundled_local_selftest(self):
        app.self_test(check_dependencies=False)
    def test_sanitized_startup_log(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.object(bootstrap,'diagnostic_dir',return_value=Path(td)):
                try:raise RuntimeError('PRIVATE-TEST-TOKEN-NEVER-LOG')
                except RuntimeError as e:bootstrap.log_error(e)
            log=(Path(td)/'startup.log').read_text(encoding='utf-8')
            self.assertIn('ERROR RuntimeError',log)
            self.assertNotIn('PRIVATE-TEST-TOKEN-NEVER-LOG',log)
    def test_no_plaintext_local_session(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'instance_url.dpapi'
            if os.name!='nt':
                app.save_instance_url(p,'http://127.0.0.1:1234/test/')
                self.assertFalse(p.exists())
            else:
                from ati_auth import _dpapi
                value='http://127.0.0.1:1234/test/'
                app.save_instance_url(p,value)
                self.assertNotIn(value.encode(),p.read_bytes())
                self.assertEqual(_dpapi(p.read_bytes(),False).decode(),value)
    def test_startup_subprocess(self):
        if os.name=='nt':
            self.skipTest('Windows build runs actual EXE self-test instead of launching real profile')
        with tempfile.TemporaryDirectory() as td:
            env={**os.environ,'TRUCK_FINDER_DATA':td}
            p=subprocess.Popen([sys.executable,str(Path(__file__).with_name('bootstrap.py')),'--no-browser'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                url=None
                for line in iter(p.stdout.readline,''):
                    if line.startswith('http://127.0.0.1:'):
                        url=line.strip();break
                self.assertIsNotNone(url)
                u=urlsplit(url);conn=http.client.HTTPConnection(u.hostname,u.port,timeout=3)
                try:
                    conn.request('GET',u.path);r=conn.getresponse();self.assertEqual(r.status,200);self.assertIn(b'PRO 5.0',r.read())
                    conn.request('POST',u.path+'action',json.dumps({'action':'exit'}),{'Origin':f'http://{u.netloc}','Content-Type':'application/json'})
                    self.assertEqual(conn.getresponse().status,200)
                finally:conn.close()
                self.assertEqual(p.wait(timeout=6),0)
                log=(Path(td)/'startup.log').read_text(encoding='utf-8')
                self.assertIn('Local server READY',log);self.assertNotIn(url,log)
            finally:
                if p.poll() is None:p.kill();p.wait()
                p.stdout.close();p.stderr.close()
if __name__=='__main__':unittest.main(verbosity=2)
