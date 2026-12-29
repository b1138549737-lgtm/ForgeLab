"""Render validated public geometry fields only; never execute the exported HTML."""
import json, csv, statistics, math, re
from .live import INFO,invoke,table
def native(sid,t,runner=None):
    code=INFO+'const expected='+json.dumps(t)+';'+"""
    const verify=async()=>{const p=await info();if(!p||p.project!==expected.project||p.uuid!==expected.uuid||p.tab!==expected.tab)throw Error('focus')};
    await verify();
    const f=await eda.pcb_ManufactureData.getInteractiveBomFile('Forge');
    if(!f||!f.size||f.size>300000000)throw Error('file size');
    const text=await f.text(),marker='window.files = ';
    const a=text.indexOf(marker),b=text.indexOf('; window.',a);
    if(a<0||b<a||b-a>12000000)throw Error('unsupported');
    const files=JSON.parse(text.slice(a+marker.length,b));
    await verify();
    return {size:f.size,files};
    """
    return (runner or invoke)(sid,code)
def capture_pads(sid,t,runner=None):
    code=INFO+'const expected='+json.dumps(t)+';'+"""
    const verify=async()=>{const p=await info();if(!p||p.project!==expected.project||p.uuid!==expected.uuid||p.tab!==expected.tab)throw Error('focus')};
    await verify();
    const comps=await eda.pcb_PrimitiveComponent.getAll(),pads=[];
for(const c of comps){
 const ref=c.getState_Designator();if(!ref)continue;
 const list=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
 for(const p of list)pads.push([ref,p.getState_PadNumber(),p.getState_Layer(),p.getState_X(),p.getState_Y(),p.getState_Pad(),p.getState_Rotation(),p.getState_Hole(),p.getState_Net?.()||""]);
}
    await verify();return pads;"""
    return (runner or invoke)(sid,code)

def shape(a):
    if a[0]=='CIRCLE':
        _,x,y,r=a[:4]
        return f'M{x-r:.4f} {y:.4f}a{r:.4f} {r:.4f} 0 1 0 {2*r:.4f} 0a{r:.4f} {r:.4f} 0 1 0 {-2*r:.4f} 0Z'
    if a[0]=='R':
        _,x,y,w,h,ang=a[:6]
        c=math.cos(math.radians(ang));s=math.sin(math.radians(ang))
        return 'M'+'L'.join(f'{x+i*c-j*s:.4f} {y+i*s+j*c:.4f}' for i,j in [(0,0),(w,0),(w,-h),(0,-h)])+'Z'
    x,y=a[:2]
    text=[f'M{x:.4f} {y:.4f}']
    i=2;mode="L"
    while i<len(a):
        if isinstance(a[i],str):
            mode=a[i];i+=1
        if mode=='ARC':
            deg,u,v=a[i:i+3]
            r=math.hypot(u-x,v-y)/(2*abs(math.sin(math.radians(deg/2))))
            text.append(f'A{r:.5f} {r:.5f} 0 {int(abs(deg)>180)} {int(deg>0)} {u:.4f} {v:.4f}')
            i+=3
        else:
            u,v=a[i:i+2]
            text.append(f'L{u:.4f} {v:.4f}')
            i+=2
        x,y=u,v
    return ''.join(text)

def copper_box(path,x,y,dx,dy,copper):
    """Only closed, axis-aligned rectangles verified against the same copper layer."""
    if len(path)!=11 or path[2]!='L':
        raise ValueError('polygon shape')
    flat=path[:2]+path[3:]
    pts=[(u/10-dx,v/10-dy) for u,v in zip(flat[::2],flat[1::2])]
    xs,ys=zip(*pts)
    if (pts[0]!=pts[-1] or len(set(pts))!=4 or len(set(xs))!=2 or len(set(ys))!=2
        or any(a!=b and c!=d for (a,c),(b,d) in zip(pts,pts[1:]))
        or math.hypot((min(xs)+max(xs))/2-x,(min(ys)+max(ys))/2-y)>.005):
        raise ValueError('polygon bounds')
    outline=shape([*pts[0],'L',*(v for pair in pts[1:] for v in pair)])
    if not any(width==-1 and trace==outline for width,trace in copper):
        raise ValueError('polygon copper mismatch')
    return (max(xs)-min(xs))*10,(max(ys)-min(ys))*10

def stage(ref):
    if re.match(r'^TP',ref):return 0
    if re.match(r'^[RCL]\d',ref):return 1
    if ref.startswith('OLED'):return 3
    if re.match(r'^(LED|U\d|D\d|Q\d|LDO)',ref):return 2
    if ref.startswith(('USB','FPC','P')):return 3
    return 4

def closed_outline(outline):
    border=shape(outline[0])
    end=outline[0][-2:]
    todo=outline[1:]
    while todo:
        for a in todo:
            if math.dist(end,a[:2])<.02:
                border+=re.sub(r'^M[-.0-9]+ [-.0-9]+','',shape(a))
                end=a[-2:]
            elif math.dist(end,a[-2:])<.02 and a[2]=='L' and all(isinstance(v,(int,float)) for v in a[3:]):
                border+=''.join(f'L{x:.4f} {y:.4f}' for x,y in reversed([a[:2]]+list(zip(a[3:-2:2],a[4:-2:2]))))
                end=a[:2]
            else:continue
            todo.remove(a)
            break
        else:raise ValueError('disjoint outlines')
    if math.dist(end,outline[0][:2])>.02:raise ValueError('open outline')
    return border+'Z'

def convert(files,pads,positions,points,bom,name,*,partial=False):
    info=json.loads(json.loads(files['bom_merge'])['data'])
    if info['file_info']['pcb_name']!=name:raise ValueError('wrong board')
    rows=[json.loads(l) for l in files['web'].splitlines() if l.strip()]
    if rows[0]!=['DOCTYPE','PREVIEW','1.0'] or rows[1][1]['scale']!=10:raise ValueError('preview format')
    pos=table(positions)
    loc={r['Designator']:r for r in (dict(zip(pos[0],x)) for x in pos[1:])}
    if not points or len(loc)!=len(points) or set(loc)!={x['ref'] for x in points}:raise ValueError('position mismatch')
    groups=info['designator_info']
    if len(groups)!=1:raise ValueError('panel not supported')
    native_refs={(p['des'],layer) for layer,key in [('T','top'),('B','bottom')] for p in groups[0][key]}
    if native_refs!={(p['ref'],p['side']) for p in points}:raise ValueError('board or side mismatch')
    anchors=[]
    for ref,num,layer,x,y,*_ in pads:
        if num=='1' and ref in loc:
            anchors.append([x/10-float(loc[ref]['Pad X'].removesuffix('mm'))/.254,y/10-float(loc[ref]['Pad Y'].removesuffix('mm'))/.254])
    if len(anchors)<3:raise ValueError('few anchors')
    dx,dy=map(statistics.median,zip(*anchors))
    if sum(math.hypot(x-dx,y-dy)<.05 for x,y in anchors)<max(3,.9*len(anchors)):raise ValueError('alignment')
    layers={};outline=[];rects=[]
    for item in rows:
        if item[0] not in ('FILL','POLY') or item[4] not in (1,2,3,4,11,12):continue
        layer=item[4]
        poly=item[0]=='POLY'
        paths=[item[6]] if poly else item[7]
        if layer==11:
            outline.extend(paths)
            continue
        for a in paths:
            if layer in (1,2) and a[0]=='R':
                _,x,y,w,h,ang=a[:6]
                c=math.cos(math.radians(ang));s=math.sin(math.radians(ang))
                rects.append((layer,x+(w*c+h*s)/2,y+(w*s-h*c)/2))
        layers.setdefault(layer,[]).append([round(item[5],4) if poly else -1,''.join(shape(a) for a in paths)])
    if not outline:raise ValueError('outline')
    warning=''
    try:
        border=closed_outline(outline)
    except ValueError as exc:
        if str(exc) not in ('open outline','disjoint outlines'):
            raise
        border=' '.join(shape(a) for a in outline)
        warning='板框未能拼成单一闭环。仅显示原始线段和核对过的焊盘，不能据此判断可制造性。'
    byref={p['ref']:dict(p,pads=[],stage=stage(p['ref']),index=i) for i,p in enumerate(points)}
    unverified=[]
    for ref,num,layer,x,y,style,rotation,hole,*nets in pads:
        if ref not in byref:continue
        x=x/10-dx;y=y/10-dy
        if nets and nets[0]:
            byref[ref].setdefault('netNames',{})[str(num)]=nets[0]
        if style[0]=='POLYGON' and layer in (1,2):
            if partial and (len(style[1])!=11 or style[1][2]!='L'):
                warning+=f' {ref}.{num} 异形焊盘未单独定位，仅看原始铜层。'
                continue
            w,h=copper_box(style[1],x,y,dx,dy,layers.get(layer,[]))
            byref[ref]['pads'].append([num,layer,round(x,4),round(y,4),'RECT',w/10,h/10,0,None])
            continue
        if style[0] not in ('RECT','ELLIPSE','OVAL') or layer not in (1,2,12):raise ValueError('pad type')
        if style[0]=='RECT' and layer!=12:
            if not any(l==layer and math.hypot(u-x,v-y)<.05 for l,u,v in rects):
                unverified.append((ref,num))
        byref[ref]['pads'].append([num,layer,round(x,4),round(y,4),style[0],style[1]/10,style[2]/10,rotation,hole])
    if unverified:raise ValueError('copper mismatch '+str(unverified[:8]))
    if any(not p['pads'] for p in byref.values()):raise ValueError('missing pins')
    from .parts101 import mount_note
    lines=[]
    for row in bom[1:]:
        entry=dict(zip(bom[0],row))
        refs=[s.strip() for s in entry['Designator'].split(',')]
        line=dict(refs=refs,qty=int(entry['Quantity']),model=entry.get('Manufacturer Part',''),spec=entry.get('Value') or entry.get('Comment'),pkg=entry.get('Footprint'),code=entry.get('Supplier Part',''))
        if note:=mount_note(entry):
            line['status']=note
        lines.append(line)
    fitted={ref for row in lines for ref in row['refs']}
    for ref,p in byref.items():
        p['missingBom']=ref not in fitted
    return dict(name=name,border=border,outlineWarning=warning,points=list(byref.values()),outline=[shape(a) for a in outline],layers=layers,lines=lines,anchors=len(anchors))
