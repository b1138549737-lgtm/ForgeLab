"""Local comparison of connectors within a single EDA export. Never infer cable face."""
import re


def _port(ref, part):
    sch = part.get('sch') or {}
    model = sch.get('model', '')
    if not re.fullmatch(r'(?:FPC|FFC|J|CN|CON)\d+', ref, re.I):
        return
    if not re.match(r'(FPC|FFC)\d', ref, re.I) and not re.search('FPC|FFC', model, re.I):
        return
    pins = {str(n): net for n, net in part['pins'].items() if net}
    if not 2 <= len(pins) <= 60 or set(pins) != {str(n+1) for n in range(len(pins))}:
        return
    names = [str(pins[str(i+1)]) for i in range(len(pins))]
    if any(len(s)>70 for s in names):
        return
    return dict(ref=ref, model=model[:80], side={1:'顶面',2:'底面'}.get(part.get('layer'),'待核'),
                matched=len(part.get('matched',{})), signals=names)


def _compare(a,b):
    def score(other):
        return [i for i,(x,y) in enumerate(zip(a,other),1)
                if x == y and not x.startswith(('$','Net-'))]
    direct,reverse=score(b),score(b[::-1])
    best=max(len(direct),len(reverse))
    # Repeated ground alone is not evidence of a mapping.
    hits=direct if len(direct)>len(reverse) else reverse
    if best<2 or len({a[i-1] for i in hits})<2 or len(direct)==len(reverse):
        return None
    return dict(reverse=len(reverse)>len(direct),directCount=len(direct),
                reverseCount=len(reverse),hits=hits)


def attach(boards, current, links):
    for row in links:
        part=current['parts'][row['ref']]
        sch=part.get('sch') or {}
        model=sch.get('model','')
        if not row['issue'] and row['linked'] and re.fullmatch('[a-zA-Z][a-zA-Z0-9.-]{2,36}',model):
            from src.agent_lab.manual_lookup import locate
            if locate(model):
                row['manual70']=model
        if len(boards)>24 or current.get('duplicates62') or part.get('conflicts'):
            continue
        left=_port(row['ref'],part)
        if not left:
            continue
        candidates=[]
        for board in boards:
            if board is current or board.get('duplicates62') or board['pcb']==current['pcb']:
                continue
            for ref,item in board['parts'].items():
                right=_port(ref,item)
                if not right or len(left['signals'])!=len(right['signals']) or item.get('conflicts'):
                    continue
                result=_compare(left['signals'],right['signals'])
                if result:
                    candidates.append(dict(**result,left=left,right=right,board=board['pcb'][:80]))
                    if len(candidates)>1:
                        break
            if len(candidates)>1:
                break
        if len(candidates)==1:
            row['pair70']=candidates[0]
        elif candidates:
            row['ambiguous70']=True


def brief(pair):
    """Summary for the preview. Never include raw net names or a project path."""
    hits=pair['hits']
    n=len(pair['left']['signals'])
    return dict(count=n,reverse=pair['reverse'],hits=hits,
                unknown=[i for i in range(1,n+1) if i not in hits],
                matched=[pair[k]['matched'] for k in ('left','right')])


def manual(model):
    from src.agent_lab.manual_lookup import read, locate
    if not locate(model):
        return {}
    report=read(model)
    rows=report.get('snippets') or []
    pin_page = next((page for page,text in rows[1:] if re.search(r'pin (?:description|functions|definitions|layout)', text, re.I)), None)
    return dict(status=report['status'],domain=report['url'].split('/')[2],
                pages=[x[0] for x in rows],lines=[x[1][:180] for x in rows],
                pinPage=pin_page, modelPage=rows[0][0] if rows else None)
