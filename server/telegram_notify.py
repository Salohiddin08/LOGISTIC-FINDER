"""Opt-in subscription alerts, never sends marketing or login/payment information."""
import json, urllib.request, urllib.parse
from .core import digest
MESSAGES={
'trial_activated':('Sinov muddati boshlandi (24 soat).','Пробный период активирован (24 часа).'),
'trial_1h':('Sinov muddati tugashiga 1 soatdan kam qoldi.','До окончания пробного периода осталось не более часа.'),
'trial_expired':('Sinov muddati tugadi.','Пробный период завершён.'),
'payment_approved':('To‘lov tasdiqlandi.','Платёж подтверждён.'),
'payment_rejected':('To‘lov rad etildi.','Платёж отклонён.'),
'subscription_activated':('Obunangiz faollashtirildi.','Подписка активирована.'),
'subscription_3d':('Obuna tugashiga 3 kundan kam qoldi.','До окончания подписки осталось не более 3 дней.'),
'subscription_1d':('Obuna tugashiga 1 kundan kam qoldi.','До окончания подписки осталось не более дня.'),
'subscription_expired':('Obuna muddati tugadi.','Подписка истекла.')}
class Bot:
    def __init__(self,core,token):self.core=core;self.token=token;self.offset=0
    def request(self,method,data):
        req=urllib.request.Request('https://api.telegram.org/bot'+self.token+'/'+method,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
    def tick(self):
        updates=self.request('getUpdates',{'offset':self.offset,'timeout':0,'allowed_updates':['message']}).get('result',[])
        for update in updates:
            msg=update.get('message',{});chat=msg.get('chat',{});text=msg.get('text','')
            if chat.get('type')=='private' and text.startswith('/start '):
                code=text.split(' ',1)[1].strip()
                with self.core.tx() as c:
                    user=c.execute('SELECT user_id FROM telegram_codes WHERE code_hash=? AND expires_ms>?',(digest(code),self.core.clock())).fetchone()
                    if user and not c.execute('SELECT 1 FROM telegram_links WHERE chat_id=? AND user_id!=?',(str(chat['id']),user[0])).fetchone():
                        c.execute('INSERT INTO telegram_links VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET chat_id=excluded.chat_id',(user[0],str(chat['id'])))
                        # Only send new events after the user links their account.
                        c.execute("UPDATE subscription_notifications SET telegram_state='skipped' WHERE user_id=? AND telegram_state='new'",(user[0],))
                        c.execute('DELETE FROM telegram_codes WHERE user_id=?',(user[0],))
            self.offset=max(self.offset,update['update_id']+1)
        # Claim before sending: no duplicate sends after timeouts/crashes. An ambiguous send is not retried.
        for _ in range(30):
            with self.core.tx() as c:
                r=c.execute("SELECT n.id,n.kind,l.chat_id,u.lang FROM subscription_notifications n JOIN telegram_links l ON n.user_id=l.user_id JOIN users u ON u.id=n.user_id WHERE n.telegram_state='new' AND u.disabled=0 ORDER BY n.id LIMIT 1").fetchone()
                if not r:break
                c.execute("UPDATE subscription_notifications SET telegram_state='attempted' WHERE id=?",(r['id'],))
            sent=False
            try:sent=self.request('sendMessage',{'chat_id':r['chat_id'],'text':MESSAGES[r['kind']][r['lang']=='ru']}).get('ok',False)
            finally:
                with self.core.tx() as c:c.execute('UPDATE subscription_notifications SET telegram_state=? WHERE id=?',('sent' if sent else 'failed',r['id']))
