"""Read-only Telegram group monitoring. Does not join groups or send messages."""
import asyncio,json,queue,threading,time
from datetime import datetime,timezone,timedelta
from pathlib import Path

def message_link(entity,chat,mid):
    username=getattr(entity,'username',None)
    if username:return f'https://t.me/{username}/{mid}'
    if str(chat).startswith('-100'):return f'https://t.me/c/{str(chat)[4:]}/{mid}'
    # Telegram does not guarantee per-message web links for basic private groups.
    return ''

class Monitor:
    def __init__(self,base,store,events):
        self.base=Path(base);self.store=store;self.events=events;self.commands=queue.Queue();self.thread=None;self.stop=threading.Event();self.cancel=threading.Event()
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.stop.clear();self.cancel.clear();self.commands=queue.Queue();self.thread=threading.Thread(target=self._run,daemon=True);self.thread.start()
    def _run(self):
        try:asyncio.run(self._main())
        except Exception as e:self.events.put(('error',f'{type(e).__name__}: {e}'))
        finally:self.events.put(('offline',None))
    async def _main(self):
        from telethon import TelegramClient,events
        from telethon.errors import FloodWaitError
        cfg=json.loads((self.base/'config.json').read_text(encoding='utf-8'))
        client=TelegramClient(str(self.base/'telegram'),int(cfg['api_id']),cfg['api_hash'],flood_sleep_threshold=0,request_retries=2)
        selected=set();entities={};titles={};scan_task=None;scanning=False;processed=0
        async def wait(seconds):
            for _ in range(int(seconds)+1):
                if self.stop.is_set() or self.cancel.is_set():return False
                await asyncio.sleep(1)
            return True
        async def ingest(chat,msg,notify=False):
            nonlocal processed
            text=getattr(msg,'message','') or ''
            if not text.strip():return
            date=msg.date or datetime.now(timezone.utc)
            if date.tzinfo is None:date=date.replace(tzinfo=timezone.utc)
            row=await asyncio.to_thread(self.store.insert,chat,msg.id,date.timestamp(),titles.get(chat,str(chat)),message_link(entities.get(chat),chat,msg.id),text)
            if row:
                processed+=1
                if notify and row['kind'] in ('truck','cargo'):
                    self.events.put(('new',row))
                if processed%100==0:self.events.put(('counts',None))
        async def scan(ids,hours):
            nonlocal scanning
            scanning=True;self.cancel.clear();total=0;errors=0;cutoff=datetime.now(timezone.utc)-timedelta(hours=hours) if hours else None
            try:
                for i,chat in enumerate(ids,1):
                    if self.stop.is_set() or self.cancel.is_set():break
                    self.events.put(('progress',f'{i}/{len(ids)} · {titles.get(chat,chat)} · {total} xabar'))
                    offset=0
                    while not self.stop.is_set() and not self.cancel.is_set():
                        try:
                            async for msg in client.iter_messages(entities[chat],offset_id=offset,wait_time=1):
                                if self.stop.is_set() or self.cancel.is_set():break
                                if cutoff and msg.date and msg.date<cutoff:break
                                offset=msg.id;await ingest(chat,msg);total+=1
                                if total%100==0:self.events.put(('progress',f'{i}/{len(ids)} · {titles.get(chat,chat)} · {total} xabar'))
                            break
                        except FloodWaitError as e:
                            self.events.put(('progress',f'Telegram FloodWait: {e.seconds} soniya · {i}/{len(ids)}'))
                            if not await wait(e.seconds):break
                        except Exception as e:
                            errors+=1;self.events.put(('log',f'{titles.get(chat,chat)}: {type(e).__name__}: {e}'));break
                    await asyncio.sleep(.3)
            finally:
                scanning=False;self.events.put(('scan_done',f'Tarix: {total} matnli/xizmat xabari tekshirildi; guruh xatolari: {errors}'+(' · to‘xtatildi' if self.cancel.is_set() or self.stop.is_set() else ' · yakunlandi')))
        await client.connect()
        try:
            if not await client.is_user_authorized():raise RuntimeError('Telegramga qayta kirish kerak. Telegram bo‘limidagi kirish tugmasini bosing.')
            self.events.put(('status','Guruhlar yuklanmoqda…'))
            async for d in client.iter_dialogs():
                if self.stop.is_set():return
                if not (d.is_group or d.is_channel):continue
                entities[d.id]=d.entity;titles[d.id]=d.name or str(d.id)
            self.events.put(('groups',sorted(titles.items(),key=lambda x:x[1].casefold())))
            self.events.put(('status','Ulandi · guruhlarni tanlang'))
            @client.on(events.NewMessage())
            async def new(event):
                if event.chat_id in selected:
                    try:await ingest(event.chat_id,event.message,True)
                    except Exception as e:self.events.put(('log',str(e)))
            @client.on(events.MessageEdited())
            async def edited(event):
                if event.chat_id in selected:
                    try:await ingest(event.chat_id,event.message,True)
                    except Exception as e:self.events.put(('log',str(e)))
            @client.on(events.MessageDeleted())
            async def deleted(event):
                if event.chat_id in selected:await asyncio.to_thread(self.store.delete,event.chat_id,event.deleted_ids)
            while not self.stop.is_set():
                if not client.is_connected():
                    self.events.put(('status','Qayta ulanmoqda…'));await client.connect()
                try:cmd,arg=self.commands.get_nowait()
                except queue.Empty:await asyncio.sleep(.2);continue
                if cmd=='select':
                    selected=set(arg)&set(entities);self.events.put(('status',f'LIVE · {len(selected)} guruh'))
                elif cmd=='scan':
                    if scanning:self.events.put(('log','Tekshiruv allaqachon boshlangan.'));continue
                    ids,hours=arg;selected=set(ids)&set(entities);scan_task=asyncio.create_task(scan([i for i in ids if i in selected],hours));self.events.put(('status',f'LIVE · {len(selected)} guruh'))
        finally:
            self.cancel.set()
            if scan_task and not scan_task.done():
                scan_task.cancel()
                try:await scan_task
                except asyncio.CancelledError:pass
            await client.disconnect()
