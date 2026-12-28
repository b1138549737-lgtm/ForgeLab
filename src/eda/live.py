"""JLCEDA Pro 4.1.128: read a selected PCB, never open or modify a project."""
import base64,csv,io,json,math,re,shutil,subprocess
from pathlib import Path
from src.ui.board_files import inspect_zip

def editor_executable():
    # Ignore incomplete Electron installations left on PATH after an upgrade.
    import os
    for entry in os.get_exec_path():
        directory=Path(entry.strip('"'))
        if not directory.is_absolute():continue
        exe=directory/'lceda-pro.exe'
        if exe.is_file() and (directory/'icudtl.dat').is_file():
            return str(exe)
    return shutil.which('lceda-pro.exe')

def call(*args,script=None):
    exe=editor_executable()
    if not exe:
        raise ValueError('未在 PATH 找到专业版 CLI')
    p=subprocess.run([exe,*args],input=script.encode() if script else None,capture_output=True,
                     creationflags=subprocess.CREATE_NO_WINDOW,timeout=195)
    data=json.loads(p.stdout or p.stderr)
    if p.returncode or not data.get('ok'):
        raise ValueError(str((data.get('error') or {}).get('code','CLI_FAILED')))
    return data.get('value')

def invoke(sid,code):
    return call('invoke','--session',sid,'--timeout','180000','--code-file','-',script=code)

def sessions():
    doctor=call('doctor')
    if not doctor['connected'] or not doctor['versionMatch']:
        raise ValueError('请打开版本匹配的嘉立创专业版')
    return [dict(id=r['sessionId'],title=r.get('title') or '专业版',version=doctor['bridgeVersion'])
            for r in call('session','list') if r['status']=='alive' and not r.get('headless')]

INFO="""
const info=async()=>{
 const d=await eda.dmt_SelectControl.getCurrentDocumentInfo();
 if(!d||d.documentType!==3)return null;
 const project=await eda.dmt_Project.getCurrentProjectInfo();
 const pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
 const pcb=pcbs.find(p=>p.uuid===d.uuid);
 if(!pcb||!project||project.uuid!==d.parentProjectUuid||!d.parentProjectUuid||!d.tabId||!d.uuid)throw Error('UNKNOWN_PCB');
 return {project:d.parentProjectUuid,tab:d.tabId,uuid:d.uuid,
         title:project.friendlyName||project.name||'',board:pcb.name||pcb.title||'',
         boards:pcbs.map(p=>p.name||p.title||''),pages:(await eda.dmt_Schematic.getAllSchematicPagesInfo()).map(p=>p.name||p.title||'')};
};
"""
def single_board(sid,expected=None):
    # Offer a single explicit target. Never change tabs in a multi-board project.
    return invoke(sid,'const expected='+json.dumps(expected)+';'+"""
    const p=await eda.dmt_Project.getCurrentProjectInfo();
    if(!p?.uuid)return null;
    const a=await eda.dmt_Pcb.getAllPcbsInfo();
    if(a.length!==1||!a[0].uuid)return null;
    const choice={project:p.uuid,uuid:a[0].uuid,title:p.friendlyName||p.name,board:a[0].name||a[0].title};
    if(!expected)return choice;
    if(choice.project!==expected.project||choice.uuid!==expected.uuid)throw Error('changed');
    const tab=await eda.dmt_EditorControl.openDocument(choice.uuid);
    return !!tab && await eda.dmt_EditorControl.waitForDocumentReady(tab);
    """)

def identify(sid):
    data=invoke(sid,INFO+'return await info();')
    if not data or not data.get('board'):
        raise ValueError('请先在桌面专业版选中 PCB 标签页')
    return data

CHECK="""
const check=async()=>{
 const p=await info();
 if(!p||p.uuid!==target.uuid||p.tab!==target.tab||p.project!==target.project||p.board!==target.board) throw Error('CHANGED');
};
"""
EXPORT=CHECK+"""
const files={};
for(const [name,make] of [
 ['bom',()=>eda.pcb_ManufactureData.getBomFile('BOM','csv')],
 ['positions',()=>eda.pcb_ManufactureData.getPickAndPlaceFile('Positions.tsv','csv','mm')],
 ['gerber',()=>eda.pcb_ManufactureData.getGerberFile('Gerber')]
]){
 await check();
 let f;
 try{f=await make()}catch(e){if(typeof allowPartial!=='undefined'&&allowPartial){
  if(name==='gerber')files.issue=String(e).includes('user_uuid')?'account':'export';
  continue;
 }throw e}
 if((!f||!f.size)&&typeof allowPartial!=='undefined'&&allowPartial)continue;
 if(!f||!f.size||f.size>8388608) throw Error('BAD_EXPORT_'+name);
 const bytes=new Uint8Array(await f.arrayBuffer());
 let s='';for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));
 files[name]=btoa(s);
}
await check();return files;
"""
def capture(sid,target):
    if not target or identify(sid)!=target:
        raise ValueError('工程或板件已改变，请重新检测')
    values=invoke(sid,INFO+'const target='+json.dumps(target)+';'+EXPORT)
    files={k:base64.b64decode(values[k],validate=True) for k in ('bom','positions','gerber')}
    return summarize(files,target),files

STEP=CHECK+"""
await check();
const f=await eda.pcb_ManufactureData.get3DFile('PCB','step',['Component Model'],'Outfit',false);
if(!f||!f.size||f.size>64000000)throw Error('BAD_STEP');
const stream=f.stream().pipeThrough(new CompressionStream("gzip")).getReader();let chunks=[];for(;;){const x=await stream.read();if(x.done)break;chunks.push(x.value)}const bytes=new Uint8Array(await new Blob(chunks).arrayBuffer());
let s='';for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));
await check();
return btoa(s);
"""
def assembly_step(sid,target):
    if not target or identify(sid)!=target:
        raise ValueError('工程或板件已改变，请重新检测')
    value=invoke(sid,INFO+'const target='+json.dumps(target)+';'+STEP)
    if not isinstance(value,str) or not value:
        raise ValueError('BAD_STEP')
    blob=base64.b64decode(value,validate=True)
    if not blob or len(blob)>64000000:
        raise ValueError('BAD_STEP')
    import zlib
    dec=zlib.decompressobj(31)
    raw=dec.decompress(blob,64000001)
    if len(raw)>64000000 or not dec.eof or not raw.startswith(b'ISO-10303-21;'):
        raise ValueError('BAD_STEP')
    return raw

def table(blob):
    text=blob.decode('utf-16' if blob[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig')
    return [r for r in csv.reader(io.StringIO(text),delimiter='\t') if any(r)]

def summarize(files,target):
    layers=inspect_zip('Gerber.zip',files['gerber'])
    if not layers:
        raise ValueError('未识别生产层，暂停导出')
    bom=table(files['bom'])
    pos=table(files['positions'])
    if len(bom)<2 or len(pos)<2:
        raise ValueError('空表格')
    return dict(target=target,layers=layers,bom=bom,positions=pos)

def placement(rows):
    def normalize(v):
        return re.sub(r'[\s_()（）.-]|mm|毫米','',v.lower())
    def column(*options):
        return next((i for name in options for i,h in enumerate(header) if h==name),None)
    for i,r in enumerate(rows[:12]):
        header=list(map(normalize,r))
        ref=column('designator','位号','refdes','元件位号','reference')
        x=column('midx','centerx','位置x','中心x','x','坐标x','x坐标','元件中心x')
        y=column('midy','centery','位置y','中心y','y','坐标y','y坐标','元件中心y')
        layer=column('layer','层','所在层','板层','side')
        if None not in (ref,x,y,layer):
            break
    else:
        return []
    points=[]
    for r in rows[i+1:]:
        try:
            a,b=[float(re.sub(r'(?i)\s*mm$','',r[k].strip())) for k in (x,y)]
            if not r[ref].strip() or not all(math.isfinite(v) for v in (a,b)):
                continue
            points.append(dict(ref=r[ref].strip(),x=a,y=b,side=r[layer].strip(),detail=' · '.join(r[k] for k,h in enumerate(header) if k<len(r) and h in ('designator','device','footprint','comment','value','layer','位号','封装','层'))[:260]))
        except (ValueError,IndexError):
            continue
    return points

def lookup(bom,points):
    refs={p['ref'].upper() for p in points}
    by_ref={}
    for row in bom[1:]:
        for cell in [v for h,v in zip(bom[0],row) if h.strip().lower() in ('designator','位号')]:
            for token in re.split(r'[,，;；\s、]+',cell):
                if token.upper() in refs:
                    by_ref.setdefault(token.upper(),[]).append(' · '.join(v for h,v in zip(bom[0],row) if h.strip().lower() in ('comment','value','manufacturer part','footprint','规格','封装','型号'))[:260])
    for point in points:
        hits=by_ref.get(point['ref'].upper(),[])
        point['bom']=hits[0] if len(hits)==1 else '物料行无法唯一定位，请人工复核'
    return points

TRACE="""
const project=await eda.dmt_Project.getCurrentProjectInfo();
if(project?.uuid!==target.project)throw Error('PROJECT_CHANGED');
const sheets=await eda.dmt_Schematic.getAllSchematicsInfo();
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
const board=(await eda.dmt_Pcb.getAllPcbsInfo()).find(b=>b.uuid===target.uuid);
if(!board||!board.parentBoardName)return [];
const found=[];
for(const sheet of sheets.filter(s=>s.parentBoardName===board.parentBoardName)){
 for(const page of pages.filter(p=>p.parentSchematicUuid===sheet.uuid)){
  for(const designator of refs){
   const r=await eda.sch_SourcePrimitiveComponent.get({projectId:project.uuid,schematicName:sheet.name,pageName:page.name,designator});
   if(r?.ok===true&&r.value?.designator===designator)
    found.push([designator,sheet.name,page.name]);
  }
 }
}
return found;
"""
def trace(sid,target,points):
    if not points or len(points)>200:
        return
    refs=[p['ref'] for p in points]
    script='const target='+json.dumps(target)+';const refs='+json.dumps(refs)+';'+TRACE
    seen=invoke(sid,script)
    for p in points:
        matches=[s+' / '+page for ref,s,page in seen if ref==p['ref']]
        p['sheet']=matches[0] if len(matches)==1 else '无法唯一定位'
