"""Link visible steps to source rows, never infer compatibility or wiring."""
import re
from src.agent_lab.review import RISK, safe_item

STAGE={'版本':0,'采购':0,'制板':1,'加工':1,'教程':1,'装配':2,'软件':3,'烧录':3,'验收':4}
GATES=('对照板版和原表确认选型、替代条件与数量。','向作者确认制板或结构文件版本与加工要求。',
       '先取得装配图，核对器件方向和装配次序。','先确认目标芯片、固件版本与作者的操作说明。','请向作者确认预期现象与验收条件。')


def match_rows(boms,text):
    # Compare complete identifiers only. A revision or a package is not a part.
    ids=set(re.findall(r'(?i)[a-z0-9][a-z0-9_+-]*(?:\.[a-z0-9]+)*',text.upper()))
    hits=[]
    for i,b in enumerate(boms):
        for j,row in enumerate(b['bom']):
            model,code,refs=(str(row[n]).strip().upper() for n in (1,4,6))
            keys={v for v in (model,code) if len(v)>=4 and re.search('[A-Z]',v) and re.search('[0-9]',v)}
            keys.update(re.findall(r'(?<![A-Z0-9-])[A-Z]{1,4}[0-9]+(?![A-Z0-9-])',refs))
            names=[v.strip() for v in (row[0],row[2]) if len(v.strip())>=3 and re.search('[一-龥]',v)]
            whole=any(re.search(r'(?<![a-zA-Z0-9])'+re.escape(n)+r'(?![a-zA-Z0-9])',text) for n in names)
            if keys & ids or whole:
                hits.append([i,j])
    return hits


def classify(item):
    if safe_item(item):
        return '原文'
    text=item['task']
    if item['area']=='烧录' or RISK.search(text) or re.search('以.{0,30}为准|忽略版本|优先相信',text):
        return '操作或冲突'
    if RISK.search(item['quote']) and re.match('^(?:先)?(?:核对|确认|查找|查看|记录|检查|下载前核对)',text):
        from src.web_intake.plan import _safe_advice
        try:
            _safe_advice(text,item['quote'])
        except ValueError:
            pass
        else:
            return '隐藏引文'
    return '证据或格式'


def assemble(base,result):
    boms=[x for x in base[0] if 'bom' in x]
    extra=[[] for _ in base]
    held=[set() for _ in base]
    seen=set()
    for item in result['evidence']:
        idx=STAGE[item['area']]
        if re.search(r'补焊|重焊|返修|飞线|短接',item['task']):
            if 'repair' not in seen:
                extra[idx].append(dict(name='先排查故障原因，暂停返修',hold=True,
                    source='排查线索 · '+item['ref'],text='记录症状，断电后核对接口、焊点近照与原理图。未确认原因前不要改动电路。'))
                seen.add('repair')
            continue
        reason=classify(item)
        quote=item['quote']
        links=match_rows(boms,quote)
        if reason not in ('原文','隐藏引文'):
            # Keep the source row or artifact only, never reuse rejected instructions.
            key=(idx,tuple(tuple(v) for v in links))
            if links and idx in (0,1,2) and item['ref'].startswith('A') and key not in seen:
                seen.add(key)
                extra[idx].append(dict(name=('对照原表确认选型和用量','加工前核对尺寸和数量','装配前核对位号和规格')[idx]
                    +' · '+', '.join(f'表{i+1} 第{j+1}项' for i,j in links[:3]),
                    text='仅保留引文能定位的表项。用途和配套关系还需对照图纸。',
                    source='表项核对 · '+item['ref'],links=links,recovered=True))
            elif re.fullmatch(r'[\w .()（）-]{1,85}\.(?:stl|3mf|step|hex|bin|uf2|zip)',quote,re.I) and quote not in seen:
                seen.add(quote)
                where=3 if quote.lower().endswith(('.hex','.bin','.uf2')) else 1
                extra[where].append(dict(name='向作者核对文件适用版本 · '+quote,
                    text='仅确认资料提到文件名，内容与版本未验证。',source='文件线索 · '+item['ref'],recovered=True))
            held[idx].add(item['ref'])
            continue
        if item['task'] in seen:
            continue
        seen.add(item['task'])
        extra[idx].append(dict(name=item['task'],area=item['area'],source=('补充线索 · ' if item['ref'].startswith('S') else 'AI · ')+item['ref'],ai=True,links=links,
            hold=item['ref'].startswith('S'),
            text=quote if reason=='原文' else '原文包含操作信息，请回到原资料复核。'))
    for i,refs in enumerate(held):
        if refs:
            extra[i].append(dict(name=GATES[i],source='待核对 · '+', '.join(sorted(refs)),
                text='这些资料含操作、冲突或尚未核实的细节。未确认前请暂停相关步骤。',hold=True))
    return [[x for x in group if x.get("design")]+(boms if i==0 else [])+extra[i]+[x for x in group if "bom" not in x and not x.get("design")]
            for i,group in enumerate(base)]
