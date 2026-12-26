"""Local evidence cache. Keys include both the part number and distributor code."""
import html
import json
import re
import sqlite3
import time
from pathlib import Path
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from . import manual_lookup as manuals
from . import products

ROOT=Path(__file__).resolve().parents[2]/'dist'/'Knowledge'
LINK=re.compile(r'https://datasheet\.lcsc\.com/datasheet/pdf/[a-fA-F0-9]{32}\.pdf')


def codes(lib,tag,info):
    rows=(getattr(lib,'board_rows',{}) or {}).get(tag,[])
    result={}
    for model in dict.fromkeys(info.get('parts',{}).values()):
        matches={r[4] for r in rows if len(r)>6 and (r[1] or r[0]).strip()==model and re.fullmatch(r'C[1-9]\d{1,9}',r[4] or '')}
        result[model]=next(iter(matches)) if len(matches)==1 else ''
    return result


def distributor(model,code):
    page=products.fetch(products.url(code)).decode('utf8','replace')
    title=re.search('<title>([^<]+)</title>',page,re.I)
    if not title or html.unescape(title[1]).split(' | ')[0].strip().upper()!=model.upper():
        return dict(status='商品型号不完全一致')
    found=re.search(r'"DigitalDocument"\s*,\s*"name"\s*:\s*"Datasheet"\s*,\s*"url"\s*:\s*"([^"]+)"',page)
    if not found or not LINK.fullmatch(found[1].removesuffix('?productCode='+code)):return dict(status='没有可核对的商城手册')
    entry=manuals.read(model,target=(found[1],model))
    entry['source']='立创商城 · '+code
    entry['status']=entry['status'].replace('官网文件','商城文件')
    return entry


def connect():
    ROOT.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/'manuals.sqlite',timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS evidence(model TEXT,code TEXT,stamp INTEGER,doc TEXT,PRIMARY KEY(model,code))')
    return db


MAX_ROWS=512
MAX_BYTES=2*1024*1024


def prune(db):
    size=0
    for i,(rowid,n) in enumerate(db.execute('SELECT rowid,length(CAST(doc AS BLOB)) FROM evidence ORDER BY stamp DESC,rowid DESC').fetchall()):
        size+=n
        if i>=MAX_ROWS or size>MAX_BYTES:
            db.execute('DELETE FROM evidence WHERE rowid=?',(rowid,))


def stats(clear=False):
    if not (ROOT/'manuals.sqlite').exists():return dict(count=0,kb=0)
    with closing(connect()) as db:
        if clear:
            with db:db.execute('DELETE FROM evidence')
            db.execute('VACUUM')
        n=db.execute('SELECT count(*) FROM evidence').fetchone()[0]
    return dict(count=n,kb=(ROOT/'manuals.sqlite').stat().st_size//1024)


def lookup(pair,offline=False,refresh=False):
    model,code=pair
    with closing(connect()) as db:
        row=db.execute('SELECT stamp,doc FROM evidence WHERE model=? AND code=?',pair).fetchone()
    if row and (not refresh or offline):
        return dict(json.loads(row[1]),cached=True,stamp=row[0])
    if offline:return dict(status='本地未收录')
    item=manuals.read(model)
    if item.get('snippets'):item['source']='厂商官网'
    elif code:
        try:
            extra=distributor(model,code)
            if extra.get('snippets') or not item.get('url'):item=extra
            else:item['status']+='；商城 '+extra['status']
        except Exception:item['status']+='；商城未取得'
    if item.get('snippets'):
        stamp=int(time.time())
        with closing(connect()) as db,db:
            db.execute('INSERT OR REPLACE INTO evidence VALUES(?,?,?,?)',(*pair,stamp,json.dumps(item,ensure_ascii=False)))
            prune(db)
        return dict(item,cached=False,stamp=stamp)
    if row:return dict(json.loads(row[1]),cached=True,stamp=row[0],stale=True)
    return item


def scan(info,mapping,offline=False,refresh=False):
    if refresh:manuals.pages.cache_clear()
    from .priorities import category
    groups={}
    for m,c in mapping.items():
        refs=[r for r,v in info['parts'].items() if m==v]
        rank,reason=category(m,refs)
        groups.setdefault(rank,[]).append((m,c,refs,reason))
    docs=[]
    budget=60
    with ThreadPoolExecutor(4) as pool:
        for rank in sorted(groups):
            work=[]
            for m,c,refs,reason in groups[rank]:
                local=offline or rank==2 or budget<=0
                if not local:budget-=1
                work.append((m,refs,reason,pool.submit(lookup,(m,c),local,refresh and not local)))
            for m,refs,reason,f in work:
                docs.append(dict(model=m,refs=refs,priority=rank,reason=reason,**f.result()))
    return docs
