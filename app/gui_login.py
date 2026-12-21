"""Local in-app Telegram sign-in. No credentials, OTPs or passwords in logs."""
import asyncio,json,queue,threading,re
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox
from personal_config import DEFAULT_API

BG='#142238'; TEXT='#e6eef8'; MUTED='#9aafc7'; GREEN='#55d6a2'

def error_text(exc):
    name=type(exc).__name__
    messages={'PhoneNumberInvalidError':'Telefon raqami noto‘g‘ri.','PhoneCodeInvalidError':'Tasdiqlash kodi noto‘g‘ri.','PhoneCodeExpiredError':'Kod muddati tugagan. Qaytadan kod so‘rang.','PasswordHashInvalidError':'Ikki bosqichli parol noto‘g‘ri.','ApiIdInvalidError':'API ID yoki API HASH noto‘g‘ri.','PhoneNumberBannedError':'Bu telefon raqami Telegram tomonidan cheklangan.','TimeoutError':'Ulanish vaqti tugadi. Internetni tekshiring.','ConnectionError':'Telegramga ulanib bo‘lmadi. Internetni tekshiring.'}
    if name=='FloodWaitError':return f'Telegram cheklovi: {getattr(exc,"seconds",0)} soniyadan keyin qayta urinib ko‘ring.'
    return messages.get(name,'Telegram xatosi: '+name)

class LoginDialog(tk.Toplevel):
    def __init__(self,root,base,on_success):
        super().__init__(root);self.base=Path(base);self.on_success=on_success;self.title('Telegramga kirish');self.geometry('510x510');self.minsize(480,490);self.configure(bg=BG);self.transient(root);self.protocol('WM_DELETE_WINDOW',self.cancel);self.commands=queue.Queue();self.results=queue.Queue();self.closed=threading.Event();self.worker=None;self.stage='phone';self.busy=False
        cfg=dict(DEFAULT_API)
        try:cfg.update(json.loads((self.base/'config.json').read_text(encoding='utf-8')))
        except (OSError,ValueError):pass
        self.vars={k:tk.StringVar(value=v) for k,v in [('api_id',str(cfg['api_id'])),('api_hash',cfg['api_hash']),('phone',''),('code',''),('password','')]}
        self.entries={};self.labels={}
        tk.Label(self,text='TELEGRAM  /  KIRISH',font=('Segoe UI',19,'bold'),bg=BG,fg=GREEN).pack(anchor='w',padx=22,pady=(20,4))
        tk.Label(self,text='Kirish ma’lumotlari faqat shu kompyuterda ishlatiladi.',bg=BG,fg=MUTED,wraplength=440,justify='left').pack(anchor='w',padx=22,pady=(0,8))
        self.form=tk.Frame(self,bg=BG);self.form.pack(fill='x',padx=22)
        for k,label,show in [('api_id','API ID',''),('api_hash','API HASH','*'),('phone','Telefon raqami (+998...)',''),('code','Telegram tasdiqlash kodi','*'),('password','Ikki bosqichli parol (2FA)','*')]:
            f=tk.Frame(self.form,bg=BG);tk.Label(f,text=label,bg=BG,fg=MUTED).pack(anchor='w');e=ttk.Entry(f,textvariable=self.vars[k],show=show);e.pack(fill='x',pady=(2,6));self.entries[k]=e;self.labels[k]=f
        for k in ('api_id','api_hash','phone'):self.labels[k].pack(fill='x')
        self.status=tk.StringVar(value='Telefon raqamingizni kiriting yoki mavjud sessiyani tekshiring.');tk.Label(self,textvariable=self.status,bg=BG,fg=TEXT,wraplength=450,justify='left').pack(anchor='w',padx=22,pady=7)
        buttons=tk.Frame(self,bg=BG);buttons.pack(fill='x',padx=22,pady=(3,12));self.go=ttk.Button(buttons,text='Kirish / kod olish',command=self.submit,style='Accent.TButton');self.go.pack(side='left',fill='x',expand=True);ttk.Button(buttons,text='Bekor qilish',command=self.cancel).pack(side='right',padx=(8,0));self.bind('<Return>',lambda e:self.submit());self.entries['phone'].focus_set();self.after(100,self.poll)
    def submit(self):
        if self.busy:return
        if self.stage=='phone':
            aid=self.vars['api_id'].get().strip();ah=self.vars['api_hash'].get().strip();phone=self.vars['phone'].get().strip().replace(' ','')
            if not aid.isdigit() or not re.fullmatch('[0-9a-fA-F]{32}',ah):self.status.set('API ID yoki API HASH formatini tekshiring.');return
            if phone and not re.fullmatch(r'\+\d{7,15}',phone):self.status.set('Telefonni xalqaro formatda kiriting: +998...');return
            self.set_busy('Telegramga ulanmoqda…');self.worker=threading.Thread(target=self.run,args=(int(aid),ah,phone),daemon=True);self.worker.start()
        else:
            value=self.vars[self.stage].get().strip() if self.stage=='code' else self.vars[self.stage].get()
            if not value:self.status.set('Maydonni to‘ldiring.');return
            self.vars[self.stage].set('');self.set_busy('Tekshirilmoqda…');self.commands.put((self.stage,value))
    def set_busy(self,msg):self.busy=True;self.go.configure(state='disabled');self.status.set(msg)
    def run(self,aid,ah,phone):
        try:asyncio.run(self.auth(aid,ah,phone))
        except Exception as e:self.results.put(('fatal',error_text(e)))
    async def auth(self,aid,ah,phone):
        from telethon import TelegramClient
        from telethon.errors import SessionPasswordNeededError,PhoneCodeInvalidError,PasswordHashInvalidError
        client=TelegramClient(str(self.base/'telegram'),aid,ah,timeout=15,connection_retries=1,request_retries=1,flood_sleep_threshold=0)
        async def cmd():
            while not self.closed.is_set():
                try:return self.commands.get_nowait()
                except queue.Empty:await asyncio.sleep(.1)
            return ('cancel','')
        try:
            await asyncio.wait_for(client.connect(),40)
            if not await client.is_user_authorized():
                if not phone: self.results.put(('fatal','Faol sessiya topilmadi. Telefon raqamini kiriting.'));return
                sent=await asyncio.wait_for(client.send_code_request(phone),40);self.results.put(('code','Telegram yuborgan tasdiqlash kodini kiriting.'))
                while True:
                    stage,value=await cmd()
                    if stage=='cancel':return
                    try:await asyncio.wait_for(client.sign_in(phone=phone,code=value,phone_code_hash=sent.phone_code_hash),40);break
                    except PhoneCodeInvalidError:self.results.put(('code','Kod noto‘g‘ri. Qayta kiriting.'))
                    except SessionPasswordNeededError:
                        self.results.put(('password','Ikki bosqichli himoya parolini kiriting.'))
                        while True:
                            stage,value=await cmd()
                            if stage=='cancel':return
                            try:await asyncio.wait_for(client.sign_in(password=value),40);break
                            except PasswordHashInvalidError:self.results.put(('password','Parol noto‘g‘ri. Qayta kiriting.'))
                        break
            if self.closed.is_set():return
            if not await client.is_user_authorized():raise RuntimeError('authorization')
            tmp=self.base/'config.json.tmp';tmp.write_text(json.dumps({'api_id':aid,'api_hash':ah}),encoding='utf-8');tmp.replace(self.base/'config.json')
        finally:await client.disconnect()
        if not self.closed.is_set():self.results.put(('success','Telegramga muvaffaqiyatli kirildi.'))
    def poll(self):
        try:
            while True:
                typ,msg=self.results.get_nowait();self.status.set(msg);self.busy=False;self.go.configure(state='normal')
                if typ=='success':self.closed.set();self.worker=None;self.destroy();self.on_success();return
                if typ=='fatal':self.stage='phone';self.go.configure(text='Kirish / kod olish');[self.labels[k].pack_forget() for k in ('code','password')];[self.entries[k].configure(state='normal') for k in ('api_id','api_hash','phone')]
                elif typ in ('code','password'):
                    self.stage=typ;[self.labels[k].pack_forget() for k in ('code','password')];self.labels[typ].pack(fill='x');self.go.configure(text='Tasdiqlash');[self.entries[k].configure(state='disabled') for k in ('api_id','api_hash','phone')];self.entries[typ].focus_set()
        except queue.Empty:pass
        if not self.closed.is_set():self.after(100,self.poll)
    def cancel(self):
        self.closed.set();self.commands.put(('cancel',''));self.destroy()
