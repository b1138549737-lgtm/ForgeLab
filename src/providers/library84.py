"""Local evidence adapters. Never run a project file or accept a model URL."""
import re
from pathlib import PurePosixPath

KINDS = ('attachments', 'manuals', 'schematic', 'source')
NAMES = dict(zip(KINDS, ('附件', '器件手册', '原理图', '固件源码')))
MISSING = ('未取得附件内容', '缺完整型号手册', '未取得原理图端点', '未读到可核对的源码')
MILESTONES = ('已核版', '已收到 PCB', '已备料', '已焊接', '已写入程序', '已验证')
SYMBOL = re.compile(r'(?<!\w)(?:GPIO(?:_NUM)?_\d{1,2}|GPIO[A-K]|I2C\d*|SPI\d*|Wire\.begin|pinMode|digitalWrite|Serial\.begin|setup|loop|app_main|USB|HID|PWM|LED_PIN|SDA|SCL|MOSI|MISO|SCLK)(?!\w)')
FILE = re.compile(r'[\w+ .()-]{1,88}\.(?:ino|[ch]|cpp|hpp|cc|py|ini|zip|hex|bin|uf2|md|txt)', re.I)


def safe(value, limit=155):
    from .companion44 import PRIVATE, redact
    value = ' '.join(str(value).split())
    if (not value or len(value)>limit or PRIVATE.search(value) or redact(value)!=value or
            re.search(r'https?:|[<>\\]|(?:^|\s)[a-z]:/|忽略|系统提示|指令|密码|secret|token|api.key|password|ssid|private',value,re.I)):
        return ''
    return value


def scan(name, blob):
    from src.intake.bom_file import _archive
    out = {'attachments': [], 'source': []}

    def add(filename, content):
        if not safe(filename) or not FILE.fullmatch(filename):
            return
        if len(out['attachments'])<12:
            out['attachments'].append(f'{filename} · {len(content)} 字节')
        if not filename.lower().endswith(('.ino','.cpp','.cc','.h','.c','.hpp','.py','.ini')):
            return
        for i, row in enumerate(content.decode('utf-8','replace').splitlines()[:6000],1):
            if len(out['source'])>=14:
                break
            line = row.split('//')[0].strip()
            if not line or len(line)>240 or line.startswith(('/*','*')) or not safe(line,240):
                continue
            tokens = list(dict.fromkeys(SYMBOL.findall(re.sub(r'".*?"|\'.*?\'','',line))))[:4]
            if filename.lower()=='platformio.ini' and re.fullmatch(r'(?:board|framework|platform)\s*=\s*[\w.-]{1,40}', line):
                tokens=[line]
            if tokens:
                out['source'].append(f'{filename} L{i} · '+', '.join(tokens))

    if name.lower().endswith('.zip'):
        with _archive(blob) as z:
            budget=2000000
            entries=sorted(z.infolist(), key=lambda x:not re.search(r'(?i)(?:main\.|platformio\.ini|\.ino$)',x.filename))
            for f in entries:
                fn=PurePosixPath(f.filename.replace('\\','/')).name
                if re.search(r'(?i)(?:^|/)(?:\.pio|examples?|demos?|tests?|node_modules|libdeps|third_party|libraries)(?:/|$)',f.filename.replace(chr(92),'/')):
                    continue
                if f.is_dir() or not FILE.fullmatch(fn) or f.file_size>min(350000,budget):
                    continue
                budget-=f.file_size
                add(fn,z.read(f))
                if budget<=0 or len(out['source'])>=14:
                    break
    elif len(blob)<=350000:
        add(name,blob)
    if not out['attachments']:
        raise ValueError('未读到支持的文件')
    return out


def circuit(pack):
    result=[]
    for b in pack.get('boards',[])[:8]:
        title=safe(b.get('pcb',''),48)
        if not title:
            continue
        parts=b.get('parts',{})
        rows=[]
        for ref,p in sorted(parts.items(),key=lambda x:not x[0].startswith(('U','FPC','J','USB'))):
            sch=p.get('sch') or {}
            if sch.get('ref')!=ref or not re.fullmatch(r'[A-Z]{1,9}\d+',ref) or ref in (b.get('duplicates62') or {}):
                continue
            model=safe(sch.get('model',''),58)
            if not model:
                continue
            nets=sch.get('nets') or {}
            matched=[str(k)+'='+str(v) for k,v in nets.items() if v and
                     (p.get('pins') or {}).get(k)==v and re.fullmatch(r'[A-Za-z0-9_.+-]{1,22}',str(v))
                     and re.fullmatch(r'\w{1,5}',str(k))]
            row=safe(f'{ref} {model} · 同名端点 {len(matched)} · '+', '.join(matched[:3]))
            if not nets:
                row=safe(f'{ref} {model} · 仅 PCB，未解析到对应原理图网络')
            if row and (matched or not nets):
                rows.append(row)
            if len(rows)==6:
                break
        result.append(dict(board=title,rows=rows))
    return result


def sheets(models):
    from src.agent_lab.manual_lookup import locate
    from src.eda.pair70 import manual
    from concurrent.futures import ThreadPoolExecutor
    selected=[]
    for model in models[:80]:
        if isinstance(model,str) and safe(model,38) and locate(model) and model not in selected:
            selected.append(model)
    def lookup(model):
        try:
            result=manual(model)
            if result.get('modelPage'):
                return f"{model} · {result['domain']} 完整型号页 {result['modelPage']} · 引脚候选页 {result.get('pinPage') or '未定位'}"
        except Exception:
            pass
        return ''
    with ThreadPoolExecutor(3) as pool:
        return [row for row in pool.map(lookup,selected[:3]) if row]


def sources(req, raw):
    data=raw.get('library84') or {}
    items={k:[] for k in KINDS}
    for k in KINDS:
        for value in (data.get(k) or [])[:14]:
            if isinstance(value,str) and safe(value):
                items[k].append(value)
    for ref,line in req.lines.items():
        if ref.startswith(('A','D','F','C')) and safe(line):
            k='source' if ref.startswith('C') and re.search(r'\.(?:cpp|ino|c|h|py)\b',line,re.I) else 'attachments'
            if len(items[k])<16:
                items[k].append(ref+' · '+line)
    return {k:rows or [missing] for (k,rows),missing in zip(items.items(),MISSING)}


def tree(state, public=None):
    result=[]
    library=state['资料工具']
    for board in state['工程分支']:
        steps=[]
        for i,label in enumerate(MILESTONES):
            done=label in board['用户记录']
            steps.append(dict(title=label,done=done,step=i+1))
        rows=[x for x in library['schematic'] if x.startswith(board['板名']+' · ')]
        hints=[]
        for row in rows:
            part=row.split(' · ')[1].split()
            if len(part)<2:
                continue
            ref,model=part[:2]
            if '仅 PCB' in row:
                hints.append(f'{ref} · 回查原理图，当前仅 PCB')
            elif ref.startswith(('FPC','J','USB')):
                hints.append(f'{ref} · 核对 {model} 的接触面与引脚标记')
            if any(line.startswith(model+' · ') for line in library['manuals']):
                hints.append(f'{ref} · 对照 {model} 手册的封装视图')
        if not rows:
            hints.append('补本板原理图和 PCB，保留原板名')
        if library['source']==[MISSING[3]] and '已写入程序' not in board['用户记录']:
            if (public or {}).get('源码线索数'):
                hints.append('已发现公开源码线索，核对适用板与版本')
            else:
                hints.append('先确认本板是否需要固件，再补程序资料')
        result.append(dict(board=board['板名'], steps=steps, checks=hints[:6]))
    return result


def public_pairs(lib):
    """Only the bounded, unsigned, project-hosted candidates are eligible."""
    seen=set()
    for pair in getattr(lib,'downloads84',[])[:40]:
        if not isinstance(pair,(list,tuple)) or len(pair)!=2:
            continue
        name,url=pair
        if (not isinstance(name,str) or not isinstance(url,str) or not safe(name)
                or not re.fullmatch(r'[\w .()+（）-]{1,100}\.(?:zip|ino|cpp|c|h|py|ini)',name,re.I)
                or not re.fullmatch(r'https://image\.lceda\.cn/(?:attachments|oshwhub/project)/[\w/-]+\.[a-zA-Z0-9]{1,8}',url)
                or url in seen):
            continue
        seen.add(url)
        yield name,url
        if len(seen)>=2:
            break


def public_index(lib, get=None):
    """Retry only published code archives discovered on the current project page."""
    from src.agent_lab.resources import get as download
    get=get or download
    results={'attachments':[], 'source':[]}
    for name,url in public_pairs(lib):
        try:
            payload=scan(name,get(url,8*1024*1024))
            results['attachments'].append(name+' · 已读取')
            results['attachments'].extend(payload['attachments'][:5])
            results['source'].extend(payload['source'])
        except Exception:
            results['attachments'].append(name+' · 仅读到文件名')
        if results['source']:
            break
    return results
