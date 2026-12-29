"""Read one user-selected visible Pro PCB. Never open, switch or save documents."""
import base64, json, subprocess
from .live import INFO, CHECK
from src.providers import fusion52, board47

def cli(*args, code=None):
    from .live import editor_executable
    exe=editor_executable()
    if not exe: raise ValueError('请先安装并打开嘉立创专业版。')
    p=subprocess.run([exe,*args],input=code.encode() if code else None,
        capture_output=True,timeout=90,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    r=json.loads(p.stdout)
    if p.returncode or not r.get('ok'):raise ValueError('请检查专业版连接、下载工程权限与 PCB 标签。')
    return r['value']

def sessions():
    return [{'id':s['sessionId'],'title':s.get('title') or '专业版'} for s in cli('session','list')
            if s['status']=='alive' and not s.get('headless')]

def invoke(sid,body):
    return cli('invoke','--session',str(sid),'--timeout','75000','--code-file','-',code=INFO+body)

def identify(sid):
    target=invoke(sid,'return await info();')
    if not target:raise ValueError('请双击目标 PCB，看到铜线后重新检测。')
    return target

def capture(sid,target):
    body='const target='+json.dumps(target)+';'+CHECK+"""
    await check();
    const encode=async f=>{
      if(!f?.size||f.size>8388608)throw Error('size');
      const a=new Uint8Array(await f.arrayBuffer());let s='';
      for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));
      return btoa(s);
    };
    const project=await encode(await eda.sys_FileManager.getProjectFile('ForgeLab',undefined,'epro2'));
    await check();
    const bom=await encode(await eda.pcb_ManufactureData.getBomFile('BOM','csv'));
    await check();return [project,bom];
    """
    return tuple(base64.b64decode(v,validate=True) for v in invoke(sid,body))

def link(board,rows):
    """Join only unique BOM references, preserving the supplier's group quantity."""
    from collections import defaultdict
    import re
    from .parts101 import identity
    from src.web_intake.bom import designators
    entries=defaultdict(list)
    groups=[]
    duplicate=board.get('duplicates62',{})
    issues=[f'{ref} 出现 {n} 次，已隔离全部同名位置，不按位号合并或定位。' for ref,n in duplicate.items()]
    lines=[]
    for i,row in enumerate(rows,1):
        refs=designators(row['ref']) or []
        if not refs:
            # Retain repeated literal designators for review. Do not silently
            # collapse "R1,R1" into a valid one-piece purchase.
            names=re.split(r'[,，、;；\s]+',row['ref'].strip().upper())
            if names and all(n in board['parts'] for n in names):
                refs=names
        if duplicate:
            refs=[r for r in refs if r not in duplicate]
        label=' '.join(dict.fromkeys(filter(None,(board47.field(row.get(k)) for k in ('name','model','spec','package','code')))))
        qty=row.get('qty')
        status=board47.field(row.get('status'))
        info=identity(board47.field(row.get('model')),label=label,status=status,note=board47.field(row.get('note')))
        ok=bool(refs and type(qty) is int and qty==len(set(refs))==len(refs)
                and not info['hold101'])
        if not ok:issues.append(f'第 {i} 组装配状态或数量待核')
        detail=' · '.join(filter(None,(status,info['reason101'])))
        desc=f"BOM 第{i}组 · {label or '规格待补'} · 表列 {qty or '待核'} · {detail}".rstrip(' ·')
        groups.append(dict(group=i,label=label or '规格待补',refs=refs,qty=qty,status=status,valid=ok,**info))
        lines.append(desc+' · '+','.join(refs))
        for ref in refs:entries[ref].append((desc,ok))
    parts=board['parts']
    if not parts or not rows:raise ValueError('请确认当前板有器件和可读 BOM。')
    missing=entries.keys()-parts.keys()
    if missing:issues.append('仅 BOM · '+','.join(sorted(missing)))
    for group in groups:
        if any(len(entries[r])>1 for r in group['refs']):
            group.update(valid=False,reason101='BOM 位号重复，请核对同版原表')
        elif missing.intersection(group['refs']):
            group.update(valid=False,reason101='部分位号仅在 BOM 中，先核对板版')
    links=[]
    for ref,d in sorted(parts.items()):
        sch=d.get('sch') or {}
        group=entries.get(ref,[])
        side={1:'顶面',2:'底面'}.get(d['layer'],'板面待核')
        risks=[]
        if len(group)!=1:risks.append('BOM 重复' if group else '表内未找到，核对是否选装')
        elif not group[0][1]:risks.append('核实数量与装配状态')
        if not sch:risks.append('原理图未唯一对应')
        if d.get('conflicts'):risks.append('网络名差异，核对别名和版本')
        if side=='板面待核':risks.append(side)
        if risks:issues.append(ref+' · '+'，'.join(risks))
        page=board47.field(sch.get('page')) or '页名待核'
        model=board47.field(sch.get('model'))
        desc=group[0][0] if len(group)==1 else '物料待核'
        label=f"{ref} · 原理图 {page} {model} · PCB {side} · {desc}"
        if not risks:label+=' · 装配核对板面与方向'
        links.append(dict(ref=ref,label=label,xy=d['xy'],side=side,matched=len(d.get('matched',{})),
                          issue='，'.join(risks),linked=bool(sch and len(group)==1)))
    name=board47.field(board['pcb']) or '当前板'
    head=f"PCB 识别 {len(parts)} 个位号 · BOM {len(rows)} 组 · 原理图与物料关联 {sum(r['linked'] for r in links)} 个 · {name}"
    good=[r['label'] for r in links if not r['issue']]
    if duplicate:head+=' · 另隔离重号 '+str(sum(duplicate.values()))+' 个位置'
    if sum(map(len,good+lines+issues))>17500:
        # Keep one representative per group and board side. Never truncate the local ledger.
        sample={}
        for r in links:
            if r['issue']:continue
            sample.setdefault((entries[r['ref']][0][0],r['side']),r['label'])
        good=['同组同面只列一个装配示例，完整位号见本机清单。',*sample.values()]
    text='\n'.join([head,*issues,*lines,*good])
    if len(text)>50000 or len(links)>1500:raise ValueError('单板摘要过大，请分开补充。')
    return dict(board66=name,duplicates62=duplicate,groups61=groups,head=head,issues=issues,lines=lines,checks=[],units=None,text=text,links57=links)

def evidence(target,project,bom,pins=None,art=None):
    import hashlib
    boards=fusion52.read(project,isolate=True)['boards']
    found=[b for b in boards if b['pcb']==target['board']]
    if len(found)!=1:raise ValueError('工程中不能唯一匹配当前 PCB，请核对名称或改用文件。')
    _,rows,_=board47.load_files([('bom.csv',bom)])
    result=link(found[0],rows)
    from src.providers.choices60 import enrich
    enrich(found[0],result)
    from .pair70 import attach
    attach(boards,found[0],result['links57'])
    if art is not None:art.update(found[0])
    if pins is not None:pins.update({r:d['pins'] for r,d in found[0]['parts'].items()})
    result['fingerprint57']=hashlib.sha256(project+bom).hexdigest()
    return result

def geometry(sid,target,bom,links,pins=None):
    from .interactive import native,capture_pads,convert
    from .live import table,placement
    code='const target='+json.dumps(target)+';'+CHECK+"""
    await check();
    const file=await eda.pcb_ManufactureData.getPickAndPlaceFile('Positions.tsv','csv','mm');
    if(!file?.size||file.size>2097152)throw Error('position');
    const bytes=new Uint8Array(await file.arrayBuffer());
    let s='';for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));
    await check();return btoa(s);
    """
    pos=base64.b64decode(invoke(sid,code),validate=True)
    points=placement(table(pos))
    def run(session,code):
        return cli('invoke','--session',str(session),'--timeout','75000','--code-file','-',code=code)
    files=native(sid,target,run)['files']
    pads=capture_pads(sid,target,run)
    if pins is not None:
        expected={(r,str(n),net) for r,values in pins.items() for n,net in values.items() if net}
        actual={(r,str(n),values[-1]) for r,n,*values in pads if values[-1]}
        if not expected or actual!=expected:raise ValueError('pad networks changed')
    board=convert(files,pads,pos,points,table(bom),target['board'],partial=True)
    sides={'T':'顶面','B':'底面'}
    if {r['ref']:r['side'] for r in links}!={r['ref']:sides[r['side']] for r in points}:
        raise ValueError('side')
    from .options59 import circuit
    view=dict(circuit=circuit(pads,links),border=board['border'],layers=board['layers'],warning=board['outlineWarning'],
              pads={r['ref']:[pad[:8] for pad in r['pads']] for r in board['points']})
    if len(json.dumps(view))>1600000:raise ValueError('large')
    return view


def request(bridge,number,op,key,board_name=None):
    import secrets,time
    def valid():
        return bridge.state.get('id')==number and not bridge.state.get('busy')
    if not valid():return dict(error='请重新打开当前项目。')
    if op=='list':
        choices=sessions()
        bridge._targets57={secrets.token_hex(12):(number,time.monotonic(),s,None) for s in choices}
        return dict(items=[dict(key=k,title=v[2]['title']) for k,v in bridge._targets57.items()])
    record=getattr(bridge,'_targets57',{}).pop(key,None)
    if not record or number!=record[0] or time.monotonic()-record[1]>180:
        return dict(error='窗口选择已过期，请重新检测。')
    _,_,s,t=record
    if op=='identify' and t is None:
        from .design60 import project_info
        try:t=identify(s['id'])
        except ValueError as exc:
            if str(exc)!='请双击目标 PCB，看到铜线后重新检测。':raise
            t=project_info(s['id'])
            if not t or not t.get('boards'):return dict(error='请打开含 PCB 的目标工程。')
            t['design60']=True
        ticket=secrets.token_hex(12)
        bridge._targets57[ticket]=(number,time.monotonic(),s,t)
        if t.get('design60'):return dict(key=ticket,title=t['title'],boards=t['boards'])
        return dict(key=ticket,title=t['title'],board=t['board'])
    if op=='design' and t and t.get('design60') and board_name in t['boards']:
        from .design60 import read,design
        data=design(read(s['id'],t),board_name)
        return data if valid() else dict(error='项目已切换。')
    if op=='read' and t and not t.get('design60') and identify(s['id'])==t and valid():
        project,bom=capture(s['id'],t)
        pins={}
        art={}
        r=evidence(t,project,bom,pins,art)
        if r.get('duplicates62'):
            r['checks'].append('重号位置已隔离，仅对唯一位号显示位置示意。')
        elif len(r['links57'])>300:
            r['checks'].append('大型 PCB 优先保留整表和位号示意，未读取实时铜层。请在专业版对照焊盘。')
        else:
            try:
                r['view59']=geometry(s['id'],t,bom,r['links57'],pins)
            except Exception:
                r['checks'].append('真实板图未对齐或接口不可用，保留位号示意。请检查当前板后重读。')
        if r.get('view59'):
            from .routes72 import collect
            try:
                routes=collect(art,r['view59'])
                if routes:r['view59']['routes72']=routes
            except (ValueError,KeyError,TypeError,IndexError,OverflowError):
                r['checks'].append('网络坐标核对未通过，仅保留板图。')
        if identify(s['id'])!=t:return dict(error='窗口已变化，请重新检测。')
        if valid():
            bridge._routes72=r.get('view59',{}).get('routes72',{})
            bridge._parts70={p['ref']:p for p in r['links57'] if p.get('manual70') or p.get('pair70')}
            bridge._live67=(number,s['id'],t,r.get('fingerprint57'))
            return r
    return dict(error='选定工程或 PCB 已切换，请重新检测。')
