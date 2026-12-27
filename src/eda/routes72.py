"""Board-scoped copper. Topology is not continuity or an electrical simulation."""
import json
import math
import re
from collections import defaultdict


def collect(board, view):
    if board.get('duplicates62') or len(board['tracks'])>12000:
        return {}
    origins=[item for kind,item in board['art72'] if kind=='CANVAS']
    if len(origins)!=1:
        return {}
    ox,oy=origins[0]['originX'],origins[0]['originY']

    def xy(x,y):
        u,v=(x-ox)/10,(y-oy)/10
        if not (abs(u)<1e5 and abs(v)<1e5):
            raise ValueError('range')
        return [round(u,4),round(v,4)]

    parts=board['parts']
    nets=defaultdict(lambda:dict(ends=[],lines=[],vias=[],areas=[]))
    for ref,d in parts.items():
        for pin,layer,x,y,*rest in view['pads'].get(ref,[]):
            n=d['pins'].get(str(pin))
            if n and len(n)<=64:
                nets[n]['ends'].append([ref,str(pin),layer,x,y])
    aligned=set()
    for x,y,u,v,side,n in board['tracks']:
        if n not in nets or side not in (1,2):
            continue
        start,end=xy(x,y),xy(u,v)
        row=nets[n]
        if len(row['ends'])>150:
            continue
        for ref,pin,layer,a,b in row['ends']:
            if layer in (side,12) and min(math.dist((a,b),start),math.dist((a,b),end))<.06:
                aligned.add(ref)
        if start!=end:
            row['lines'].append([side,*start,*end])
    if len(aligned)<3:
        return {}
    for kind,obj in board['art72']:
        name=obj.get('netName')
        if name not in nets:
            continue
        if kind=='VIA' and obj.get('viaType')=='NORMAL':
            nets[name]['vias'].append(xy(obj['centerX'],obj['centerY']))
        if kind!='FILL' or obj.get('fillStyle')!='SOLID' or obj.get('layerId') not in (1,2):
            continue
        paths=obj.get('path') or []
        if len(paths)!=1:
            continue
        path=paths[0]
        if len(path)==7 and path[0]=='R' and path[5:]==[0,0]:
            _,x,y,w,h,_,_=path
            poly=[xy(x,y),xy(x+w,y),xy(x+w,y-h),xy(x,y-h)]
        elif 9<=len(path)<600 and path[2]=='L' and len(path)%2 and all(type(k) in (int,float) for k in path[3:]):
            poly=[xy(*path[:2])]+[xy(*path[i:i+2]) for i in range(3,len(path),2)]
            if poly[0]!=poly[-1]:
                continue
            poly.pop()
        else:
            continue
        nets[name]['areas'].append([obj['layerId'],poly])
    nets={n:r for n,r in nets.items() if 1<len(r['ends'])<=150}
    from .rails74 import classify
    result=dict(nets=nets,boost=boost(parts,nets),anchors=len(aligned),rails74=classify(parts,nets))
    return result if len(json.dumps(result,allow_nan=False))<470000 else {}


def boost(parts,nets):
    """Recognize the DBV converter by component and network relationships."""
    rows=[]
    def model(d):
        return (d.get('sch') or {}).get('model','').upper()
    for ref,d in parts.items():
        if model(d)!='TPS61040DBVR' or d.get('conflicts'):
            continue
        sw,gnd,fb,en,vin=(d['pins'].get(str(n)) for n in range(1,6))
        if any(n not in nets for n in (sw,vin,gnd,fb)) or len({sw,vin,gnd,fb})!=4 or gnd!='GND':
            continue
        def link(prefix,x,y):
            return [r for r,k in parts.items() if re.fullmatch(prefix+r'\d+',r)
                    and not k.get('conflicts') and set(k['pins'].values())=={x,y}]
        for diode,k in parts.items():
            out=k['pins'].get('1')
            if (not re.fullmatch(r'D\d+',diode) or k['pins'].get('2')!=sw or k.get('conflicts')
                    or out not in nets or out in (sw,vin,gnd,fb)):
                continue
            paths=[link('L',vin,sw),link('R',fb,out),link('R',fb,gnd)]
            if all(len(a)==1 for a in paths):
                rows.append(dict(ic=ref,ind=paths[0][0],diode=diode,high=paths[1][0],low=paths[2][0],
                                 vin=vin,sw=sw,out=out,fb=fb))
    return rows if len(rows)<=12 else []


def select(routes, ref, q):
    """Return non-geometric facts only. Never send raw project net labels."""
    nets=routes.get('nets',{})
    if not re.search(r'电源|供电|电压|信号|走线|路径|哪里来|去哪|到哪|反馈|升压|MOSI|SCLK|VCC',q,re.I):
        return None
    pin=re.search(r'(\d+)\s*号?(?:引)?脚',q)
    entries=[]
    for name,data in nets.items():
        for r,n,*_ in data['ends']:
            if r!=ref or (pin and pin[1]!=n):
                continue
            label=name if re.fullmatch(r'\+?\d+V|VCC|GND|MOSI|SCLK|OLED_(CS\d*|DC|RES)',name) else '其他'
            peers=[f'{a}.{b}' for a,b,*_ in data['ends'] if a!=ref and re.fullmatch(r'(U|FPC|P|J|D|R|L|C)\d+',a) and b.isdigit()]
            entries.append([n,label,peers[:12]])
    stages=[{k:t[k] for k in ('ic','ind','diode','high','low')} for t in routes.get('boost',[])
            if any(a==ref and (not pin or pin[1]==b) for a,b,*_ in nets[t['out']]['ends'])]
    return {'本端':ref,'脚号、标准名、同网端点':entries[:14],'升压候选':stages} if entries else None
