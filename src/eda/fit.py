"""Read one linked schematic in the isolated public-project session only."""
import json
from . import live


SCRIPT="""
const project=await eda.dmt_Project.getCurrentProjectInfo()
if(project.uuid!==target.project)return null
const pair=project.data.filter(x=>x.pcb?.uuid===target.uuid)
if(pair.length!==1||pair[0].schematic?.page?.length!==1)return null
const page=pair[0].schematic.page[0].uuid
const tab=await eda.dmt_EditorControl.openDocument(page)
if(!tab||!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000))return null
async function check(){
 const d=await eda.dmt_SelectControl.getCurrentDocumentInfo()
 if(d?.uuid!==page||d.parentProjectUuid!==target.project||d.documentType!==1||d.tabId!==tab)throw Error('page')
}
await check()
const sync=await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000})
if(!sync?.ok)return null
const f=await eda.sch_ManufactureData.getNetlistFile('ForgeLab','Protel2')
if(!f?.size||f.size>1048576)return null
const text=await f.text()
await check()
return {page,text}
"""


def capture(sid,target):
    result=live.invoke(sid,'const target='+json.dumps(target)+';'+SCRIPT)
    if not result:raise ValueError('single sheet required')
    return result

import math
import re


def pins(text):
    lines=text.replace('\r','').lstrip('\ufeff').split('\n')
    if lines[0].strip()!='PROTEL NETLIST 2.0':raise ValueError('format')
    result={}
    block=None
    for line in lines[1:]:
        s=line.strip()
        if not s:continue
        if block is None:
            if s not in ('[','('):raise ValueError('block')
            block=s;net=None
        elif block=='[':
            if s==']':block=None
        elif s==')':
            if not net:raise ValueError('net')
            block=None
        elif net is None:net=s
        else:
            ref,sep,pin=s.split()[0].rpartition('-')
            if not sep or not ref or not pin or pin in result.get(ref,{}):raise ValueError('endpoint')
            result.setdefault(ref,{})[pin]=net
    if block or not result:raise ValueError('truncated')
    return result


# Recommended dimensions in mm from first-page drawings. These are not tolerances.
def evaluate(point,code,schematic):
    ref=point['ref']
    pads=point['pads']
    xy=[(round(p[2]*.254,3),round(p[3]*.254,3)) for p in pads]
    nets=point.get('netNames',{})
    sch=schematic.get(ref,{})
    count=len(xy)
    spans=sorted(round(max(v)-min(v),2) for v in zip(*xy))
    dim=' × '.join(map(str,spans))
    text=f'{count} 个焊盘 · 中心分布跨度 {dim} mm'
    warnings=[]
    if not sch or not nets:warnings.append('缺少同位号的双侧网络记录')
    elif sch!=nets:warnings.append('原理图和 PCB 已连接引脚表不同，需核对网名与端点')
    else:text+=f' · {len(sch)} 个已连接端点同名'
    if any(n not in {str(p[0]) for p in pads} for n in sch):warnings.append('原理图端点缺少对应焊盘')
    distances=sorted(math.dist(a,b) for i,a in enumerate(xy) for b in xy[:i])
    def grid(rows,cols,x,y):
        pts=[(i*x,j*y) for i in range(cols) for j in range(rows)]
        expected=sorted(math.dist(a,b) for i,a in enumerate(pts) for b in pts[:i])
        return count==len(pts) and all(abs(a-b)<.04 for a,b in zip(expected,distances))
    if code=='C54973830':
        holes=[round(p[8][1]*.0254,2) for p in pads if p[8] and p[8][0]=='ROUND']
        text+=' · 手册 2×8 排母，间距 2.54，孔径 1.02 mm'
        if not grid(2,8,2.54,2.54) or holes!=[1.02]*16:warnings.append('孔径或排列与推荐图有差异')
        else:text+=' · 阵列与孔径相符'
        warnings.append('这是排母，另核屏幕排线顺序、朝向和高度')
    elif code=='C19089122':
        text+=' · 手册外跨 32.70、单垫宽 3.60，推算中心距 29.10 mm'
        if count==2:text+=f' · 板上 {distances[0]:.2f} mm'
        warnings.append('复核电池座接触片覆盖、极性及抽取空间')
    elif code in ('C2837531','C455112','C115357'):
        x,y={'C2837531':(9,4.5),'C455112':(8,4.5),'C115357':(4.2,0)}[code]
        text+=f' · 手册内外跨推算中心距 {x}'+(f' × {y}' if y else '')+' mm'
        if not grid(2 if y else 1,2,x,y):warnings.append('中心位置与手册推荐图不同，需叠图核对焊脚覆盖')
        if y and any(sch.get(a) and sch.get(b) and sch[a]!=sch[b] for a,b in [('1','2'),('3','4')]):
            warnings.append('按图示同组触点映射可能跨网，先核实脚号方向')
        warnings.append('核对按钮高度、常通脚与壳体开孔')
    elif code=='C431541':
        text+=' · 手册 3 个信号脚及 4 个固定焊盘'
        warnings.append('另核两处定位孔、拨杆方向与行程')
    elif 'SCL' in nets.values() and 'SDA' in nets.values():
        text+=' · I²C 信号'
        if grid(1,4,2.54,0):text+=' · 单排 2.54 mm'
        warnings.append('核对显示模块脚序、玻璃尺寸和边框；不装插座不等于不装屏幕')
    elif 'USB' in ref.upper():
        warnings.append('需 USB-C 具体型号的固定脚、板边退距、开槽及触点图')
    else:warnings.append('尚无该型号的推荐焊盘对照数据')
    shapes=sorted({f'{p[5]*.254:.2f}×{p[6]*.254:.2f}' for p in pads if p[4]=='RECT'})
    return dict(ref=ref,code=code,geometry=text,pads=shapes,pcb=nets,sch=sch,checks=warnings)


def analyze(board,schematic):
    byref={r:line for line in board['lines'] for r in line['refs']}
    rows=[]
    for point in board['points']:
        r=byref.get(point['ref'],{})
        if point['pads'] and re.search('SW[0-9]|USB|OLED|BAT-|KEY-|CR2032|电池座|屏幕|TYPE-C|BS-0601',str(r),re.I):
            rows.append(evaluate(point,r.get('code',''),schematic))
    return rows


def attach(board,result):
    board['netEvidence']=pins(result['text'])
    board['fit']=analyze(board,board['netEvidence'])
    board['sheetId']=result['page']

def local_net(data,refs):
    if len(data)>2000000 or not 1<=len(refs)<=1500:raise ValueError('size')
    text=data.decode('utf-8-sig')
    if text.lstrip().startswith('['):
        text='PROTEL NETLIST 2.0\n'+text
    result={k:v for k,v in pins(text).items() if k in refs}
    if not result:raise ValueError('no matching reference')
    return result


def inventory(data):
    obj=json.loads(data.decode('utf-8-sig'))
    if str(obj['head']['docType'])!='3':raise ValueError('PCB')
    items={}
    for shape in obj['shape']:
        if not shape.startswith('LIB~'):continue
        header,*parts=shape.split('#@$')
        refs=[s.split('~')[10].strip() for s in parts if s.startswith('TEXT~P~')]
        if len(refs)!=1 or not refs[0]:continue
        ref=refs[0]
        if ref in items:raise ValueError('duplicate reference')
        fields=header.split('~')[3].split(chr(96))
        attrs=dict(zip(fields[::2],fields[1::2]))
        nets={}
        for part in parts:
            if not part.startswith('PAD~'):continue
            z=part.split('~')
            if z[7] and z[8]:
                if nets.setdefault(z[8],z[7])!=z[7]:raise ValueError('split pin')
        items[ref]=dict(pkg=attrs.get('package','')[:110],nets=nets)
    if len(items)>1500 or len(json.dumps(items))>750000:raise ValueError('large')
    return items


def standard(data):
    obj=json.loads(data.decode('utf-8-sig'))
    if str(obj['head']['docType'])!='3':raise ValueError('PCB')
    results=[]
    for s in obj['shape']:
        if not s.startswith('LIB~'):continue
        head,*items=s.split('#@$')
        parts=head.split('~')[3].split(chr(96))
        attrs=dict(zip(parts[::2],parts[1::2]))
        refs=[a.split('~')[10].strip() for a in items if a.startswith('TEXT~P~')]
        if len(refs)!=1:continue
        ref=refs[0]
        if not re.search('USB-C|TYPE-C|SW-SMD|BAT-|OLED',attrs.get('package',''),re.I):continue
        pads=[];nets={};holes=[]
        for a in items:
            z=a.split('~')
            if z[0]=='HOLE':holes.append((float(z[1]),float(z[2]),float(z[3])*2))
            if z[0]!='PAD':continue
            pads.append([z[8],int(z[6]),float(z[2]),float(z[3]),z[1],float(z[4]),float(z[5]),0,None])
            if z[7]:nets[z[8]]=z[7]
        if not pads:continue
        row=evaluate(dict(ref=ref,pads=pads,netNames=nets),attrs.get('Supplier Part',''),{})
        if 'TYPE-C-31-M-12' in attrs.get('3DModel','').upper():
            signals=[p for p in pads if p[1] in (1,2)]
            shell=[p for p in pads if p[1]==11]
            row['code']='C165948'
            row['checks']=['仅有 PCB，未取得原理图。3D 模型名提示 TYPE-C-31-M-12，不能据此直接下单。']
            def dist(a,b):return round(math.dist(a,b)*.254,2)
            if len(shell)==4:
                ds=sorted(dist(a[2:4],b[2:4]) for i,a in enumerate(shell) for b in shell[:i])
                row['checks'].append(f'固定脚中心 {ds[2]} × {ds[0]} mm，手册 8.65 × 4.18 mm。')
            if len(holes)==2:
                row['checks'].append(f'定位孔间距 {dist(holes[0][:2],holes[1][:2])}，孔径 {holes[0][2]*.254:.2f} mm；手册 5.78、Ø0.60 mm。')
            inner=[p for p in signals if abs(p[5]*.254-.30)<.01]
            if len(inner)==8:
                pitch=min(dist(a[2:4],b[2:4]) for i,a in enumerate(inner) for b in inner[:i])
                row['checks'].append(f'{len(signals)} 个贴片焊盘，内侧节距 {pitch} mm；手册 0.50 mm。核对板边退距、固定槽及壳体干涉。')
        results.append(row)
    if not results or len(results)>60 or len({r['ref'] for r in results})!=len(results):raise ValueError('refs')
    return results
