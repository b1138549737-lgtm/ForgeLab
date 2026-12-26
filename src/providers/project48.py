"""Professional project stream: separate PCB, component libraries and schematics."""
import json
import re
from collections import defaultdict,Counter

CATALOG={'0805W8F200JT5E':('20Ω','C17544'),'1206W4F4701T5E':('4.7kΩ','C17936'),
         'CC0805KRX7R9BB104':('100nF','C49678')}


def read_stream(blob):
    pcbs=[]
    pages=[]
    doc=None
    for line in blob.decode('utf-8-sig').splitlines():
        if not line.strip():continue
        head,sep,payload=line.rstrip('|\r \t').partition('||')
        if not sep:raise ValueError('工程记录格式不支持')
        h=json.loads(head)
        t=h['type']
        if t=='DOCHEAD':
            doc=None
            kind=json.loads(payload)['docType']
            if kind in ('PCB','SCH_PAGE'):
                doc=[]
                (pcbs if kind=='PCB' else pages).append(doc)
        elif doc is not None and t in ('COMPONENT','ATTR','PAD_NET'):
            doc.append((t,h.get('id'),json.loads(payload)))
    if len(pcbs)!=1:raise ValueError('需要且只接受一块 PCB，请按版本单独导出。')
    def components(rows):
        attrs=defaultdict(dict)
        parts={}
        for t,k,b in rows:
            if t=='COMPONENT':parts[k]=b
            if t=='ATTR' and b.get('key') in ('Designator','Unique ID','Value'):
                attrs[b['parentId']][b['key']]=b.get('value')
        for k,b in parts.items():
            d={**(b.get('attrs') or {}),**attrs[k]}
            name=str(d.get('Designator') or '').upper()
            if re.fullmatch('[A-Z][A-Z0-9_]{0,31}',name):
                yield k,name,d.get('Unique ID'),d.get('Value'),b.get('layerId')
    sch=defaultdict(list)
    for page in pages:
        for _,name,uid,value,_ in components(page):
            if uid:sch[uid].append((name,value))
    board={}
    links={}
    pins=defaultdict(dict)
    ids={}
    items=list(components(pcbs[0]))
    freq=Counter(row[2] for row in items)
    for k,name,uid,value,layer in items:
        if name in board:raise ValueError('重复 PCB 位号')
        board[name]={1:'顶面',2:'底面'}.get(layer,'未知面')
        ids[k]=name
        if uid and freq[uid]==1 and len(sch[uid])==1:links[name]=sch[uid][0]
    for t,k,b in pcbs[0]:
        if t!='PAD_NET':continue
        _,part,pin,_=json.loads(k)
        if part in ids:pins[ids[part]][pin]=b.get('padNet') or '未标网络'
    return board,dict(links=links,pins=dict(pins),pages=len(pages))


def discrepancy(meta,rows,issues,field):
    links=meta.get('links',{})
    pins=meta.get('pins',{})
    notes=[]
    if links:
        notes.append('按唯一 ID 关联原理图 '+str(len(links))+' 个器件，仅核对属性，不证明网表一致。')
        notes.extend('PCB '+a+' 对应原理图 '+b for a,(b,v) in links.items() if a!=b)
    seen=defaultdict(set)
    for r in rows:
        mpn=field(r['model'])
        spec=field(r['spec'])
        if mpn and spec:seen[mpn].add(spec)
        for ref in r['ref'].upper().split(','):
            ref=ref.strip()
            if ref not in links:continue
            val=field(links[ref][1])
            if val and spec and val!=spec:issues.append(ref+' 原理图值 '+val+'，BOM 标注 '+spec+'，请核实。')
            nets=set(pins.get(ref,{}).values())
            if {'GND','NRST'}<=nets and spec in ('0Ω','0R','0'):
                issues.insert(0,ref+' 跨接 NRST 与 GND，标称 0Ω。暂缓装配，向作者确认此位是否应留空。')
        if mpn in CATALOG and spec and spec!=CATALOG[mpn][0]:
            value,code=CATALOG[mpn]
            issues.append(field(r['ref'])+' 标 '+spec+'，'+mpn+' 对应 '+value+'（立创 '+code+'），不要按该料号采购。')
    for name,values in seen.items():
        if len(values)>1:issues.append(name+' 被多种规格共用，核对后再合并。')
    for ref,nets in pins.items():
        if re.match(r'^(U|CN|DC|J|RESET)',ref) and len(nets)<=24:
            notes.append('PCB 网络 '+ref+' · '+' '.join(field(k)+'='+field(v) for k,v in nets.items()))
    return notes
