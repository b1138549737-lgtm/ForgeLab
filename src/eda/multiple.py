"""Read only the verified project, rechecking the selected document for every export."""
import base64
from zipfile import BadZipFile
import json
import re
from . import live
from src.ui.board_files import inspect_zip

TREE="""
const p=await eda.dmt_Project.getCurrentProjectInfo()
return {project:p.uuid,title:p.friendlyName||p.name,
 items:(await eda.dmt_Pcb.getAllPcbsInfo()).map(x=>({uuid:x.uuid,name:x.name||x.title}))}
"""
SELECT="""
const p=await eda.dmt_Project.getCurrentProjectInfo()
if(p.uuid!==item.project)return false
const tab=await eda.dmt_EditorControl.openDocument(item.uuid)
if(!tab)return 'open-failed'
const editor=eda.dmt_EditorControl
let ready=await editor.waitForDocumentReady(tab,30000)
const current=await eda.dmt_SelectControl.getCurrentDocumentInfo()
if(current?.uuid!==item.uuid){
 await editor.activateDocument(tab)
 ready=await editor.waitForDocumentReady(tab,15000)
}
return ready||'not-ready'
"""


def validate(tree,project,anchors,title):
    items=tree['items']
    if tree['project']!=project or not tree['title'] or tree['title'] not in title:
        raise ValueError('project')
    ids={x['uuid'] for x in items}
    if not 1<=len(items)<=10 or len(ids)!=len(items) or not anchors or not anchors<=ids:
        raise ValueError('inventory')
    if not all(re.fullmatch('[a-f0-9]{16}(?:[a-f0-9]{16})?',u) for u in ids):
        raise ValueError('uuid')
    return sorted(items,key=lambda i:(i['uuid'] not in anchors,i['name'],i['uuid']))


def layer_check(blob):
    try:
        groups=inspect_zip('Gerber.zip',blob)
        if any({'顶铜','底铜','板框','钻孔'}<=set(tags) for _,tags in groups):
            return groups
    except (ValueError,OSError,RuntimeError, BadZipFile):
        pass
    return []


def capture_one(sid,project,item,geometry):
    params=dict(project=project,uuid=item['uuid'])
    tab=live.invoke(sid,'const item='+json.dumps(params)+';'+SELECT)
    if tab is not True:raise ValueError('open-failed' if tab=='open-failed' else 'not-ready')
    target=live.identify(sid)
    if any(target[k]!=v for k,v in params.items()) or target['board']!=item['name']:
        raise ValueError('wrong-tab')
    script='const allowPartial=true;'+live.EXPORT
    code=live.INFO+'const target='+json.dumps(target)+';'+script
    values=live.invoke(sid,code)
    if live.identify(sid)!=target:
        raise ValueError('changed')
    issue=values.pop("issue","")
    files={k:base64.b64decode(v,validate=True) for k,v in values.items()}
    layers=layer_check(files['gerber']) if 'gerber' in files else []
    if not layers and issue!='account' and live.identify(sid)==target:
        try:
            retry=live.invoke(sid,code)
            if live.identify(sid)!=target:raise ValueError('changed')
            if retry.get('gerber'):
                candidate=base64.b64decode(retry['gerber'],validate=True)
                layers=layer_check(candidate)
                if layers:files['gerber']=candidate
        except (ValueError,OSError):
            if live.identify(sid)!=target:raise
    if not layers:
        files.pop('gerber',None)
    bom=live.table(files.get('bom',b''))
    pos=live.table(files.get('positions',b''))
    pts=live.lookup(bom,live.placement(pos))
    if live.identify(sid)!=target:raise ValueError('changed')
    summary=dict(issue='' if layers else issue or 'layers',target=target,layers=layers,bom=bom,positions=pos)
    if not files:
        raise ValueError('empty')
    model=geometry(sid,target,files,pts) if pts and len(bom)>1 else None
    if model:
        from . import fit
        try:
            fit.attach(model,fit.capture(sid,target))
        except Exception:
            try:model['fit']=fit.analyze(model,{})
            except Exception:model['fit']=[]
    return summary,files,pts,model


def collect(sid,project,anchors,title,geometry,expected=None):
    tree=live.invoke(sid,TREE)
    items=validate(tree,project,anchors,title)
    if expected is not None and items!=expected:
        raise ValueError('inventory changed')
    results=[]
    for i,item in enumerate(items,1):
        tag=f'B{i:02}'
        try:
            summary,files,pts,model=capture_one(sid,project,item,geometry)
            results.append((tag,item,summary,files,pts,model))
        except Exception:
            results.append((tag,item,None,{},[],None))
    return results


def integrate(lib, results):
    import copy
    import secrets
    from .public_board import attach
    from src.agent_lab.reader import cleaned
    lib.board_index=[]
    lib.board_rows={}
    lib.purchase_nets={}
    lib.schematic_nets={}
    lib.relay_pads={}
    lib.partial_bom_rows={}
    bundles={}
    for tag,item,summary,files,points,model in results:
        name=cleaned(item['name'])[:90] or '未命名'
        key=tag+' '+name
        entry=dict(tag=tag,name=name,files=list(files),geometry=bool(model),positions=len(points),groups=0)
        if model:entry['fit']=model.get('fit',[])
        lib.board_index.append(entry)
        if not summary:
            entry['label']=key+' · 导出失败，手动选板复核'
            lib.gaps.append(dict(name=entry['label'],text='本板未取得制造文件',source='工程直读',hold=True))
            continue
        if 'gerber' not in files or len(summary['bom'])<2 or not points:
            if 'bom' in files and len(summary['bom'])>1:
                from .public_board import bom_rows
                try:
                    lib.partial_bom_rows[tag]=bom_rows(summary)
                except ValueError:
                    pass
            gap={'account':'专业版未返回用户信息。请确认桌面端登录状态，保持打开后重新读取项目。','layers':'未取得可识别的同目录顶铜、底铜、板框和钻孔。请在专业版检查导出文件。','export':'制板文件导出失败，请在专业版重新导出。'}.get(summary.get('issue'),'部分导出，不能推断空板或免采购。')
            if 'gerber' not in files:gap='缺少 Gerber。'+gap
            label=key+' · 取得 '+', '.join(files)+'。'+gap
            lib.gaps.append(dict(name=key+' 核实缺项',text=label,source='工程直读',hold=True))
        else:
            local=copy.copy(lib)
            local.blocks=dict(lib.blocks)
            local.gaps=[];local.inventory=[];local.boms=[];local.board_tasks=[]
            source=dict(summary,target=dict(summary['target'],board=key))
            try:
                label,gap=attach(local,source,points)
            except ValueError:
                label=key+' · 表头或数量未识别'
                gap='需核对原始文件'
            else:
                lib.partial |= local.partial
                for k,v in local.blocks.items():
                    if k not in lib.blocks:
                        lib.blocks[k]=tag+' '+name+'\n'+v
                lib.boms.extend(local.boms)
                for card in local.gaps+local.board_tasks:
                    card['name']=key+' · '+card['name']
                lib.gaps.extend(local.gaps)
                lib.board_tasks.extend(local.board_tasks)
                for cond in local.conditions:
                    lib.conditions=getattr(lib,'conditions',[])
                    lib.conditions.append(dict(cond,source=tag+' '+cond['source']))
                rows=local.boms[0]['bom']
                lib.board_rows[tag]=rows
                entry.update(groups=len(rows),quantity=sum(int(r[5]) for r in rows),
                             samples='、'.join(dict.fromkeys((r[1] or r[0])[:32] for r in sorted(rows,key=lambda x:x[6].startswith(('R','C')))))[:400])
        if model:
            from src.agent_lab.evidence_levels import snapshot
            lib.schematic_nets[tag]=model.get("netEvidence",{})
            lib.relay_pads[tag]=snapshot(model)
            lib.purchase_nets[tag]={x['ref']:x['netNames'] for x in model.get('points',[]) if x.get('ref') and x.get('netNames')}
        if model and model.get('outlineWarning'):
            gap+=' '+model['outlineWarning']
        entry.update(label=label,gap=gap)
        bundles[tag]=(secrets.token_hex(12),files,points,model,summary,label,gap)
    for row in lib.board_index:
        if not row['groups']:
            continue
        matches=[other for other in lib.board_index if other['tag']!=row['tag'] and
                 other['groups'] and bundles[other['tag']][1]['bom']==bundles[row['tag']][1]['bom']]
        if matches:
            row['same']=[x['tag'] for x in matches]
            row['gap']+=' 与 '+','.join(x['tag'] for x in matches)+' 的 BOM 字节一致，不代表布局或版本相同。'
    if not bundles:
        raise ValueError('no exports')
    if all(e['groups'] for e in lib.board_index):
        lib.gaps[:]=[x for x in lib.gaps if x.get('source')!='尚无可用表格']
        lib.board_tasks[:]=[x for x in lib.board_tasks if x.get('source')!='缺制板依据']
    lib.inventory[:]=[e['label'] for e in lib.board_index]+[x for x in lib.inventory if not x.startswith('原页设计入口')]
    for k,v in list(lib.blocks.items()):
        if k.startswith('D'):
            lib.blocks[k]='\n'.join(s for s in v.splitlines() if not s.startswith('原页设计入口')) or '设计入口已核对工程树'
    for card in lib.gaps:
        if card.get('design'):
            card['text']='逐板核对用途和数量。不同版本、结构板和测试板不一定都要打样。'
    lib.selection_notes=[line[:260] for k,v in lib.blocks.items() if k.startswith('P')
                         for line in v.splitlines() if re.search(r'废板|不用管|无需打样|不用打样|作废|不再使用|只打|仅打|废弃',line)][:6]
    for e in lib.board_index:
        lib.blocks['M'+e['tag'][1:]]=e['label']+' 器件样本：'+e.get('samples','无')+' '+e.get('gap','')
    return bundles


def conflicts(text,boards):
    """Reject negative comparisons contradicted by byte-identical board BOMs."""
    ids=set(re.findall(r'B\d{2}',text))
    if not re.search(r'(?i)BOM.{0,10}(不同|不一致|各异|有差异)|不同.{0,5}BOM',text):
        return False
    return any(e['tag'] in ids and ids.intersection(e.get('same',[])) for e in boards)


def screen(result,lib):
    boards=getattr(lib,'board_index',[])
    if len(boards)<2:
        return
    def keep(s):
        return not conflicts(s,boards) and not re.search(r'(?:文件含|提供了|交付物包含).{0,40}3D模型',s,re.I)
    result['evidence']=[f for f in result['evidence'] if keep(f['task'])]
    result['missing']=[m for m in result['missing'] if keep(m)]
    for source,key in [(result,'board_review')]+[(p,'roles') for p in result['passes']]:
        source[key]=[r for r in source.get(key,[]) if keep(r['role'])]
