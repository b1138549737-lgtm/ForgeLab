"""Conservative row alignment for a single pair of horizontal direction labels."""
def directions(doc,parts):
    marks={}
    for kind,_,b in doc:
        if kind!='STRING' or b.get('layerId')!=3:continue
        text=(b.get('text') or '').strip()
        if text not in ('正向','反向'):continue
        if (text in marks or b.get('angle') or b.get('mirror') or
                b.get('origin')!='LEFT_BOTTOM'):return
        h=b.get('fontSize')
        if not isinstance(h,(int,float)) or not 5<=h<=120:return
        marks[text]=(b['x'],b['y']+h/2,h,len(b['text']))
    if len(marks)!=2:return
    # Use electrical candidates first. Other resistors often occupy the same row.
    from collections import defaultdict
    nodes=defaultdict(list)
    for ref,p in parts.items():
        nets=set(p.get('pins',{}).values())
        if p['layer']!=1 or not ref.startswith('R') or len(nets)!=2:continue
        inputs=nets & {'IN1','IN2'}
        if len(inputs)!=1 or not p.get('value60'):continue
        node=next(iter(nets-inputs))
        if node and node.startswith('$'):
            nodes[node,p['value60']].append((ref,next(iter(inputs))))
    pairs=[{r for r,_ in group} for group in nodes.values()
           if len(group)==2 and {n for _,n in group}=={'IN1','IN2'}]
    if len(pairs)!=1:return
    candidates={}
    for name,(x,y,h,length) in marks.items():
        hits=[]
        for ref,p in parts.items():
            if ref not in pairs[0]:continue
            u,v=p['xy']
            if abs(y-v)<.65*h and -4*h<=u-x<=(length+4)*h:
                hits.append(ref)
        if len(hits)!=1:return
        candidates[hits[0]]=(name,x,y,h)
    if len(candidates)==2:
        for ref,(name,x,y,h) in candidates.items():
            parts[ref]['row61']=name
            parts[ref]['mark61']=[x,y,h]
