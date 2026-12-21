"""Frozen entrypoint: visible startup errors, sanitized diagnostics, self-test."""
import os, sys, time, traceback
from pathlib import Path

def diagnostic_dir():
    if os.environ.get('TRUCK_FINDER_DATA'):return Path(os.environ['TRUCK_FINDER_DATA'])
    if os.name=='nt':return Path(os.environ.get('LOCALAPPDATA') or Path.home())/'TruckFinderPRO'
    return Path(os.environ.get('TRUCK_FINDER_DATA') or Path(__file__).resolve().parent/'local_data')
def write_log(message):
    # Callers pass only fixed messages, exception classes, and code locations.
    line=time.strftime('%Y-%m-%d %H:%M:%S')+' | '+str(message)+'\n'
    try:
        d=diagnostic_dir();d.mkdir(parents=True,exist_ok=True);log=d/'startup.log'
        if log.exists() and log.stat().st_size>200_000:
            try:log.replace(d/'startup.previous.log')
            except OSError:pass
        with log.open('a',encoding='utf-8') as f:f.write(line)
    except OSError:pass
    try:
        if sys.stdout is not None:print(line.rstrip(),flush=True)
    except (OSError,UnicodeError):pass
def log_error(exc):
    frames=traceback.extract_tb(exc.__traceback__)[-4:]
    loc=' > '.join(Path(x.filename).name+':'+str(x.lineno)+':'+x.name for x in frames)
    write_log('ERROR '+type(exc).__name__+' '+loc)
def popup(text,error=False):
    if os.name=='nt':
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,str(text),'Logistic Finder PRO 5.0',0x40 if not error else 0x10)
            return
        except Exception:pass
    try:
        if sys.stderr is not None:print(text,file=sys.stderr,flush=True)
    except Exception:pass
def run():
    selftest='--self-test' in sys.argv
    try:
        write_log('START 5.0'+(' SELF-TEST' if selftest else ''))
        import app
        if selftest:
            app.self_test()
            write_log('SELF-TEST OK')
            return 0
        if '--login-window' in sys.argv:
            sys.argv=[sys.argv[0],sys.argv[sys.argv.index('--login-window')+1]]
            return app.login_window.main()
        return app.main(log=write_log,notify=popup)
    except Exception as exc:
        log_error(exc)
        if not selftest:popup('Dastur ochilmadi: '+type(exc).__name__+'\n\nLog: '+str(diagnostic_dir()/'startup.log')+'\nUshbu logni dasturchiga yuboring.',True)
        return 1
if __name__=='__main__':sys.exit(run() or 0)
