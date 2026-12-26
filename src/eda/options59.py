"""Validate paired mounting options against one current PCB. Never infer package polarity."""
import re
from collections import defaultdict


def circuit(pads, links):
    # Evaluate only jumper/LED pads. Never forward the raw nets to a provider.
    names={r['ref'] for r in links if not r['issue'] and r['side']=='底面'
           and re.search(r'WS2812',r['label'],re.I)}
    jumpers={r['ref'] for r in links if not r['issue'] and r['side']=='底面'
             and re.fullmatch(r'R\d+',r['ref']) and re.search(r'\s0Ω\s',r['label'])}
    nets=defaultdict(dict)
    for ref,num,layer,*values in pads:
        if ref not in names|jumpers:continue
        if layer!=2 or not values[-1] or str(num) in nets[ref]:return None
        nets[ref][str(num)]=values[-1]
    if not names or not jumpers or any(set(nets[r])!=set('1234') for r in names):return None
    rails={n:{nets[r][n] for r in names} for n in ('1','3')}
    if any(len(v)!=1 for v in rails.values()) or rails['1']==rails['3']:return None
    values={n:next(iter(v)) for n,v in rails.items()}
    if set(values.values())&{'GND','+5V'}:return None
    routes={}
    for r in sorted(jumpers):
        pair=set(nets[r].values())
        if len(pair)!=2:continue
        for num,net in values.items():
            for supply in ('GND','+5V'):
                if pair=={net,supply}:routes[r]=[num,supply]
        for end in ('2','4'):
            if any(pair=={'SPI_MOSI',nets[u][end]} for u in names):routes[r]=[end,'DATA']
    if len(routes)!=6 or len(set(map(tuple,routes.values())))!=6:return None
    if {v[0] for v in routes.values() if v[1]=='DATA'}!={'2','4'}:return None
    return dict(routes=routes,leds=sorted(names))


def options(notes,ev):
    board=ev.get('view59') or {}
    wiring=board.get('circuit')
    if not wiring or len(notes)!=2 or ev.get('issues'):return
    if not all('两块' in n['quote'] or '另一块' in n['quote'] or '主控所在板' in n['quote'] for n in notes):return
    routes=wiring['routes']
    branches={}
    for n in notes:
        q=n['quote']
        side=re.findall(r'位于(左|右)侧',q)
        if len(side)!=1 or not all(word in q for word in ('主控','WS2812','焊接')):return
        if re.search('不要|禁止|不应|切勿|不能|无需|不可|不焊|错误|更正|取消|不再',q):return
        refs=n['refs']
        if n.get('uncertain') or len(refs)!=3 or set(refs)-routes.keys():return
        if set(re.findall(r'R[0-9]+',q))!=set(refs):return
        rotate=bool(re.search(r'旋转\s*180\s*(?:度|°)',q))
        normal=bool(re.search('按照?丝印',q))
        if rotate==normal or re.search('不按|不旋转|反向|相反|不需要|不使用|无需',q):return
        mapping={routes[r][1]:routes[r][0] for r in refs}
        if set(mapping)!= {'GND','+5V','DATA'} or mapping['GND']==mapping['+5V']:return
        branches[side[0]]=dict(refs=refs,rotate=rotate,source=n['ref'],pads=mapping)
    if set(branches)!=set('左右') or '底面' not in notes[0]['quote']:return
    a,b=branches['左'],branches['右']
    if a['rotate']==b['rotate'] or set(a['refs'])&set(b['refs']):return
    if a['pads']['GND']!=b['pads']['+5V'] or a['pads']['+5V']!=b['pads']['GND']:return
    # Require one BOM group containing exactly these jumpers and nothing else.
    group=[i for i,line in enumerate(ev['lines']) if set(line.split(' · ')[-1].split(','))==set(routes)]
    if len(group)!=1:return
    return dict(branches=branches,leds=wiring['leds'],group=group[0])
