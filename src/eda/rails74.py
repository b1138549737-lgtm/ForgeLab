"""Detect supported regulator candidates. No project/URL or assumed output values."""
import re


def classify(parts, nets):
    rows=[]
    for ref,dev in parts.items():
        if not re.fullmatch(r'(?:U|IC|VR|LDO)\d+',ref) or dev.get('conflicts'):
            continue
        model=str((dev.get('sch') or {}).get('model','')).upper().strip()
        pins=dev.get('pins',{})
        pin=lambda n:pins.get(str(n))
        if re.fullmatch(r'AMS1117(?:[-_ ](?:3\.3|5\.0|1\.8|2\.5|1\.5|1\.2|5|33))?(?:V|RG)?',model):
            kind='线性稳压'
            vi,vo,g=pin(3),pin(2),pin(1)
            sw=None
        elif re.fullmatch(r'MT3608(?:[-_ ]?(?:B|SOT23-6))?',model):
            kind='升压'
            vi,sw,g=pin(5),pin(1),pin(2)
        elif re.fullmatch(r'MP1584EN(?:-LF(?:-[PZ])?)?',model):
            kind='降压'
            vi,sw,g=pin(7),pin(1),pin(5)
        else:
            continue
        if g not in ('GND','0','AGND','PGND') or g not in nets or vi not in nets or g==vi:
            continue
        refs=[ref]
        if kind!='线性稳压':
            if sw not in nets or sw in (vi,g):
                continue
            def edges(prefix):
                for name,d in parts.items():
                    if not re.fullmatch(prefix+r'\d+',name) or d.get('conflicts'):continue
                    ends=set(d['pins'].values())
                    if len(ends)==2 and sw in ends:yield name,next(iter(ends-{sw}))
            coils=list(edges('L'))
            if len(coils)!=1:continue
            ind,other=coils[0]
            refs.append(ind)
            if kind=='升压':
                if other!=vi:continue
                rect=[(r,n) for r,n in edges('D') if n not in (vi,g) and parts[r]['pins'].get('1')==n]
                if len(rect)!=1:continue
                diode,vo=rect[0]
                refs.append(diode)
            else:
                vo=other
                rect=[r for r,n in edges('D') if n==g and parts[r]['pins'].get('1')==sw]
                if len(rect)!=1:continue
                refs.extend(rect)
        if vo not in nets or vo in (g,vi,sw):continue
        # Both rails must have a unique, co-planar electrode pair.
        pairs=[]
        for node in (vi,vo):
            options=[]
            for red in nets[node]['ends']:
                r,n,side,x,y=red
                if (r not in parts or parts[r].get('conflicts') or not re.fullmatch(r'(C|J|P|H|CN|CON|DC|X|TP)\d+',r)
                    or side not in (1,2,12) or not n.isdigit() or set(parts[r]['pins'].values())!={node,g}):continue
                black=[v for v in nets[g]['ends'] if v[0]==r and v[2]==side and v[1]!=n and v[1].isdigit()]
                if len(black)!=1 or sum(v[0]==r for v in nets[node]['ends'])!=1:continue
                b=black[0]
                gap=((x-b[3])**2+(y-b[4])**2)**.5*.254
                if 1.25<=gap<30:
                    options.append(dict(red=red,black=b,gap=round(gap,3),face=2 if side==2 else 1))
            if options:pairs.append(max(options,key=lambda x:x['gap']))
        hint=re.fullmatch(r'\+?(\d{1,2}(?:[.]\d{1,3})?)V',vo,re.I)
        nominal=float(hint[1]) if hint and 0<float(hint[1])<=30 else None
        rows.append(dict(target=nominal,ic=ref,kind=kind,model=model,refs=refs,points=pairs if len(pairs)==2 else []))
    return rows[:16]


def brief(rows):
    return [{'位号':r['ic'],'型号':r['model'],'结构候选':r['kind'],'输出网络名数值线索V':r['target'],'关联':r['refs'],
             '模拟输入、输出对地焊盘':[[p['red'][:2],p['black'][:2]] for p in r['points']]} for r in rows]



def guard_reply(rows,reply):
    """Physical pin claims in diagnosis must come from the board, not free text."""
    if len(rows)!=1 or reply.get('kind')=='local':
        return reply
    row=rows[0]
    pairs=row['模拟输入、输出对地焊盘']
    if len(pairs)!=2:return reply
    def name(pair):
        return ' / '.join('.'.join(end) for end in pair)
    facts=f"本机板图核对 · {row['位号']} 为{row['结构候选']}候选。模拟输入 {name(pairs[0])}，输出 {name(pairs[1])}，各组依次为信号和地。"
    risk=re.compile(r'脚|引出端|管腿|端子|\bpin|(?:[A-Za-z]+\d+)[.．:/#-]\d|(?:SW|VIN|VOUT|FB|EN)\s*[=：:]?\s*\d|\d\s*[→←]|[→←]\s*\d',re.I)
    result=reply.copy()
    for key,backup in [('answer',facts),('action','先对照本机标记和同版资料。'),('follow','还有哪些作者标称值或负载条件需要核对？')]:
        value=reply.get(key,'')
        if risk.search(value):
            result[key]=backup
    return result
