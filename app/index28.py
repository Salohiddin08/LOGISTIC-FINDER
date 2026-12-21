from store import Store
from engine import parse,split_ads,fingerprint,classify,score_query
import sqlite3,json,time
from pathlib import Path
from contextlib import closing

class Index(Store):
    """Separate row per unambiguous ad; original Telegram IDs retained in links."""
    def insert(self,chat,mid,stamp,grp,link,text):
        base=int(mid)*1000
        with self.lock:
            old=self.db.execute('SELECT text FROM messages WHERE chat=? AND mid BETWEEN ? AND ? ORDER BY mid',(chat,base,base+999)).fetchall()
        parts=split_ads(text)[:999]
        if [r[0] for r in old]==parts:return None
        rows=[]; output=None
        for offset,part in enumerate(parts):
            p=parse(part)
            # Special/dangerous cargo is excluded from operational results and contact display.
            if p['kind']=='special':continue
            if p['kind']=='other':
                p['phone']='';p['user']=''
            k=base+offset
            rows.append((chat,k,stamp,grp,link,part,fingerprint(part),p['kind'],p['origin'],p['dest'],json.dumps(p['bodies']),p['phone'],p['user'],p['weight'],p['volume'],p['rate'],p['temp']))
            if output is None or p['kind'] in ('cargo','truck'):output={**p,'chat':chat,'mid':k,'stamp':stamp,'grp':grp,'link':link,'text':part,'hash':fingerprint(part)}
        with self.lock:
            self.db.execute('DELETE FROM messages WHERE chat=? AND mid BETWEEN ? AND ?',(chat,base,base+999))
            self.db.executemany('INSERT INTO messages VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',rows);self.db.commit()
        return output
    def delete(self,chat,ids):
        if chat is None:return
        with self.lock:
            for i in ids:self.db.execute('DELETE FROM messages WHERE chat=? AND mid BETWEEN ? AND ?',(chat,int(i)*1000,int(i)*1000+999))
            self.db.commit()
    def migrate(self,old_path,progress=lambda *_:None):
        old_path=Path(old_path)
        if not old_path.exists() or self.setting('migration28',False):return 0
        count=0
        with closing(sqlite3.connect(old_path.resolve().as_uri() + '?mode=ro', uri=True)) as old:
            total=old.execute('SELECT COUNT(*) FROM messages').fetchone()[0]
            for row in old.execute('SELECT chat,mid,stamp,grp,link,text FROM messages ORDER BY stamp'):
                if '[Stavka javobiga tegishli asl e’lon]' not in row[-1]:self.insert(*row)
                count+=1
                if count%100==0:progress(count,total)
            # Keep history and dispatcher notes from the previous database.
            tables={r[0] for r in old.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            with self.lock:
                if 'crm' in tables:
                    for chat,mid,status,note,fav in old.execute('SELECT chat,mid,status,note,favorite FROM crm'):
                        key=self.db.execute('SELECT mid FROM messages WHERE chat=? AND mid BETWEEN ? AND ? ORDER BY mid LIMIT 1',(chat,int(mid)*1000,int(mid)*1000+999)).fetchone()
                        if key:self.db.execute('INSERT OR IGNORE INTO crm VALUES (?,?,?,?,?)',(chat,key[0],status,note,fav))
                if 'searches' in tables and not self.db.execute('SELECT 1 FROM searches LIMIT 1').fetchone():
                    self.db.executemany('INSERT INTO searches(stamp,params) VALUES (?,?)',old.execute('SELECT stamp,params FROM searches').fetchall())
                if 'settings' in tables:
                    for k,v in old.execute("SELECT k,v FROM settings WHERE k NOT IN ('analysis_version','migration28','ai_model')"):
                        self.db.execute('INSERT OR IGNORE INTO settings VALUES (?,?)',(k,v))
                self.db.commit()
        self.set_setting('migration28',True)
        return count
    def search(self,kind='truck',hours=24,origin='',dest='',body='all',near=False,keyword='',fav=False,dedup=True,limit=1000):
        # Two result classes with exact first; unknown body or destination only allowed
        # when the dispatcher explicitly selects nearby/partial candidates.
        rows=super().search(kind,hours,origin,dest,body,near,keyword,fav,dedup,limit=limit,exclude_special=True)
        rows=[r for r in rows if classify(r.get('text',''))!='special']
        for r in rows:
            exact=not near or score_query(r,origin,dest,body,False)[0]
            r['match']='exact' if exact else 'possible'
        return rows[:limit] if limit else rows
