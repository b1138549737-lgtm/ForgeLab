"""Read-only project selection when no PCB tab is active. No generated BOM."""
import base64
import re
from .bridge57 import invoke, json, fusion52, board47

def project_info(sid):
    return invoke(sid,"""
    const p=await eda.dmt_Project.getCurrentProjectInfo();
    if(!p?.uuid)return null;
    const boards=await eda.dmt_Pcb.getAllPcbsInfo();
    return {project:p.uuid,title:p.friendlyName||p.name,boards:boards.map(x=>x.name||x.title)};
    """)


def read(sid,target):
    body="const expected="+json.dumps(target['project'])+";"+"""
    const verify=async()=>{if((await eda.dmt_Project.getCurrentProjectInfo())?.uuid!==expected)throw Error('changed');};
    await verify();
    const f=await eda.sys_FileManager.getProjectFile('ForgeLab',undefined,'epro2');
    if(!f?.size||f.size>8388608)throw Error('size');
    const a=new Uint8Array(await f.arrayBuffer());let s='';
    for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));
    await verify();return btoa(s);
    """
    return base64.b64decode(invoke(sid,body),validate=True)


def design(blob,board_name):
    from src.providers.choices60 import enrich
    import hashlib
    found=[b for b in fusion52.read(blob)['boards'] if b['pcb']==board_name]
    if len(found)!=1:raise ValueError('请先核对 PCB 名称。')
    board=found[0]
    links=[]
    for ref,p in board['parts'].items():
        sch=p['sch'] or {}
        name=board47.field(sch.get('model'))
        side={1:'顶面',2:'底面'}.get(p['layer'],'面待核')
        value=p.get('value60','')
        issue='NC · 默认不装，需核对版本' if value.upper() in ('NC','DNP','DNI') else ''
        if not sch or p['conflicts']:issue='缺少原理图对应或有网络差异'
        label=f"{ref} · 原理图 {board47.field(sch.get('page'))} {name} · PCB {side} · {value}"
        links.append(dict(ref=ref,side=side,label=label,matched=len(p['matched']),xy=p['xy'],
                          linked=False,issue=issue))
    if not links or len(links)>1500:raise ValueError('请选择包含元件的单板。')
    head=f"PCB 识别 {len(links)} 个位号 · {board47.field(board_name)} · 未导出 BOM"
    text='\n'.join([head,*[r['label'] for r in links]])
    if len(text)>50000:raise ValueError('单板摘要过大。')
    result=dict(head=head,links57=links,issues=['仅工程，缺正式 BOM。请双击 PCB 后重新读取。'],
        lines=[],checks=[],units=None,text=text,design60=True,
        fingerprint57=hashlib.sha256(blob+board_name.encode()).hexdigest())
    enrich(board,result)
    return result
