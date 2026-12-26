"""Report observed source boundaries, never infer completeness from a successful request."""


def seed(lib):
    # Keep a bounded prompt, sample each source family before adding the remainder.
    buckets = {}
    for key in lib.blocks:
        buckets.setdefault(key[0], []).append(key)
    result = {}
    room = 11000
    order = list(dict.fromkeys(['M','K','E','S','P','T','A','R','D','W',*buckets]))
    for key in buckets.pop('M',[]):
        if len(lib.blocks[key])<=room:
            result[key]=lib.blocks[key]
            room-=len(lib.blocks[key])
    for i in range(max(map(len,buckets.values()),default=0)):
        for prefix in order:
            keys = buckets.get(prefix, [])
            if i < len(keys):
                key = keys[i]
                text = lib.blocks[key]
                if len(text) <= room:
                    result[key] = text
                    room -= len(text)
    return result


def coverage(lib, result=None):
    result = result or {}
    passes = result.get('passes', [])
    read = [set(p.get('read',[])) if not p.get('failure') else set() for p in passes]
    labels = dict(E='工程导出',P='正文',T='网页表格',A='附件',S='用户补充',W='动态页',R='资源信息',D='工程或目录')
    rows = []
    visible=set(lib.blocks)
    if getattr(lib,'interactive',False):
        visible.discard('W1')  # Internal confirmation, not a second copy of the page.
    for key, text in lib.blocks.items():
        if key not in visible:
            continue
        stages = [name for name,keys in zip(('采购','制作'),read) if key in keys]
        rows.append(f"{key} {labels.get(key[0],'工具资料')} · {'、'.join(stages) or '未确认送达'} · {text[:65]}")
    files = list(getattr(lib,'file_report',[]))
    inventory = list(getattr(lib,'inventory',[]))
    external = list(getattr(lib,'external',[]))
    resources = result.get('resources',{})
    for group in ('仓库','可读文件'):
        for key,name in resources.get(group,{}).items():
            if key not in lib.blocks:
                external.append(f'{key} {name}')
    from .depth import gaps
    from .review import RISK
    import re
    hazards=any(re.search(r'辉光管|辉光钟|高压电源|市电|170\s*V',v,re.I)
                for k,v in lib.blocks.items() if k.startswith(('P','D','A')))
    questions=[[] for _ in range(7)]
    for item in result.get('missing',[]):
        if not item or RISK.search(item):
            continue
        for i,term in ((3,'物料|采购|料号|BOM|封装|数量'),(2,'Gerber|打样|层数|板厚|制板'),
                       (5,'固件|烧录|下载器|编译|源码|驱动'),(4,'外壳|焊接|装配|打印'),
                       (1,'设计图|工程|原理图|PCB'),(6,'验收|测试|验证')):
            if re.search(term,item,re.I):
                break
        else:
            i=0
        if item not in questions[i]:
            questions[i].append(item)
    boards=[]
    for entry in getattr(lib,'board_index',[]):
        roles=[role for p in passes for role in p.get('roles',[]) if role['tag']==entry['tag']]
        specific=[r for r in result.get('board_review',[]) if r['tag']==entry['tag']]
        boards.append(dict(entry,roles=specific or roles))
    return dict(selection=getattr(lib,'selection_notes',[]),boards=boards,conditions=getattr(lib,'conditions',[]),questions=questions,hazard=hazards,search=getattr(lib,'search_log',[]),weak=gaps(lib),total=len(rows),sent=len(set().union(*read)&visible),
                partial=lib.partial,rows=rows,files=list(dict.fromkeys(files+inventory)),
                links=external,images=getattr(lib,'image_count',None),
                missing=[g['name'] for g in getattr(lib,'gaps',[])],
                failed=[name for name,p in zip(('采购','制作'),passes) if p.get('failure')])
