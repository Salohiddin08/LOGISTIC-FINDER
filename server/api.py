"""ASGI entry point. Deploy behind HTTPS; never expose raw HTTP on the internet."""
import asyncio, os, time, threading, json
from collections import deque, defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .core import Core, Fault

DB=Path(os.environ.get('LF_DB','data/subscriptions.sqlite3'))
core=None
lock=threading.Lock()
attempts=defaultdict(deque)
auth_slots=threading.BoundedSemaphore(2)
def rate(ip,op,username):
    if op not in ('login','register'):return
    n=time.monotonic()
    with lock:
        for k in list(attempts):
            if not attempts[k] or attempts[k][-1]<n-300:del attempts[k]
        keys=[('ip:'+ip,120),('account:'+str(username).strip().lower()[:40],8)]
        if len(attempts)>=10000 and any(k not in attempts for k,_ in keys):raise Fault('rate_limited',429)
        for k,limit in keys:
            queue=attempts[k]
            while queue and queue[0]<n-300:queue.popleft()
            if len(queue)>=limit:raise Fault('rate_limited',429)
        for k,_ in keys:attempts[k].append(n)
def invoke(op,q,token,ip):
    rate(ip,op,q.get("username",""))
    if op in ('login','register'):
        if not auth_slots.acquire(blocking=False):raise Fault('rate_limited',429)
        try:return core.call(op,q,token)
        finally:auth_slots.release()
    return core.call(op,q,token)
async def worker():
    from .telegram_notify import Bot
    bot=Bot(core,os.environ.get('LF_NOTIFICATION_BOT_TOKEN',''))
    while True:
        try:
            await run_in_threadpool(core.tick)
            if bot.token:await run_in_threadpool(bot.tick)
        except Exception:
            # Never print request content, credentials, or bot URLs.
            pass
        await asyncio.sleep(15)
@asynccontextmanager
async def lifespan(app):
    global core
    core=Core(DB);task=asyncio.create_task(worker())
    try:yield
    finally:
        task.cancel()
        try:await task
        except asyncio.CancelledError:pass
app=FastAPI(title='Logistic Finder Subscription Authority',docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
@app.get('/health')
def health():return {'ok':True}
@app.post('/v1/rpc')
async def rpc(request:Request):
    try:
        raw=bytearray()
        async for part in request.stream():
            raw.extend(part)
            if len(raw)>6_000_000:raise Fault('request_too_large',413)
        try:body=json.loads(raw)
        except Exception:raise Fault('invalid_request')
        if not isinstance(body,dict) or not isinstance(body.get('op'),str) or len(body['op'])>64 or not isinstance(body.get('data',{}),dict):raise Fault('invalid_request')
        auth=request.headers.get('authorization','')
        token=auth[7:] if auth.startswith('Bearer ') and len(auth)<256 else ''
        result=await run_in_threadpool(invoke,body['op'],body.get('data',{}),token,request.client.host if request.client else 'unknown')
        return JSONResponse(result,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    except Fault as e:return JSONResponse({'code':e.code,'error':e.code},status_code=e.status,headers={'Cache-Control':'no-store'})
    except (TypeError,ValueError,OverflowError,KeyError):return JSONResponse({'error':'invalid_request','code':'invalid_request'},status_code=400)
    except Exception:return JSONResponse({'error':'server_error','code':'server_error'},status_code=500)
