"""SQLite index; one row per Telegram message. Contacts are taken only from post text."""
import sqlite3,json,time,threading,datetime,zipfile,html,re,statistics
from pathlib import Path
from functools import lru_cache
from contextlib import closing
from engine import classify, parse, fingerprint, score_query, pair, city_query, country_of, nearby

@lru_cache(maxsize=2048)
def _classify_cached(text):
    return classify(text)

def checked_kind(text):
    return _classify_cached(text) if len(text)<=4096 else classify(text)

class Store:
    def __init__(self,path):
        self.path=str(path);self.lock=threading.RLock();self.db=sqlite3.connect(self.path,check_same_thread=False);self.db.row_factory=sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS messages(chat INTEGER, mid INTEGER, stamp REAL, grp TEXT, link TEXT, text TEXT, hash TEXT, kind TEXT, origin TEXT, dest TEXT, bodies TEXT, phone TEXT, user TEXT, weight REAL, volume REAL, rate TEXT, temp TEXT, PRIMARY KEY(chat,mid));
        CREATE INDEX IF NOT EXISTS msg_kind_stamp ON messages(kind,stamp DESC);
        CREATE INDEX IF NOT EXISTS msg_hash ON messages(hash);
        CREATE INDEX IF NOT EXISTS msg_stamp ON messages(stamp DESC);
        CREATE INDEX IF NOT EXISTS msg_route ON messages(origin COLLATE NOCASE,dest COLLATE NOCASE,stamp DESC);
        CREATE TABLE IF NOT EXISTS crm(chat INTEGER,mid INTEGER,status TEXT DEFAULT '',note TEXT DEFAULT '',favorite INTEGER DEFAULT 0,PRIMARY KEY(chat,mid));
        CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
        CREATE TABLE IF NOT EXISTS searches(id INTEGER PRIMARY KEY,stamp REAL,params TEXT);
        ''');self.db.commit()
    def setting(self,k,default=None):
        with self.lock:
            row=self.db.execute('SELECT v FROM settings WHERE k=?',(k,)).fetchone()
            return json.loads(row[0]) if row else default
    def set_setting(self,k,v):
        with self.lock:self.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(k,json.dumps(v,ensure_ascii=False)));self.db.commit()
    def insert(self,chat,mid,stamp,grp,link,text):
        with self.lock:
            old=self.db.execute('SELECT text FROM messages WHERE chat=? AND mid=?',(chat,mid)).fetchone()
        if old and old[0]==text:return None
        p=parse(text)
        with self.lock:
            self.db.execute('INSERT OR REPLACE INTO messages VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(chat,mid,stamp,grp,link,text,fingerprint(text),p['kind'],p['origin'],p['dest'],json.dumps(p['bodies']),p['phone'],p['user'],p['weight'],p['volume'],p['rate'],p['temp']));self.db.commit()
        return {**p,'chat':chat,'mid':mid,'stamp':stamp,'grp':grp,'link':link,'text':text,'hash':fingerprint(text)}
    def delete(self,chat,ids):
        if chat is None:return
        with self.lock:
            self.db.executemany('DELETE FROM messages WHERE chat=? AND mid=?',[(chat,i) for i in ids]);self.db.commit()
    @staticmethod
    def unpack(row):
        d=dict(row);d['bodies']=json.loads(d['bodies']);return d
    def counts(self):
        with self.lock:
            c={r[0]:r[1] for r in self.db.execute('SELECT kind,count(*) FROM messages GROUP BY kind')};g=self.db.execute('SELECT count(distinct chat) FROM messages').fetchone()[0]
        return g,sum(c.values()),c.get('truck',0),c.get('cargo',0)
    def _rows_query(self,kind,hours,limit,fav,exclude_special=False):
        sql="SELECT m.*,coalesce(c.status,'') status,coalesce(c.note,'') note,coalesce(c.favorite,0) favorite FROM messages m LEFT JOIN crm c ON c.chat=m.chat AND c.mid=m.mid WHERE 1=1";args=[]
        if kind!='all':sql+=' AND m.kind=?';args.append(kind)
        if hours:sql+=' AND m.stamp>=?';args.append(time.time()-hours*3600)
        if fav:sql+=' AND c.favorite=1'
        if exclude_special:sql+=" AND m.kind!='special'"
        sql+=' ORDER BY m.stamp DESC,m.mid DESC'
        if limit:sql+=' LIMIT ?';args.append(limit)
        return sql,args
    def rows(self,kind='all',hours=24,limit=0,fav=False):
        sql,args=self._rows_query(kind,hours,limit,fav)
        with self.lock:return [self.unpack(r) for r in self.db.execute(sql,args)]
    def iter_search_rows(self,kind,hours,fav,exclude_special):
        sql,args=self._rows_query(kind,hours,0,fav,exclude_special)
        if self.path==':memory:':
            with self.lock:rows=self.db.execute(sql,args).fetchall()
            yield from (self.unpack(row) for row in rows);return
        # WAL reader uses its own read-only connection. Large searches no
        # longer hold the writer's mutex or allocate every row in memory.
        with closing(sqlite3.connect(Path(self.path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
            db.row_factory=sqlite3.Row
            for row in db.execute(sql,args):yield self.unpack(row)
    def search(self,kind='truck',hours=24,origin='',dest='',body='all',near=True,keyword='',fav=False,dedup=True,limit=1000,exclude_special=False):
        seen=set();out=[];filtered=bool(origin or dest or body!='all');key=keyword.casefold()
        with closing(self.iter_search_rows(kind,hours,fav,exclude_special)) as rows:
            for r in rows:
                if key and key not in r['text'].casefold():continue
                if dedup and r['hash'] in seen:continue
                if filtered:
                    score,why=score_query(r,origin,dest,body,near)
                    if not score:continue
                else:score,why=0,''
                if kind in ('truck','cargo') and checked_kind(r['text'])!=kind:continue
                seen.add(r['hash']);r['score']=score;r['why']=why;out.append(r)
                # Unfiltered results are already newest-first in SQL.
                if not filtered and limit and len(out)>=limit:break
        if filtered:out.sort(key=lambda r:(r['score'],r['stamp']),reverse=True)
        return out[:limit] if limit else out
    def matches(self,hours=24,near=True,max_results=500,origin="",dest="",body="all"):
        trucks=self.rows('truck',hours);cargos=self.rows('cargo',hours)
        # Cache matching inputs; deduplicate identical posts first.
        def uniq(rows):
            d={}
            for r in rows:d.setdefault(r['hash'],r)
            return list(d.values())
        trucks,cargos=uniq([r for r in trucks if classify(r['text'])=='truck']),uniq([r for r in cargos if classify(r['text'])=='cargo'])
        if origin or dest or body!='all':
            cargos=[r for r in cargos if score_query(r,origin,dest,body,near)[0]]
            trucks=[r for r in trucks if score_query(r,origin,dest,body,near)[0]]
        result=[]
        # Bounded current analysis; older data remains searchable. Explicitly report counts.
        for c in cargos[:300]:
            if not c['origin'] or not c['dest']:continue
            for t in trucks[:1500]:
                s,w=pair(t,c,near)
                if s>=45:result.append({**t,'score':s,'why':w,'cargo':c})
        result.sort(key=lambda r:(r['score'],r['stamp'],r['cargo']['stamp']),reverse=True)
        return result[:max_results],len(trucks),len(cargos)
    def reindex(self,progress=None):
        if self.setting('analysis_version',0)==27:return 0
        with self.lock: rows=self.db.execute('SELECT chat,mid,text FROM messages').fetchall()
        for i in range(0,len(rows),250):
            batch=[]
            for chat,mid,text in rows[i:i+250]:
                p=parse(text);batch.append((p['kind'],p['origin'],p['dest'],json.dumps(p['bodies']),p['phone'],p['user'],p['weight'],p['volume'],p['rate'],p['temp'],chat,mid,text))
            with self.lock:self.db.executemany('UPDATE messages SET kind=?,origin=?,dest=?,bodies=?,phone=?,user=?,weight=?,volume=?,rate=?,temp=? WHERE chat=? AND mid=? AND text=?',batch);self.db.commit()
            if progress:progress(min(i+250,len(rows)),len(rows))
        self.set_setting('analysis_version',27);return len(rows)
    def route_rates(self,origin,dest,body='all',hours=720):
        if not origin or not dest:return []
        a,b=city_query(origin),city_query(dest);groups={};seen=set()
        for r in self.rate_candidates(a,b,hours):
            if r['kind'] not in ('cargo','truck') or classify(r['text']) != r['kind'] or not r['rate'] or not r['origin'] or not r['dest']:continue
            # Rates require exact city direction; never mix nearby routes or opposite direction.
            if city_query(r['origin'])!=a or city_query(r['dest'])!=b:continue
            if body!='all' and body not in r['bodies']:continue
            try:value,cur=r['rate'].split();value=int(value)
            except (ValueError,AttributeError):continue
            if cur=='?' or not 0<value:continue
            # Reposts and identical offers with same listed contact are counted once.
            key=(r['kind'],cur,value,tuple(sorted(r['bodies'])),r['phone'] or r['user'] or r['hash'])
            if key in seen:continue
            seen.add(key);groups.setdefault((r['kind'],cur),[]).append(r)
        out=[]
        for (kind,cur),rows in sorted(groups.items()):
            vals=[int(r['rate'].split()[0]) for r in rows]
            out.append(dict(kind=kind,currency=cur,n=len(vals),min=min(vals),max=max(vals),median=statistics.median(vals),mean=statistics.mean(vals),rows=rows))
        return out
    def rate_candidates(self,a,b,hours):
        # Parsed routes are canonical for known cities; NOCASE covers common raw Latin names.
        q="SELECT * FROM messages WHERE kind IN ('cargo','truck') AND rate != '' AND origin = ? COLLATE NOCASE AND dest = ? COLLATE NOCASE"; args=[a,b]
        if hours:q+=' AND stamp>=?';args.append(time.time()-hours*3600)
        q+=' ORDER BY stamp DESC'
        with self.lock:return [self.unpack(r) for r in self.db.execute(q,args)]
    def dashboard(self,hours=24):
        where=' WHERE stamp>=?' if hours else ''; args=[time.time()-hours*3600] if hours else []
        with self.lock:
            c={k:(n,u) for k,n,u in self.db.execute('SELECT kind,count(*),count(distinct hash) FROM messages'+where+' GROUP BY kind',args)}
            groups=self.db.execute('SELECT count(distinct chat) FROM messages'+where,args).fetchone()[0]
            routes=self.db.execute("SELECT origin,dest,kind,count(distinct hash) n FROM messages"+where+(' AND ' if where else ' WHERE ')+"kind IN ('truck','cargo') AND origin!='' AND dest!='' GROUP BY origin,dest,kind ORDER BY n DESC LIMIT 30",args).fetchall()
            active=self.db.execute('SELECT grp,count(*) n FROM messages'+where+' GROUP BY chat,grp ORDER BY n DESC LIMIT 10',args).fetchall()
            last=self.db.execute('SELECT max(stamp) FROM messages'+where,args).fetchone()[0]
        return {'groups':groups,'total':sum(x[0] for x in c.values()),'kinds':c,'routes':[tuple(r) for r in routes],'active':[tuple(r) for r in active],'last':last}
    def crm(self,r,status,note,favorite):
        with self.lock:self.db.execute('INSERT OR REPLACE INTO crm VALUES (?,?,?,?,?)',(r['chat'],r['mid'],status,note,int(favorite)));self.db.commit()
    def add_history(self,p):
        with self.lock:self.db.execute('INSERT INTO searches(stamp,params) VALUES (?,?)',(time.time(),json.dumps(p,ensure_ascii=False)));self.db.execute('DELETE FROM searches WHERE id NOT IN (SELECT id FROM searches ORDER BY id DESC LIMIT 50)');self.db.commit()
    def history(self):
        with self.lock:return [(r[0],json.loads(r[1])) for r in self.db.execute('SELECT stamp,params FROM searches ORDER BY id DESC')]
    def clear(self):
        with self.lock:self.db.executescript('DELETE FROM messages;DELETE FROM crm;DELETE FROM searches;');self.db.commit()

# Minimal standards-compliant XLSX: all cells inline strings (no formula injection).
def export_xlsx(path,rows):
    columns=['Sana','Tur','Qayerdan','Qayerga','Kuzov','Stavka','E’londagi telefon','E’londagi Telegram','Guruh','Xabar havolasi','Holat','Izoh','Matn','Moslik','Sabab','Og‘irlik','Hajm','Harorat']
    data=[columns]
    for r in rows:
        data.append([datetime.datetime.fromtimestamp(r['stamp']).strftime('%Y-%m-%d %H:%M'),r['kind'],r['origin'],r['dest'],', '.join(r['bodies']),r['rate'],r['phone'],r['user'],r['grp'],r['link'],r.get('status',''),r.get('note',''),r['text'],r.get('score',''),r.get('why',''),r.get('weight'),r.get('volume'),r.get('temp')])
    def esc(x):return html.escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(x if x is not None else ''))[:32767])
    sheet=['<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols><col min="1" max="18" width="23" customWidth="1"/><col min="13" max="13" width="75" customWidth="1"/></cols><sheetData>']
    for i,row in enumerate(data,1):sheet.append(f'<row r="{i}">'+''.join(f'<c r="{chr(65+j)}{i}" t="inlineStr"><is><t xml:space="preserve">{esc(x)}</t></is></c>' for j,x in enumerate(row))+'</row>')
    sheet.append('</sheetData></worksheet>')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Truck Finder" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml',''.join(sheet))
