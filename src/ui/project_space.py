"""Encrypted local project snapshots. Never serialize the live bridge or hardware sessions."""
import base64
import json
import os
import secrets
import sqlite3
import threading
import time
import tempfile
import zlib
from hashlib import sha256
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from src.agent_lab.app_snapshot import protect

FIELDS=('context45','source_calls','schematic_nets','relay_pads','purchase_nets','packages','fw_blobs','fw_plan','board_index','board_rows','selection_notes','blocks','conditions','pics')
LIMIT=180*1024*1024

def encode(value):
    def binary(item):
        if isinstance(item,bytes):return {'$fl_bytes':base64.b64encode(item).decode('ascii')}
        raise TypeError(type(item).__name__)
    raw=json.dumps(value,default=binary,ensure_ascii=False,allow_nan=False).encode()
    if len(raw)>LIMIT:raise ValueError('size')
    return protect(zlib.compress(raw,2))

def decode(blob):
    def binary(obj):
        if list(obj)==['$fl_bytes']:return base64.b64decode(obj['$fl_bytes'],validate=True)
        return obj
    d=zlib.decompressobj()
    raw=d.decompress(protect(blob,True),LIMIT+1)
    if not d.eof or d.unused_data or len(raw)>LIMIT:raise ValueError('data')
    return json.loads(raw,object_hook=binary)

def local_path():
    return Path(os.environ['LOCALAPPDATA'])/'ForgeLab'/'workspaces-v1.sqlite3'

def partial_rows(batch):
    from src.eda.public_board import bom_rows
    result={}
    for tag,(_,files,points,_,summary,_,_) in (batch[1] if batch else {}).items():
        if 'bom' in files and ('gerber' not in files or not points):
            try:result[tag]=bom_rows(summary)
            except (KeyError,ValueError,TypeError):continue
    return result

def capture(bridge):
    state=bridge.state
    source=getattr(bridge,'_snapshot',None)
    lib=source[1] if source else None
    assets={k:getattr(lib,k) for k in FIELDS if hasattr(lib,k)}
    # Only retain public project attachment addresses, never signed query strings.
    import re
    if lib and getattr(lib,'downloads84',None):
        assets['downloads84']=[(x[0],x[1]) for x in lib.downloads84[:40]
            if isinstance(x,(list,tuple)) and len(x)==2 and all(isinstance(v,str) for v in x)
            and re.fullmatch(r'[\w .()+（）-]{1,100}\.(?:zip|ino|cpp|c|h|py|ini)',x[0],re.I)
            and re.fullmatch(r'https://image\.lceda\.cn/(?:attachments|oshwhub/project)/[\w/-]+\.[a-zA-Z0-9]{1,8}',x[1])]
    batch=getattr(bridge,'_active_export',None)
    # Drop old session tokens. They are regenerated when the local snapshot opens.
    boards={k:v[1:] for k,v in batch[1].items()} if batch else {}
    return dict(state=state,assets=assets,boards=boards,decision=getattr(bridge,'_decision',{}))

def hydrate(bridge,record,ui):
    item=record['state']
    state=dict(item,id=bridge.state['id']+1,busy=False)
    if 'kit' in ui:state['kit']=ui['kit']
    lib=SimpleNamespace(**record['assets'])
    if not state.get('author101') and getattr(lib,'blocks',None):
        from src.ui.evidence101 import author_brief
        state['author101']=author_brief(lib)
    if state.get('firmware') and getattr(lib,'fw_blobs',None):
        from src.agent_lab.firmware import environment95
        environment95(state['firmware'].get('entries',[]),lib.fw_blobs)
    if state.get('kit'):
        from src.agent_lab.keypad import layout
        state['kit']=dict(state['kit'],keyboard=layout(lib))
    boards={k:(secrets.token_hex(12),*v) for k,v in record['boards'].items()}
    batch=(secrets.token_hex(12),boards) if boards else None
    lib.partial_bom_rows=partial_rows(batch)
    state['partialMaterials']=lib.partial_bom_rows
    if batch:
        from src.eda.coach66 import exported87
        from src.eda.fabrication import outlines88
        state['fab88']=outlines88(boards)
        cart=ui.get('cart') or {}
        active=(cart.get('material46') or {}).get('evidence') or {}
        if active.get('origin66')=='live' and not active.get('tag87') and not cart.get('bank66'):
            items=exported87(boards)['items']
            def refs(board):
                return {p['ref'] for p in board['links57']}
            matches=[b for b in items if b['board66']==active.get('board66') and refs(b)==refs(active)]
            if len(matches)==1 and (not ui.get('publicTag') or ui['publicTag']==matches[0]['tag87']):
                others=[b for b in items if b is not matches[0]]
                if len(json.dumps([ui,others],ensure_ascii=False))<3700000:
                    active['tag87']=matches[0]['tag87']
                    cart['bank66']=others
                    cart.pop('plan83',None)
    stored=ui.get('cart') or {}
    active=(stored.get('material46') or {}).get('evidence')
    if active:
        # Prior saves sometimes retained the public preview of a different PCB.
        ui['publicTag']=active.get('tag87') or ''
    saved=[(stored.get('material46') or {}).get('evidence'),*(stored.get('bank66') or [])]
    bridge._saved93=(state['id'],[v for v in saved if isinstance(v,dict) and v.get('origin66')=='live'])
    bridge._active_export=batch
    bridge._decision=record['decision']
    bridge._offline_project=True
    bridge._packs=getattr(lib,'packages',{})
    bridge._study=lib if getattr(lib,'blocks',None) else None
    bridge._allowed_pics=set()
    bridge._snapshot=(state['title'],lib,'','') if record['assets'] else None
    bridge._eda_data=bridge._export_identity=bridge._photo=None
    bridge.stopper=threading.Event()
    bridge.state=state
    return dict(data=state,pictures=getattr(lib,'pics',{}),ui=ui)

def validate_summary107(summary, ui=None):
    if not isinstance(summary,dict) or not isinstance(summary.get("title"),str):
        raise ValueError("summary")
    for key,limit in (("pos",6),("verified",7)):
        value=summary.get(key)
        if type(value) is not int or not 0<=value<=limit:
            raise ValueError("summary")
        if ui is not None and value!=ui[key]:
            raise ValueError("inconsistent progress")


def validate(ui):
    if not isinstance(ui,dict) or any(type(ui.get(k)) is not int or not 0<=ui[k]<=n
                                      for k,n in [('pos',6),('verified',7),('stage',5)]):
        raise ValueError('step')
    if type(ui.get('seq')) is not int or not 0<=ui['seq']<2**53:
        raise ValueError('sequence')
    if type(ui.get('guided',True)) is not bool or not isinstance(ui.get('publicTag',''),str):
        raise ValueError('view')
    for name in ('notes','additions','done','incidentLog'):
        values=ui.get(name,[] if name in ('additions','incidentLog') else None)
        sparse=name in ('notes','additions')
        if (not isinstance(values,list) or (sparse and len(values)>7) or
                any(not isinstance(v,str) and not (sparse and v is None) for v in values)):
            raise ValueError(name)
    for name in ('cart','boardWork'):
        if not isinstance(ui.get(name,{}),dict):
            raise ValueError(name)
    for work in ui.get('boardWork',{}).values():
        if not isinstance(work,dict) or not isinstance(work.get('checks',[]),list):
            raise ValueError('boardWork')
    cart=ui.get('cart',{})
    if cart.get('material46') is not None and not isinstance(cart['material46'],dict):
        raise ValueError('material')
    board=(cart.get('material46') or {}).get('evidence')
    bank=cart.get('bank66',[])
    if (board is not None and not isinstance(board,dict)) or not isinstance(bank,list) or any(
            not isinstance(item,dict) for item in bank):
        raise ValueError('board')
    if ui.get('kit') is not None and not isinstance(ui['kit'],dict):
        raise ValueError('kit')
    if len(json.dumps(ui,ensure_ascii=False,allow_nan=False))>4000000:
        raise ValueError('large')


def validate_record110(record):
    if not isinstance(record,dict) or not all(isinstance(record.get(k),dict)
                                             for k in ('state','assets','boards')) or 'decision' not in record:
        raise ValueError('project')
    state=record['state']
    if not all(isinstance(state.get(k),str) for k in ('title','url')):
        raise ValueError('identity')
    groups=state.get('groups')
    if not isinstance(groups,list) or not groups or any(not isinstance(group,list) for group in groups):
        raise ValueError('groups')
    if any(not isinstance(row,(list,tuple)) or len(row)!=6 for row in record['boards'].values()):
        raise ValueError('boards')


def validate_pair110(summary,ui,record):
    validate_summary107(summary,ui)
    if summary['title']!=record['state']['title'] or summary.get('url',record['state']['url'])!=record['state']['url']:
        raise ValueError('identity')


def inspect110(records):
    if not records or len(records)!=3 or any(not isinstance(blob,bytes) or
            not 0<len(blob)<=LIMIT+1048576 for blob in records):
        raise ValueError("invalid snapshot")
    summary,ui,assets=map(decode,records)
    validate(ui)
    validate_summary107(summary,ui)
    validate_record110(assets)
    validate_pair110(summary,ui,assets)
    # Exercise the same material/board reconstruction as open without publishing tokens.
    hydrate(SimpleNamespace(state={'id':0}),assets,ui)
    digest=sha256()
    for blob in records:
        digest.update(len(blob).to_bytes(4,"big"))
        digest.update(blob)
    return dict(title=summary["title"][:160],done=ui["verified"],pos=ui["pos"],
                seq=ui["seq"],digest=digest.hexdigest())


def write_archive110(path,records):
    """Publish the complete, flushed file exclusively on the selected volume."""
    path=Path(path)
    if os.path.lexists(path):
        raise FileExistsError
    temp=tempfile.NamedTemporaryFile(dir=path.parent,prefix='.flbackup-',delete=False)
    published=False
    try:
        with temp:
            temp.write(b"FLBACK01")
            for blob in records:
                temp.write(len(blob).to_bytes(4,"big"))
                temp.write(blob)
            temp.flush()
            os.fsync(temp.fileno())
        if os.name=='nt':
            os.rename(temp.name,path)  # Windows refuses an existing destination.
            published=True
        else:
            os.link(temp.name,path)
    finally:
        if not published:
            Path(temp.name).unlink(missing_ok=True)


def insert_copy110(db,seq,records):
    key=secrets.token_hex(16)
    db.execute("INSERT INTO projects VALUES(?,?,?,?,?,?)",(key,time.time_ns(),seq,*records))
    return key


class Projects:
    def __init__(self,path=None):
        self.path=path
        self.lock=threading.RLock()
        self.current=None
        self.last_seq=None

    def connect(self):
        path=self.path or local_path()
        path.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(path,timeout=6)
        db.execute('CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY,stamp INTEGER,seq INTEGER,summary BLOB,ui BLOB,assets BLOB)')
        # The large protected source assets never change on updates. Retain only
        # the two encrypted progress fields and the matching sequence numbers.
        db.execute('''CREATE TABLE IF NOT EXISTS previous110 (
            id TEXT PRIMARY KEY, seq INTEGER, successor INTEGER, summary BLOB, ui BLOB)''')
        return db

    def preference64(self, name, value=None):
        import re
        if not re.fullmatch('fold|star:[a-f0-9]{32}|look66:(dark|motion|jade|violet|manual3d|staychat|sheet70|large101|list101|homefold101)',name):
            raise ValueError
        with self.lock,closing(self.connect()) as db,db:
            db.execute('CREATE TABLE IF NOT EXISTS preferences (name TEXT PRIMARY KEY, value INTEGER)')
            if isinstance(value,bool):
                db.execute('INSERT OR REPLACE INTO preferences VALUES (?,?)',(name,int(value)))
            return bool((db.execute('SELECT value FROM preferences WHERE name=?',(name,)).fetchone() or [0])[0])

    def backup103(self, key, path):
        # Only copy the three already protected fields. Never export credentials or preferences.
        with self.lock, closing(self.connect()) as db:
            row=db.execute("SELECT summary,ui,assets FROM projects WHERE id=?", (key,)).fetchone()
        inspect110(row)
        write_archive110(path,row)

    def restore103(self, path, *, preview=False, expected=None):
        records=[]
        with Path(path).open("rb") as stream:
            if stream.read(8)!=b"FLBACK01":
                raise ValueError("format")
            for _ in range(3):
                size=int.from_bytes(stream.read(4),"big")
                if not 0<size<=LIMIT+1048576:
                    raise ValueError("size")
                blob=stream.read(size)
                if len(blob)!=size:
                    raise ValueError("incomplete")
                records.append(blob)
            if stream.read(1):
                raise ValueError("extra data")
        info=inspect110(records)
        if preview:return info
        if expected is not None and info['digest']!=expected:
            raise ValueError("changed backup")
        with self.lock, closing(self.connect()) as db, db:
            return insert_copy110(db,info['seq'],records)

    def previous110(self,key,*,preview=False,expected=None):
        if not preview and not expected:raise ValueError('confirmation required')
        with self.lock,closing(self.connect()) as db,db:
            if not preview:db.execute('BEGIN IMMEDIATE')
            row=db.execute('''SELECT r.seq,r.successor,r.summary,r.ui,p.assets FROM previous110 r
                              JOIN projects p ON p.id=r.id AND p.seq=r.successor WHERE p.id=?''',(key,)).fetchone()
            if not row:raise ValueError('missing')
            seq,successor,*records=row
            info=inspect110(records)
            if seq!=info['seq'] or seq>=successor:raise ValueError('sequence')
            # Bind native confirmation to the exact source row and revision.
            token=sha256(f"{key}/{successor}/{info['digest']}".encode()).hexdigest()
            if preview:return dict(info,digest=token)
            if expected!=token:raise ValueError('changed revision')
            return insert_copy110(db,seq,records)

    def listing(self):
        with self.lock,closing(self.connect()) as db:
            rows=[]
            db.execute('CREATE TABLE IF NOT EXISTS preferences (name TEXT PRIMARY KEY, value INTEGER)')
            stars={row[0] for row in db.execute("SELECT name FROM preferences WHERE value=1")}
            for key,stamp,meta,available in db.execute('''SELECT p.id,p.stamp,p.summary,r.id IS NOT NULL
                    FROM projects p LEFT JOIN previous110 r ON r.id=p.id AND r.successor=p.seq
                    ORDER BY p.stamp DESC'''):
                try:
                    summary=decode(meta)
                    validate_summary107(summary)
                    rows.append(dict(summary,key=key,star='star:'+key in stars,date=time.strftime('%m-%d %H:%M',time.localtime(stamp/1e9))))
                except Exception:rows.append(dict(key=key,title='项目摘要无法读取，进度未知',unreadable=True,date='',pos=0,verified=0))
                rows[-1]['previous110']=bool(available)
            return rows

    def save(self,bridge,number,key,ui):
        with self.lock:
            state=bridge.state
            if state['busy'] or not state.get('groups') or state['id']!=number:raise ValueError('stale')
            if not isinstance(ui,dict):raise ValueError('step')
            ui=dict(ui,kit=state.get('kit'))
            validate(ui)
            variant=(ui.get('cart') or {}).get('variant40')
            meta=encode(dict(title=state['title'],cover=state.get('cover',''),url=state['url'],pos=ui['pos'],verified=ui['verified'],
                             hasBoard=bool(state.get('hasBoard')),hasEvidence=bool(((ui.get('cart') or {}).get('material46') or {}).get('evidence')),variant=variant if variant in ('M412','F421') else ''))
            small=encode(ui)
            stamp=time.time_ns()
            with closing(self.connect()) as db,db:
                if not key:
                    key=secrets.token_hex(16)
                    record=capture(bridge)
                    validate_record110(record)
                    assets=encode(record)
                    if bridge.state is not state:raise ValueError('changed')
                    db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?)',(key,stamp,ui['seq'],meta,small,assets))
                else:
                    if self.current!=(key,number):raise ValueError('wrong')
                    # A faster editor in another process may have superseded this
                    # snapshot. A merely larger incoming sequence must not win.
                    if self.last_seq is None or ui['seq']<=self.last_seq:raise ValueError('stale')
                    if bridge.state is not state:raise ValueError('changed')
                    cur=db.execute('''INSERT OR REPLACE INTO previous110(id,seq,successor,summary,ui)
                                      SELECT id,seq,?,summary,ui FROM projects WHERE id=? AND seq=?''',
                                   (ui['seq'],key,self.last_seq))
                    if cur.rowcount!=1:raise ValueError('concurrent')
                    cur=db.execute('UPDATE projects SET stamp=?,seq=?,summary=?,ui=? WHERE id=? AND seq=?',
                                   (stamp,ui['seq'],meta,small,key,self.last_seq))
                    if cur.rowcount!=1:raise ValueError('concurrent')
            self.current=(key,number)
            self.last_seq=ui['seq']
            return key

    def open(self,bridge,key,*,prepare=None):
        with self.lock,closing(self.connect()) as db:
            original=bridge.state
            if original.get('busy'):raise ValueError('busy')
            row=db.execute('SELECT seq,summary,ui,assets FROM projects WHERE id=?',(key,)).fetchone()
            if not row:raise ValueError('missing')
            seq,meta,small,assets=row
            ui=decode(small)
            validate(ui)
            if seq!=ui['seq']:raise ValueError('sequence')
            record=decode(assets)
            validate_record110(record)
            try:
                validate_pair110(decode(meta),ui,record)
                repair=False
            except Exception:
                # Permit inspection of readable content. The source row is read-only.
                repair=True
            pending=SimpleNamespace(state=original)
            result=hydrate(pending,record,ui)
            if prepare:prepare(pending,result)
            if bridge.state is not original or original.get('busy'):
                raise ValueError('changed')
            if not repair:
                cur=db.execute('UPDATE projects SET stamp=? WHERE id=? AND seq=?',(time.time_ns(),key,seq))
                if cur.rowcount!=1:raise ValueError('concurrent')
                db.commit()
            else:
                result['repair110']=True
            # Nothing above may publish a half-loaded project or new board tokens.
            if bridge.state is not original:raise ValueError('changed')
            vars(bridge).update(vars(pending))
            self.current=None if repair else (key,result['data']['id'])
            self.last_seq=None if repair else seq
            return result
