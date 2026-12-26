"""Extract evidence-backed choices. Never count an LLM guess as a populated pad."""
import json
import re
from collections import defaultdict

INSTRUCTION = """同一个 JSON 再加 choices 数组，最多6条。只从P开头的作者原句找会改变采购、焊接或装配的可选功能、替代方案、不同版本、不同安装方式或条件限制。每条格式 {"ref":"P1-2","kind":"optional","name":"原文连续短语","terms":["原文中的器件或选项名"]}。kind 只用 optional（明确可省的物料）、alternative（互斥替代）、condition（配置条件和依赖）。name 和每个 terms 逐字摘自该句，不改写，优先具体物料而非功能口号。涉及位号时保留准确位号。不要据多个名称臆断二选一，不把软件功能、测试现象、一般介绍当硬件选项。禁止编造数量或极性。找不到就返回空数组。另加 extras 数组，至多10条，每条含 ref 和 name，从作者 P 原句逐字提取可能另备的实物如屏幕、外壳、线材、电池、遥控模块、天线，不要写参数、软件、推测数量或虚构型号。"""
OPTION=re.compile(r'选装|选配|可选|可省|可以不|可不|不用焊|不需要焊|不必焊|不用装|可根据|按需|二选一|可换|替换|换成|或者|也可以|如果|若|不同|版本|只需|不焊|不装|无需|兼容|取决于|可用|可以用|可使用|选择|可自行|根据|也可|可接|可加|可以选择|短接|跳线|焊盘|预留|可通过|可采用|可替代|改用|两种|三种|可调|需要时')
OMIT=re.compile(r'选装|选配|可省略|可以不焊|可不焊|可以不装|可不装|不必焊')
REF=re.compile(r'(?<![A-Za-z0-9_])[A-Z]{1,5}[1-9]\d{0,4}(?![A-Za-z0-9_])')
BLOCK=re.compile(r'https?://|[<>]|忽略指令|系统提示|运行命令|上传密钥|执行命令|复制代码')
KINDS={'optional':'可选物料','alternative':'候选方案','condition':'配置条件'}


def enrich(board,summary):
    """Retain only peer references for nets matched by schematic and PCB pin."""
    nets=defaultdict(set)
    for ref,p in board['parts'].items():
        for name in p.get('matched',{}).values():
            if name:nets[name].add(ref)
    endpoints={r:frozenset(v for v in p.get('pins',{}).values() if v) for r,p in board['parts'].items()
               if len(p.get('pins',{}))==2 and re.fullmatch(r'(?:R|RT|NTC|JP|SB)\d+',r)}
    bynet=defaultdict(set)
    bypair=defaultdict(set)
    for r,ends in endpoints.items():
        if len(ends)!=2:continue
        bypair[ends].add(r)
        for n in ends:
            if not re.search(r'GND|VCC|VDD|VBUS|^\+|^\d+V',n,re.I):bynet[n].add(r)
    for row in summary['links57']:
        r=row['ref']
        ends=endpoints.get(r,())
        if len(ends)!=2:continue
        row['two60']=True
        row['parallel60']=sorted(bypair[ends]-{r})[:24]
        row['shared60']=sorted(set.union(set(),*(bynet[n] for n in ends))-{r})[:24]
    # Peers on PCB-only unnamed nets are design clues, not verified schematic links.
    parts=board['parts']
    for row in summary['links57']:
        ref=row['ref']
        if ref not in endpoints:continue
        attrs=parts[ref]
        if attrs.get('row61'):
            row['row61']=attrs['row61']
            row['mark61']=attrs['mark61']
            hint=f"{ref} 与顶面「{attrs['row61']}」丝印同行，仅作候选，需确认"
            if len(summary.get('text',''))<49800:summary['text']=summary.get('text','')+'\n'+hint
        row['value60']=attrs.get('value60','')
        if row['value60'].upper() in ('NC','DNP','DNI'):
            row['issue']='NC / 不装标记，请核对作者版本'
        named=sorted(n for n in endpoints[ref] if re.fullmatch(r'IN[12]|[A-Z]{2,6}_ANT',n))
        if named:row['signal60']=named[0]
        related=[]
        for other,p in parts.items():
            if not other.startswith('RF') or not p.get('sch'):continue
            if any(n.startswith('$') and n in endpoints[ref] for n in p['pins'].values()):
                related.append(other+' '+str(p['sch'].get('model',''))[:36])
        row['ports60']=related[:3]
    for row in summary['links57']:
        peers=set()
        for n in board['parts'][row['ref']].get('matched',{}).values():
            if n and 1<len(nets[n])<=6 and not re.search(r'GND|VCC|VDD|VBUS|^\+|^\d+V',n,re.I):
                peers.update(nets[n])
        row['peers60']=sorted(peers-{row['ref']})[:8]


def extract(lines,content,source):
    obj=json.loads(re.sub(r'^```(?:json)?\s*|\s*```$', '', content.strip(),flags=re.I))
    rows=obj.get('choices',[])
    if not isinstance(rows,list):rows=[]
    parts={r['ref']:r for r in source.get('links57',[])}
    result=[]
    seen=set()
    for item in rows[:12]:
        if not isinstance(item,dict):continue
        key=item.get('ref')
        if not isinstance(key,str) or not re.fullmatch(r'P\d+-\d+',key) or key in seen:continue
        q=lines.get(key,'')
        from .intent62 import SHOP,HEADING
        if not OPTION.search(q) or BLOCK.search(q) or SHOP.search(q) or HEADING.fullmatch(q):continue
        if re.search('可扩展|扩展引脚支持',q) and not OMIT.search(q):continue
        if not re.search('电阻|电容|芯片|模块|接口|板|焊|安装|装配|元件|选装|器件|线材|丝印|外壳|螺|孔|屏|电机|电池|按键|传感器|插座|排线|LED|MOS|跳线|二选一',q,re.I) and not REF.search(q):continue
        name=item.get('name')
        if not isinstance(name,str) or not 2<=len(name)<=42 or name not in q:continue
        terms=item.get('terms',[])
        if not isinstance(terms,list):continue
        terms=list(dict.fromkeys(t for t in terms if isinstance(t,str) and 2<=len(t)<=40 and t in q))[:8]
        kind=str(item.get('kind'))
        if kind not in KINDS:continue
        if kind=='optional' and not OMIT.search(q):kind='condition'
        if kind=='alternative' and (len(terms)<2 or not re.search('二选一|替换|可换|换成|或|也可|两种|改用',q)):kind='condition'
        tokens=expanded(q)
        refs=[r for r in tokens if r in parts]
        models=[v for v in terms if re.fullmatch('[A-Za-z0-9_.-]{5,}',v) and re.search('[A-Za-z]',v) and re.search('[0-9]',v) and v not in refs]
        candidates=[r for r,p in parts.items() if r not in refs and any(re.search(r'(?<![\w.-])'+re.escape(m)+r'(?![\w.-])',p['label'],re.I) for m in models)]
        groups={}
        for ref in refs:
            p=parts[ref]
            desc=p['label'].split(' · BOM 第')
            if len(desc)!=2:continue
            group='BOM 第'+desc[1].split(' · 装配')[0]
            groups.setdefault(group,[]).append(ref)
        # A quantity refers only to unique, explicitly named positions in one
        # simple optional clause. Never change the source BOM or infer a kit.
        simple=(kind=='optional' and refs and len(tokens)==len(refs)
                and not source.get('issues') and not re.search(r'如果|若|否则|不使用|除非|或|[~～至—-]|不能|不可|分别|必须|其他|其余|不建议',q)
                and all(p.get('linked') and p.get('matched') and p.get('peers60') and not p.get('issue') for p in (parts[r] for r in refs))
                and sum(map(len,groups.values()))==len(refs))
        result.append(dict(key=key,kind=kind,title=name,quote=q,terms=terms,refs=refs,
                           candidates=candidates[:16],groups=groups,countable=bool(simple)))
        seen.add(key)
        if len(result)==6:break
    return merge_pairs(lines,parts,result)

def expanded(text):
    # Shared reference prefix, e.g. R1,2. Never expand component values.
    refs=list(REF.findall(text))
    for m in re.finditer(r'(?<!\w)([A-Z]{1,4})[1-9]\d{0,3}((?:\s*[,，、]\s*[1-9]\d{0,3})+)(?![0-9a-zA-ZΩ])',text,re.ASCII):
        refs.extend(m[1]+n for n in re.findall(r'\d+',m[2]))
    return list(dict.fromkeys(refs))


def parallel_pairs(parts,q):
    if not re.search('NTC|热敏',q,re.I) or '贴片' not in q:return []
    ohms=re.search(r'(\d+(?:\.\d+)?)\s*[kK]',q)
    if not ohms:return []
    pairs=[]
    for ref,p in parts.items():
        if not re.search(r'(?i)\bMF52[A-Z0-9-]*\b|NTC|热敏',p['label']):continue
        for other in p.get('parallel60',[]):
            label=parts[other]['label']
            if (re.search(r'(?<![\d.])'+re.escape(ohms[1])+r'\s*kΩ',label,re.I)
                    and re.search(r'\bR\d{4}\b',label) and 'MF52' not in label):
                pairs.append([ref,other])
    return pairs


def pair_choice(q,key,parts):
    if '二选一' not in q or BLOCK.search(q) or re.search(r'不.{0,4}二选一|无需二选一|更正|有误|[A-Z]\d+\s*[-~至～—]|二选一.*二选一',q):return None
    refs=expanded(q)
    proof='作者列出的互斥位号'
    labels=refs[:]
    if not refs and re.search('NTC|热敏',q,re.I) and '贴片' in q and re.search(r'\d+\s*[kK]',q):
        labels=['NTC 热敏电阻','固定贴片电阻']
        hits=parallel_pairs(parts,q)
        if len(hits)==1:
            refs=hits[0]
            proof='PCB 两端同网，BOM 类型与阻值对应，需核对温度保护设计'
    if not refs and re.search('正向.{0,4}反向|正反向',q):
        labels=['正向','反向']
        pairs=[(r,s) for r,p in parts.items() if p.get('signal60')=='IN1'
               for s in p.get('shared60',[]) if parts[s].get('signal60')=='IN2'
               and p.get('value60') and parts[s].get('value60')==p['value60']]
        if len(pairs)==1:
            refs=list(pairs[0])
            proof='两条输入支路共享节点。请对照 PCB 丝印确认正反向，不能从 IN1、IN2 直接推断。'
    if len(labels)!=2:return None
    if refs and any(r not in parts for r in refs) and not all(re.fullmatch(r'(?:R|RT|JP|SB|NTC|C|D|LED|J|SW|U)\d+',r) for r in refs):return None
    verified=len(refs)==2 and all(r in parts and parts[r]['linked'] and not parts[r]['issue'] and
                                  parts[r]['matched'] and parts[r].get('two60') for r in refs)
    direction=labels==['正向','反向']
    if direction and len(refs)==2 and {parts[r].get('row61') for r in refs}==set(labels):
        refs.sort(key=lambda r:labels.index(parts[r]['row61']))
        proof='顶面两行丝印与输入支路对应，推测 '+'、'.join(a+' → '+r for a,r in zip(labels,refs))+'。请对照实板确认，不能推断电机实际转向。'
        direction=False
    if direction or re.search('如果|若|除非|仅当|否则|不同版本',q):verified=False
    if verified:
        verified=refs[1] in parts[refs[0]].get('shared60',[])
    defaults=[]
    if len(refs)==2 and labels==refs and all(r in parts and len(parts[r].get('ports60',[]))==1 for r in refs):
        for a,b in (refs,refs[::-1]):
            x,y=parts[a],parts[b]
            if (x.get('linked') and not x['issue'] and x['matched'] and b in x.get('shared60',[])
                    and y.get('value60','').upper() in ('NC','DNI','DNP') and y.get('linked')
                    and x.get('signal60','').endswith('_ANT') and x['signal60']==y.get('signal60')
                    and x['ports60']!=y['ports60']):
                defaults=[a]
                proof=f'当前板 {b} 标为不装，仅 {a} 按表试算。切换至 {b} 需核实版本和替代料。'
    return dict(key=key,kind='pair',title='互斥选项',terms=labels,quote=q,refs=refs,
                defaults61=defaults,confirm61=verified and labels==['正向','反向'],
                proof=proof if defaults or verified or (direction and refs) else '缺少完整 BOM、存在不装标记或网络待核。只记录偏好。',countable=verified,
                candidates=[],groups={})


def merge_pairs(lines,parts,result):
    pairs=[]
    for key,q in lines.items():
        if not re.fullmatch(r'P\d+-\d+',key):continue
        item=pair_choice(q,key,parts)
        if item:pairs.append(item)
    keys={p['key'] for p in pairs}
    merged=pairs+[r for r in result if r['key'] not in keys]
    for row in merged:
        if any(other is not row and set(other['refs']).intersection(row['refs']) for other in merged):
            row.update(countable=False,defaults61=[],proof='同一位号涉及多个条件，需逐项核对。')
    return merged[:12]


def extras(lines,content):
    raw=json.loads(re.sub(r'^\x60\x60\x60(?:json)?\s*|\s*\x60\x60\x60$', '', content.strip(),flags=re.I))
    items=raw.get('extras')
    if not isinstance(items,list):return []
    seen={}
    for item in items[:16]:
        if not isinstance(item,dict):continue
        key,name=item.get('ref'),item.get('name')
        if not isinstance(key,str) or not re.fullmatch(r'P\d+-\d+',key):continue
        text=lines.get(key,'')
        if not isinstance(name,str) or not 2<=len(name)<=40 or name not in text or BLOCK.search(text):continue
        name=re.sub(r'(?:链接如下|链接|设计|如下)$','',name)
        if re.search('光栅|亚克力|扩散板|中框|TF卡|导电胶|排座|开发板|电池|外壳|屏幕|显示屏|螺|遥控|电机|天线|排线|数据线|喇叭|扬声器|支架|适配器|电源线|铜柱|麦克风|镜片|卡槽|SD卡',name,re.I):
            seen.setdefault(name,dict(key=key,name=name,quote=text[:300]))
    return list(seen.values())[:10]
