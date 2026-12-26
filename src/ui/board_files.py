"""Inventory public project artifacts. Never infer a fabrication or flash pass."""
import re
from pathlib import PurePosixPath
from src.intake.bom_file import _archive
from src.agent_lab.reader import cleaned

def versions(name):
    name=re.sub(r'(?i)(打印|外壳|主板|扩展板)(?=\d+\.\d+)',r'\1v',name)
    return list(dict.fromkeys(re.findall(r'(?i)(?<![a-z])(?:ver(?:sion)?|rev|v)[. _-]?(\d+(?:\.\d+){0,3})(?![\d.]\d)',name)))

def kind(name):
    if re.search(r'(?i)\.(hex|bin|uf2|elf)$',name):
        return '固件'
    if re.search(r'(?i)ger?ber|打板|制板|光绘|gebr',name):
        return '制板'
    if re.search(r'(?i)bom|物料|采购',name):
        return '物料'
    if re.search(r'(?i)\.(eprj3?|kicad_pcb|pcbdoc|schdoc|pro)$|工程|原理图',name):
        return '设计资料'
    if re.search(r'(?i)外壳|模型|打印|\.stl$',name):
        return '结构'
    return '待分类'

def readable(name):
    try:
        return name.encode('cp437').decode('gbk') if re.search('[─-╿░-▓]',name) else name
    except UnicodeError:
        return name

def inspect_zip(name,blob):
    groups={}
    with _archive(blob) as z:
        for member in z.infolist():
            if member.is_dir() or not member.file_size:
                continue
            path=PurePosixPath(member.filename.replace('\\','/'))
            ext=path.suffix.lower()
            tag={'.gtl':'顶铜','.gbl':'底铜','.gko':'板框','.gm1':'机械层','.drl':'钻孔','.xln':'钻孔',
                 '.gts':'顶阻焊','.gbs':'底阻焊','.gto':'顶丝印','.gbo':'底丝印','.gbr':'Gerber'}.get(ext)
            if ext=='.art':
                tag='ART层用途待核'
            if ext=='.txt' and member.file_size<=2*1024*1024 and len(groups)<32:
                with z.open(member) as stream:
                    if stream.read(48).lstrip().startswith(b'M48'):
                        tag='钻孔'
            if tag:
                groups.setdefault(str(path.parent),set()).add(tag)
    return [(cleaned(readable(k)) if k!='.' else '根目录',sorted(tags)) for k,tags in groups.items()][:12]

def inventory(lib,raw):
    rows=[]
    lib.packages={}
    lib.firmware=[]
    lib.board_tasks=[]
    for design in raw.get('designs',[])[:12]:
        rows.append('原页设计入口 · '+cleaned(design)[:90]+'（尚未下载工程）')
    for name,_ in raw.get('downloads',[])[:40]:
        label=cleaned(name)[:160]
        cat=kind(label)
        if not label or (cat=='待分类' and not name.lower().endswith('.zip')):
            continue
        rows.append(cat+' · '+label+' · '+('文件名标记 '+' / '.join(versions(label)) if versions(label) else '版本未知')+' · 仅文件名')
    lib.inventory=rows

def record(lib,name,blob,nested=False):
    if not name.lower().endswith('.zip'):
        return
    if not nested:
        with _archive(blob) as z:
            inner=[f for f in z.infolist() if f.filename.lower().endswith('.zip') and 0<f.file_size<=8*1024*1024]
            if len(inner)<=6 and sum(f.file_size for f in inner)<=12*1024*1024:
                for f in inner:
                    child=cleaned(readable(PurePosixPath(f.filename).name))
                    try:
                        record(lib,name+' / '+child,z.read(f),True)
                    except Exception:
                        lib.inventory.append('内包无法读取 · '+child)
            elif inner:
                lib.inventory.append('内包超出限制，未展开 · '+name)
    groups=inspect_zip(name,blob)
    if not groups:
        return
    if sum(len(x) for x in lib.packages.values())+len(blob)>24*1024*1024:
        lib.inventory.append('制板包缓存超限 · '+name)
        return
    token='Z'+str(len(lib.packages)+1)
    lib.packages[token]=blob
    lib.inventory[:]=[r for r in lib.inventory if not r.startswith('制板 · '+name+' ·')]
    for folder,tags in groups:
        details=folder+' · '+ '、'.join(tags)
        absent=set(['顶铜','底铜','板框','钻孔'])-set(tags)
        check='需复核 '+ '、'.join(sorted(absent)) if absent else '找到常见层名，未核实图形或参数'
        lib.inventory.append(token+' 制板候选 · '+name+' · '+details+' · '+check)
        lib.board_tasks.append(dict(name='核对制板包 '+token+' · '+name+' / '+folder,
            text=details+'。'+check+'。在查看器核实板框、孔位、层叠及尺寸；板厚和加工要求请对照作者说明。多目录不能直接整包送厂。',
            source='ZIP 目录证据',package=token,hold=True))

def role(name):
    labels=[]
    for tag,pattern in [('主板',r'主板|(?:^|[^a-z])main(?![a-z])'),('显示板',r'显示板|(?:^|[^a-z])disp(?:lay)?(?![a-z])'),('扩展板','扩展板'),('发射端',r'发射端|\bTX\b'),('接收端',r'接收端|\bRX\b')]:
        if re.search(pattern,name,re.I):
            labels.append(tag)
    return labels[0] if len(labels)==1 else None

def save_blob(path,blob):
    from pathlib import Path
    path=Path(path)
    if path.suffix.lower()!='.zip' or ':' in path.name or not path.is_absolute():
        raise ValueError
    with path.open('xb') as out:
        out.write(blob)

def finish(lib):
    for card in lib.board_tasks:
        tag=role(card['name'])
        tables=[t for t in lib.boms if tag and role(t['name'])==tag]
        if tag:
            card['source']=tag+' · ZIP 目录证据'
        board_versions=set(versions(card['name']))
        if board_versions and tables:
            same=[t for t in tables if set(versions(t['name']))==board_versions and len(board_versions)==1]
            if same:
                tables=same
            elif any(versions(t['name']) for t in tables):
                card['text']+=' 板件名相近，但版本标记不一致，不自动配表。'
                tables=[]
        if len(tables)==1 and '版本冲突' not in tables[0].get('source',''):
            card['text']+=' 同板件名物料候选（版本待核） · '+tables[0]['name']
            card['tableName']=tables[0]['name']
            tables[0].setdefault('related',[]).append(card['name'])
        else:
            card['text']+=' 暂无唯一同板件名物料表，需人工选版。'

    if not lib.boms:
        lib.gaps.append(dict(name='向作者索取当前板版的物料清单',hold=True,source='尚无可用表格',
            text='请索取含位号、规格、封装、数量和不贴装项的纯数据表，未核实前不要按照片估算采购。'))
    if not lib.inventory:
        return
    if len(lib.packages)>1:
        lib.inventory.append('多包待确认 · 按板件和版本逐一匹配，可能需要多块板，禁止仅选日期最新的文件。')
    for task in lib.board_tasks:
        if task.get('tableName'):
            lib.inventory.append('仅板件名对应，版次未证实 · '+task['name']+' ↔ '+task['tableName'])
    lib.add('D',lib.inventory)
    lib.gaps.insert(0,dict(design=True,name='先确认目标板件与文件配套',source='工程与版本清单',
        text='不同板件分开核对。PCB、外壳和固件各自编号，不能按数字大小判断兼容。原页的编辑或克隆入口需自行操作，打开后核对板名和版次。',inventory=lib.inventory,hold=True))
    if not lib.packages:
        lib.board_tasks.append(dict(name='尚无可核实的制板包',source='缺制板依据',hold=True,
            text='回到原页查看设计图或向作者索取对应版本的生产文件。未确认前暂停打样。'))
    firmware=[s for s in lib.inventory if s.startswith('固件 ·')]
    if not firmware:
        lib.firmware=[dict(name='确认是否需要固件及对应的发布入口',hold=True,source='未见独立固件附件',
            text='先向作者核实是否需要编程。若只提供源码或压缩包，请确认目标芯片、开发框架、依赖版本和作者的首次写入说明。未核实前不要刷写。')]
    if firmware:
        lib.firmware=[dict(name='核实固件与目标板的对应关系',source='固件仅见文件名',hold=True,
            text='先确认芯片、板版和作者刷写说明，不能默认选最新版。',inventory=firmware)]
