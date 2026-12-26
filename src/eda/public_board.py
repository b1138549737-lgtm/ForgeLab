"""Only open an unambiguous public project in a fresh, empty CLI session."""
import re
from urllib.parse import urlsplit
from . import live
from src.agent_lab.reader import cleaned

LINKS="""[...document.querySelectorAll('[class*="pcb-opera"] a[href],[class*="sch-opera"] a[href]')]
.filter(a=>a.getClientRects().length&&a.innerText.includes('在编辑器中打开'))
.map(a=>[a.closest('[class*="pcb-opera"]')?'pcb':'sch',a.href])"""


def resolve(entries,multiple=False):
    boards=set()
    projects=set()
    for kind,href in entries:
        u=urlsplit(href)
        ids=re.fullmatch(r'id=([0-9a-f]{32}),tab=\*([0-9a-f]{16}(?:[0-9a-f]{16})?)',u.fragment)
        if not ids or (u.scheme,u.netloc,u.path)!=('https','pro.lceda.cn','/editor'):
            raise ValueError('editor')
        projects.add(ids[1])
        if kind=='pcb':
            boards.add(ids[2])
    if len(projects)!=1 or not boards or (not multiple and len(boards)!=1):
        raise ValueError('ambiguous')
    return next(iter(projects)),boards if multiple else next(iter(boards))


def acquire(entries,title,geometry,multiple=False):
    project,pcb=resolve(entries,multiple)
    opened=live.call('open','--headless','true')
    if opened.get('headless') is not True or opened.get('path'):
        raise ValueError('not isolated')
    sid=str(opened['sessionId'])
    try:
        ok=live.invoke(sid,"const id='"+project+"';"+"""
          const current=await eda.dmt_Project.getCurrentProjectInfo();
          if(current?.uuid)return false;
          return await eda.dmt_Project.openProject(id) && await eda.dmt_Project.waitForReady(id,30000);
        """)
        if not ok:
            raise ValueError('access')
        if multiple:
            from .multiple import collect,TREE,validate
            public=live.invoke(sid,TREE)
            ids={x['uuid'] for x in validate(public,project,pcb,title)}
            visible=matching_editor(project,ids,title)
            if visible:
                visible_sid,target=visible
                try:
                    return collect(visible_sid,target['project'],pcb,title,geometry)
                finally:
                    try:
                        if live.identify(visible_sid)['project']==target['project']:
                            import json
                            live.invoke(visible_sid,'return await eda.dmt_EditorControl.activateDocument('+json.dumps(target['tab'])+')')
                    except Exception:
                        pass
            return collect(sid,project,pcb,title,geometry)
        choice=live.single_board(sid)
        if not choice or (choice['project'],choice['uuid'])!=(project,pcb):
            raise ValueError('board')
        if not choice.get('title') or choice['title'] not in title:
            raise ValueError('title')
        if not live.single_board(sid,choice):
            raise ValueError('tab')
        target=live.identify(sid)
        if (target['project'],target['uuid'])!=(project,pcb):
            raise ValueError('changed')
        summary,files=live.capture(sid,target)
        pts=live.lookup(summary['bom'],live.placement(summary['positions']))
        if not pts:
            raise ValueError('positions')
        model=geometry(sid,target,files,pts)
        return summary,files,pts,model
    finally:
        live.call('session','close','--session',sid,'--destroy','true')


def bom_rows(summary):
    hdr,*body=summary['bom']
    rows=[]
    for cells in body:
        record=dict(zip(hdr,cells))
        def field(*names):
            return next((cleaned(record[n]) for n in names if record.get(n)), '')
        count=field('Quantity','数量')
        refs=field('Designator','位号')
        if not count.isdigit() or not refs:
            raise ValueError('columns')
        rows.append([field('Comment','名称'),field('Manufacturer Part','型号'),field('Value','规格'),
                     field('Footprint','封装'),field('Supplier Part','供应商编号'),count,refs,'工程导出'])
    return rows

def attach(lib,summary,pts):
    rows=bom_rows(summary)
    board=summary['target']['board']
    bad=[p['ref'] for p in pts if p['bom']=='物料行无法唯一定位，请人工复核']
    reverse=sorted({r.upper() for row in rows for r in re.split(r'[,，;；\s、]+',row[6]) if r}
                   -{p['ref'].upper() for p in pts})
    layers='、'.join(x for _,group in summary['layers'] for x in group)
    label=f'{board} · EDA 实际导出 BOM {len(rows)} 组 {sum(int(row[5]) for row in rows)} 件，坐标 {len(pts)} 项。Gerber 层名：{layers}。未验证制造参数。'
    gap=('坐标无唯一物料行：'+'、'.join(bad) if bad else '')+(' BOM 无坐标：'+'、'.join(reverse) if reverse else '')
    if gap:
        gap+='。须向作者核实，不推定漏件或留空。'
    # Preserve conditional author notes separately from the exported quantities.
    refs={r for row in rows for r in re.split(r'[,，;；\s、]+',row[6]) if r}
    lib.conditions=[]
    for key,block in list(lib.blocks.items()):
        if not key.startswith('P'):
            continue
        for line in block.splitlines():
            match=re.search(r'(?:若出现|如果出现|当出现|若遇到|如果遇到).{2,320}',line)
            if not match:
                continue
            text=match[0].split('。')[0]
            hits=sorted(refs.intersection(re.findall(r'(?<![A-Za-z0-9])[A-Z]{1,6}\d+\b',text)))
            if not hits or not re.search(r'改为|换成|替换|改成|并多',text):
                continue
            lib.conditions.append(dict(refs=hits,context=text,source=key))
    if lib.conditions:
        lib.add('E',['条件性排障，不能作为默认采购依据：'+v['context'] for v in lib.conditions])
    lib.gaps[:]=[x for x in lib.gaps if x.get('source')!='尚无可用表格']
    lib.board_tasks[:]=[x for x in lib.board_tasks if x.get('source')!='缺制板依据']
    lib.inventory[:]=[x for x in lib.inventory if not x.startswith('原页设计入口')]
    lib.inventory.insert(0,label)
    for k in list(lib.blocks):
        if k.startswith('D'):
            lib.blocks[k]='\n'.join(s for s in lib.blocks[k].splitlines() if not s.startswith('原页设计入口'))
            if not lib.blocks[k]:
                lib.blocks[k]=label
    for card in lib.gaps:
        if card.get('design'):
            card['text']=label
    if gap:
        lib.gaps.append(dict(name='核实 BOM 与坐标差异',text=gap,source='工程直读',hold=True))
    lib.boms.insert(0,dict(name=board+' · 专业版 BOM',text=label+gap,bom=rows,source='工程直读'))
    lib.board_tasks.insert(0,dict(name='核对已导出的 Gerber',text=label,source='工程直读',hold=True))
    lib.add('E',[label,gap,'名称 | 型号 | 规格 | 封装 | 料号 | 数量 | 位号']+
            [' | '.join(r[:7]) for r in rows[:120]])
    lib.partial |= len(rows)>120
    return label,gap


def matching_editor(project,anchors,title):
    # Local saves may change the project UUID. Require all PCB IDs and the exact public title.
    from .multiple import TREE,validate
    try:
        sessions=live.sessions()
    except Exception:
        return None
    matches=[]
    for row in sessions:
        sid=row['id']
        try:
            target=live.identify(sid)
            if target['uuid'] not in anchors:continue
            tree=live.invoke(sid,TREE)
            items=validate(tree,target['project'],anchors,title)
            if tree['title']!=target['title'] or tree['title']!=title.split(' - 立创开源硬件平台')[0].strip():continue
            if target['project']!=project and (len(anchors)<2 or len(items)!=len(anchors)):continue
            matches.append((sid,target))
        except Exception:
            continue
    return matches[0] if len(matches)==1 else None

def read_opened(entries,title,geometry):
    """Explicit user action only. Never launch EDA or open a cloud project."""
    import json
    from .multiple import collect
    project,anchors=resolve(entries,True)
    match=matching_editor(project,anchors,title)
    if not match:
        raise ValueError('no matching editor')
    sid,target=match
    try:
        return collect(sid,target['project'],anchors,title,geometry)
    finally:
        try:
            if live.identify(sid)['project']==target['project']:
                live.invoke(sid,'return await eda.dmt_EditorControl.activateDocument('+json.dumps(target['tab'])+')')
        except (OSError,ValueError):
            pass
