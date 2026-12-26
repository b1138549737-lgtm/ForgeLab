"""Read local board evidence without opening an editor or executing project code."""
import json
import re
from pathlib import Path
from collections import Counter
from src.intake.bom_file import _archive,decode_file,read_local_bytes
from src.web_intake.bom import designators
from src.help.summary import redact

REF=re.compile(r'[A-Z]{1,6}[1-9]\d{0,4}')
FAN='https://oshwhub.com/littlejerry/ch32v003-simple-3-way-independen'


def pcb(blob):
    refs={}
    parts={}
    attrs={}
    for line in blob.decode('utf-8-sig').splitlines():
        if not ('COMPONENT' in line or 'ATTR' in line) or len(line)>65536:continue
        try:
            if '||' in line:
                h,p=line.rstrip('|\r \t').split('||',1)
                obj=json.loads(h)
                row=json.loads(p)
                if obj.get('type')=='COMPONENT':parts[obj['id']]=row.get('layerId')
                if obj.get('type')=='ATTR':
                    attrs.setdefault(row['parentId'],{})[row['key']]=row.get('value')
            else:
                row=json.loads(line)
                if row[0]=='ATTR':attrs.setdefault(row[3],{})[row[5]]=row[6]
                if row[0]=='COMPONENT':parts[row[1]]=None
        except (IndexError,KeyError,TypeError,ValueError,AttributeError):continue
    for key,info in attrs.items():
        ref=str(info.get('Designator','')).upper()
        if key not in parts or not REF.fullmatch(ref):continue
        if ref in refs:raise ValueError('PCB 位号重复，请确认只选了一块板。')
        refs[ref]={1:'顶面',2:'底面'}.get(parts[key],'面未知')
    return refs


def load_files(files,meta=None):
    if meta is None:meta={}
    boards=[]
    tables=[]
    sch=0
    def add(name,data):
        nonlocal sch
        ext=Path(name).suffix.lower()
        if ext=='.epru':
            from .project48 import read_stream
            board,details=read_stream(data)
            boards.append(board)
            meta.update(details)
            sch+=details['pages']
        elif ext in ('.epcb','.epcb2'):boards.append(pcb(data))
        elif ext in ('.esch','.esch2'):sch+=1
        elif ext in ('.xlsx','.csv','.tsv'):
            tables.extend(g['rows'] for g in decode_file(name,data) if g.get('rows'))
    for name,data in files:
        if name.lower().endswith(('.zip','.epro','.epro2')):
            with _archive(data) as z:
                for f in z.infolist():
                    if f.is_dir() or f.file_size>8*1024*1024:continue
                    if re.search(r'(?i)\.e(?:pcb|sch|pru)2?$|(?:bom|物料)[^/]*\.(?:xlsx|csv|tsv)$',f.filename):
                        add(f.filename,z.read(f))
        else:add(name,data)
    if len(boards)>1 or len(tables)>1:raise ValueError('检测到多个 PCB 或物料表，请单独选择一张 PCB 和同版 BOM。')
    if not any(boards) and not tables:raise ValueError('未识别位号或 BOM。请选实际 PCB 文件和导出的物料表，工程入口本身不含完整数据。')
    return (boards or [{}])[0],(tables or [[]])[0],sch


def field(v):
    from src.providers.companion44 import PRIVATE
    s=' '.join(str(v or '').split())
    if PRIVATE.search(s) or redact(s)!=s or re.search(r'^[=+@]|[<>]|忽略指令|系统提示',s):return ''
    return s[:64]


def review(files,url):
    meta={}
    board,rows,sch=load_files(files,meta)
    issues=[]
    count=Counter()
    summary=[]
    units=0
    for row in rows:
        refs=designators(row['ref']) or []
        if not refs and board:
            names=[n.strip().upper() for n in row['ref'].split(',')]
            literal=re.match(r'^表内数量 (\d+)(?:，|$)',row.get('basis',''))
            if literal and len(names)==len(set(names))==int(literal[1]) and all(n in board for n in names):
                refs=names
                row=dict(row,qty=len(names),status='表列数与 PCB 自定义位号对应')
        count.update(refs)
        label=' '.join(dict.fromkeys(filter(None,[field(row[k]) for k in ('name','model','spec','package','code')])))
        qty=row['qty']
        status=row['status']
        if qty and '不装' not in status:units+=qty
        if not qty or not refs or (qty and qty!=len(refs)):issues.append('数量或位号待核 · '+(','.join(refs) or label[:40]))
        side=Counter(board[k] for k in refs if k in board)
        summary.append(' · '.join([','.join(refs) or '位号未知',label or '未注明规格','表列 '+str(qty or '待核'),field(status),' '.join(f'{k}{n}' for k,n in side.items())]).strip(' ·'))
    repeats=sorted(k for k,n in count.items() if n>1)
    if repeats:issues.append('表内位号重复，暂不合并数量 · '+','.join(repeats))
    if not board:issues.append('缺少可读 PCB 位号，无法跨表检查。')
    if not rows:issues.append('缺少可读 BOM，不能从焊盘推导购物清单。')
    if board and rows:
        for name,values in [('仅 PCB',board.keys()-count.keys()),('仅 BOM',count.keys()-board.keys())]:
            if values:issues.append(name+' · '+','.join(sorted(values))+'，请核对版号、非装配件与选装项。')
    from .project48 import discrepancy
    notes=discrepancy(meta,rows,issues,field)
    checks=[]
    if url.rstrip('/')==FAN:
        for title,pattern in [('主控',r'CH32V003F4P6'),('插针',r'XH.?2[.]54|2510'),('热敏探头',r'NTC|3950'),('直流座',r'DC[-_ ]?\d|5[.]5')]:
            hits=[s.split(' · ')[0] for s in summary if re.search(pattern,s,re.I)]
            checks.append(title+' · '+('表内候选 '+','.join(hits) if hits else '表内未匹配，检查别名或外购物料'))
        for row in rows:
            part=(str(row.get('model'))+' '+str(row.get('name'))).upper()
            pkg=str(row.get('package') or '').upper()
            if 'CH32V003F4P6' in part:
                label='标称封装族相符，仍核对本体宽度与引脚顺序' if re.search(r'TSSOP[-_ ]?20',pkg) else '未匹配，核对实际封装与引脚排列'
                checks.append('主控封装 · 立创 C5187096 标示 TSSOP-20-175mil。'+label)
            elif 'CH32V003' in part:checks.append('主控与作者 F4P6 全型号未对上，不按同系列直接替换。')
        if meta.get('links') and all(k in meta.get('pins',{}) for k in ('U3','U4','U5','U6','U7','U8')):
            checks.append('先按下方 PCB 网络核对 U3～U5 与 U6～U8 的各脚。不要将 CN1 调试接口当作风扇接口，也不能用网络名推断固件通道顺序。')
        checks.extend(['探头按作者 100K、B3950 两项一起核对。三路全用时逐路清点风扇、探头和线束，别把板端插座算成外设。',
          '2510 和 XH2.54 需核对针数、键位、线序和高度。作者外壳按 2510 预留，换 XH2.54 时核对晃动。',
          '装配前干试插针底座与 R7、R8、R9 的间隙，确认壳体合拢和下载口可达后再固定。',
          '作者报告倒灌风险。暂停同时连接调试器与 DC 电源的操作，请先确认供电隔离方案。',
          '作者说明通道丝印未同步更新。按同版本原理图、固件映射逐路核对，不凭左右位置判断。'])
    head=f'PCB 识别 {len(board)} 个位号 · BOM {len(rows)} 组 / {len(count)} 个位号 · 交集 {len(count.keys()&board.keys())} · 原理图文件 {sch} 份'
    lines=[head,*issues,*summary,*notes]
    return dict(head=head,issues=issues,checks=checks,lines=summary+notes,
                text='\n'.join(lines),units=None if issues else units)
