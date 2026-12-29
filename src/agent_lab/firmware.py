"""Read-only program discovery. Never import or launch project files."""
from pathlib import PurePosixPath, Path
from zipfile import BadZipFile
import os, re, shutil, hashlib
from src.intake.bom_file import _archive, MAX_BYTES
from .reader import cleaned
from .depth import PRIVATE

IMAGE=('.bin','.hex','.uf2')
TOOLS={
 'Flash Download Tool':('flash_download_tool','','https://www.espressif.com/en/support/download/other-tools','作者提到的成品工具。按原文确认芯片和下载接口，对照烧录截图勾选文件与地址，选择自己电脑的端口，下载完成后按原文验收。'),
 'Arduino':('arduino-cli','Arduino IDE/Arduino IDE.exe','https://www.arduino.cc/en/software/','解压完整工程，打开同名 .ino，按作者版本装板卡包和依赖，选板后点验证。核对串口、下载模式后再上传。'),
 'ESP':('esptool','','https://docs.espressif.com/projects/esptool/en/latest/esp32/esptool/basic-commands.html','成品无需编译。向作者确认芯片、合并包或分区文件与每个写入地址。确认下载模式和串口后按发布说明写入并核对日志。'),
 'Pico':('picotool','','https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html','成品无需编译。仅适用于已确认支持 BOOTSEL 的 Pico 类板，按板卡说明进入下载盘，复制对应 UF2 后等待重启。无需安装 picotool。'),
 'Keil':('UV4','Keil_v5/UV4/UV4.exe','https://www.keil.com/download/','核对编译器版本、芯片包和工程 Target，打开 .uvprojx 后 Build，确认下载器及接口后再 Download。'),
 'PlatformIO':('pio','','https://docs.platformio.org/en/latest/integration/ide/vscode.html','用 VS Code 的 PlatformIO IDE 打开 platformio.ini 所在目录，核实 env、板型和依赖，Build 成功后按作者协议选择端口 Upload。'),
 'ESP-IDF':('idf.py','','https://docs.espressif.com/projects/esp-idf/en/stable/esp32/get-started/','按作者版本安装 ESP-IDF，进入对应终端和工程根目录，核对目标和分区后 idf.py build。确认串口与下载模式后再用 idf.py -p 端口 flash。')
}

def probe(tool):
    cmd,relative,url,step=TOOLS[tool]
    found=shutil.which(cmd) or (cmd=='esptool' and shutil.which('esptool.py'))
    if relative and not found:
        found=any((Path(os.environ[k])/relative).is_file() for k in ('ProgramFiles','LOCALAPPDATA','ProgramFiles(x86)') if os.environ.get(k))
    return dict(tool=tool,env=cmd+(' · 找到入口，版本未核实' if found else ' · 常用位置未发现，可手动核对安装目录'),url=url,step=step)

def check(ext,b):
    if ext=='.bin':
        return '原始字节，布局未知' if b else '空文件'
    if ext=='.uf2':
        if b and len(b)%512==0 and all(b[i:i+8]==b'UF2\nWQ]\x9e' and b[i+508:i+512]==b'0o\xb1\n' for i in range(0,len(b),512)):
            return 'UF2 块标记一致'
    if ext=='.hex' and len(b)<=2*1024*1024:
        lines=b.splitlines()
        if lines and lines[-1].upper()==b':00000001FF' and len(lines)<150000:
            try:
                for s in lines:
                    if not s.startswith(b':') or len(s)>521:return '格式异常'
                    d=bytes.fromhex(s[1:].decode('ascii'))
                    if len(d)<5 or d[0]+5!=len(d) or sum(d)%256:return '格式异常'
                return 'HEX 行校验通过'
            except ValueError:pass
    return '格式异常'

def _platform_targets(text,item):
    """Identify literal targets in build environments without running the project."""
    import configparser
    cfg=configparser.ConfigParser(interpolation=None, delimiters=('=',),
                                  inline_comment_prefixes=('#',';'), strict=True)
    try:
        cfg.read_string(text)
    except configparser.Error:
        item['partialTarget101']=True
        return
    sections=[s for s in cfg.sections() if s.casefold().startswith('env:')]
    valid=[s for s in sections if re.fullmatch(r'env:[\w.-]{1,60}',s,re.I)]
    item['env95']=[s[4:] for s in valid[:12]]
    # Only [env] defaults apply to all environments. Custom [library] or
    # [examples] sections may document an entirely different chip.
    fields=('board','board_build.mcu')
    defaults=cfg['env'] if 'env' in cfg else {}
    partial=bool(cfg.defaults() or not valid or len(valid)!=len(sections)
                 or len(valid)>12 or cfg.has_option('platformio','extra_configs'))
    targets=[]
    for section in valid[:12]:
        group=cfg[section]
        if group.get('extends') or defaults.get('extends'):
            partial=True
        literal=False
        for field in fields:
            value=group.get(field,defaults.get(field))
            if value is None:continue
            if not re.fullmatch(r'[a-zA-Z0-9_.-]{2,64}',value):
                partial=True
                continue
            literal=True
            if value not in targets:targets.append(value)
        if not literal:partial=True
    if targets:item['targets101']=targets[:16]
    if partial or len(targets)>16:item['partialTarget101']=True


def environment95(entries, blobs):
    for item in entries:
        name=item.get('name','')
        if not isinstance(name,str) or PurePosixPath(name).name.lower()!='platformio.ini':
            continue
        # A changed archive must never inherit targets from an earlier scan.
        for key in ('env95', 'targets101', 'paired101', 'partialTarget101'):
            item.pop(key, None)
        try:
            blob=blobs[item['package']]
            if item['package']==name and name.lower()=='platformio.ini':
                data=blob
            else:
                with _archive(blob) as z:
                    if z.getinfo(name).file_size>65536:continue
                    data=z.read(name)
            if len(data)>65536:continue
            if hashlib.sha256(data).hexdigest()!=item.get('sha'):continue
            _platform_targets(data.decode('utf-8-sig'),item)
            main = (PurePosixPath(name).parent / 'src' / 'main.cpp').as_posix()
            if item['package']!=name and sum(
                    row.get('package')==item['package'] and row.get('name')==main
                    for row in entries)==1:
                item['paired101'] = True
        except (ValueError,KeyError,OSError,RuntimeError,UnicodeError,BadZipFile):
            continue


def scan(lib,label,data):
    def item(name,read):
        if PRIVATE.search(name) or len(lib.programs)>=32:return
        path=PurePosixPath(name)
        ext=path.suffix.lower()
        tool={'.ino':'Arduino','.uvprojx':'Keil'}.get(ext,'')
        if path.name.lower()=='platformio.ini':tool='PlatformIO'
        if path.name.lower()=='cmakelists.txt' and b'project.cmake' in read()[:16384]:tool='ESP-IDF'
        if not tool and ext not in IMAGE and path.name.lower() not in ('main.c','main.cpp','keymap.c'):return
        b=read()
        if not b or b.lstrip().startswith(b'<'):return
        status=check(ext,b) if ext in IMAGE else '源码入口，依赖未验证'
        if path.name.lower()=='keymap.c':status='键位源文件，未确认完整工程'
        if re.search(r'(?i)bootloader|partition|littlefs|spiffs|ota_data|boot_app',name):status='配套分区，不能单独使用'
        from .flash_review import inspect as metadata
        lib.programs.append(dict(**metadata(ext,b),package=label,name=cleaned(name)[:220],status=status,tool=tool,size=len(b),sha=hashlib.sha256(b).hexdigest()))
        lib.fw_blobs[label]=data
    if label.lower().endswith('.rar'):return
    if label.lower().endswith('.zip'):
        with _archive(data) as z:
            # Project roots take precedence over bundled library examples.
            for f in sorted(z.infolist(),key=lambda x:bool(re.search(r'(?i)(^|/)(?:\.pio|libdeps|examples?|demos?|tests?|node_modules|third_party)/',x.filename.replace(chr(92),'/')))):
                if 0<f.file_size<=MAX_BYTES:item(f.filename,lambda:z.read(f))
    else:item(label,lambda:data)

def linked_image(lib,raw):
    """One exact author-named image in a public repository. Never execute."""
    from .resources import repository,get
    from pathlib import PurePosixPath
    body='\n'.join(raw.get('lines',[])[:700])
    if lib.fw_blobs:return ''
    labels=set(re.findall(r'(?i)(?<![\w.-])([a-z0-9_-]{3,70}\.(?:bin|hex|uf2))\b',body,re.ASCII))
    if len(labels)!=1:return ''
    label=next(iter(labels))
    repos=set(lib.links)
    for ref in re.findall(r'https://github\.com/[\w-]+/[\w.-]+',body):
        repos.add(ref)
    if not 1<=len(repos)<=2:return ''
    hits=[]
    for ref in sorted(repos):
        repo=ref.removeprefix('https://github.com/')
        commit,files,partial=repository(repo,exact_name=label)
        if partial:return '仓库目录不完整，需人工核对 '+label
        for _,_,path,url,size in files:
            if PurePosixPath(path).name==label:
                hits.append((repo,commit,path,url,size))
    if len(hits)!=1:return '未定位唯一仓库文件 · '+label
    repo,commit,path,url,size=hits[0]
    if not 0<size<=4*1024*1024:return '超出仓库自动读取限制'
    blob=get(url,size,raw=True)
    if len(blob)!=size or blob.startswith(b'version https://git-lfs.github.com') or blob.lstrip()[:1] in (b'{',b'<'):
        return '仓库响应待核'
    scan(lib,label,blob)
    if label not in lib.fw_blobs:return '未识别文件'
    lib.programs[-1]['status']+=' · 作者同名候选，未验证板版 · '+cleaned(repo+'@'+commit[:10]+'/'+path)[:155]
    return label+' · '+lib.programs[-1]['status']


def download_hints97(lines):
    """Retain route labels only. Mentions never authorize writing."""
    patterns = {
        'web': r'(?:网页|在线|浏览器)(?:一键|直接|端)?(?:烧录|刷写)',
        'probe': r'(?<![a-z0-9])(?:(?:WCH|ST|AT)[ -]?Link(?:E|/V\d)?|STC[ -]?ISP)(?![a-z0-9])',
        'dfu': r'(?<![a-z0-9])DFU(?![a-z0-9])',
        'skip': r'(?:无需|不需要)(?:给主控)?烧录(?:程序|固件)?(?:[！!，,]|$)',
    }
    hints = set()
    for line in lines[:700]:
        for part in re.split(r'[。！？\n；]',line[:4000]):
            part = part.strip()
            if re.search(r'不支持|不要|不能|禁止|不可|不建议|无法',part):
                continue
            if re.search(r'无需|不需要',part) and not re.search(patterns['skip'],part):
                continue
            for key,pattern in patterns.items():
                hit = re.search(pattern,part,re.I)
                if hit:
                    hints.add(key)
                    if key=='probe':
                        hints.update(re.sub(r'[ -]','',name.upper()) for name in re.findall(pattern,part,re.I))
    return sorted(hints)


def finish(lib,raw):
    entries=lib.programs
    text=' '.join(raw['lines'][:700])+' '+raw['title']
    tools={x['tool'] for x in entries if x['tool']}
    if any(x['name'].lower().endswith('.bin') for x in entries) and re.search('ESP(?:32|8266)',text,re.I):tools.add('ESP')
    if any(x['status'].startswith('UF2') for x in entries) and re.search('RP2040|RP2350|Pico',text,re.I):tools.add('Pico')
    notes=[]
    plan_names=[cleaned(t).split('在编辑器')[0].strip()[:90] for t in raw.get('designs',[]) if re.match('(?i)^PCB[-_ ]',t)]
    lib.design_names=plan_names
    lib.serial_mentions=set(re.findall(r'CH340[A-Z]',text.upper()))
    if re.search(r'(?i)arduino\s*(?:IDE|来编程|进行开发|开发|打开)',text):
        tools.add('Arduino')
    if 'Arduino' in tools and re.search(r'(?i)ESP32',text):
        notes.append('ESP32 源码路线 · 在 Arduino IDE 的开发板管理器安装 esp32，核对板型与作者截图，再补齐库。https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html')
    if re.search('CH340',text,re.I):
        notes.append('正文提到 CH340。插拔数据线对照设备管理器中的 COM 变化，未识别再向芯片厂商核对驱动。')
    if re.search('flash[ _-]+download[ _-]+tool',text,re.I):
        tools.discard('ESP')
        tools.add('Flash Download Tool')
    bins=[x for x in entries if x['name'].lower().endswith('.bin')]
    if bins:
        notes.append(f'读到 {len(bins)} 个 BIN。先查作者烧录表或截图，逐一核对文件名、芯片、接口、地址。未核实完整地址表前暂停，不能仅写应用文件。')
    if sum(x['name'].lower().endswith('.uf2') for x in entries)>1:
        notes.append('有多个 UF2。按实物板号和功能选对应版本，不能依次全写。')
        for x in entries:
            if not x['name'].lower().endswith('.uf2'):continue
            tokens=re.findall(r'(?i)[a-z]+\d+[a-z0-9]*|[a-z]{2,}',PurePosixPath(x['name']).stem)
            hits=[s for s in raw['lines'][:700] if any(any(c.isdigit() for c in t) and re.search(r'(?i)(?<![a-z0-9])'+re.escape(t)+r'(?![a-z0-9])',s) for t in tokens) and re.search('键盘|板型|版号|左手|右手',s)]
            if hits:notes.append(x['name']+' · 名称线索，请对照原文「'+cleaned(hits[-1])[:130]+'」')
    if not any(x['name']!='配套库候选' for x in entries):notes.append('缺少已读取的固件或工程入口。查看原页附件和仓库 Releases，向作者核实版本后用「补充本步资料」记录。')
    clues=[cleaned(n)[:120] for n,_ in raw.get('downloads',[]) if re.search(r'(?i)固件|源码|程序|例程|firmware|\.zip$|\.rar$|\.7z$|\.ino$|\.bin$|\.hex$|\.uf2$',n) and cleaned(n) not in lib.fw_blobs and not PRIVATE.search(n)]
    lines=[f"附件 {x['package']} → {x['name']} · {x['status']}" for x in entries]
    if lines:lib.add('K',['固件候选，未确认与板卡匹配',*lines[:16]])
    environment95(entries,lib.fw_blobs)
    lib.fw_plan=dict(routes97=download_hints97(raw["lines"]),notes=notes,entries=entries,packages=list(lib.fw_blobs),tools=[probe(t) for t in sorted(tools)],
        clues=clues[:12],repos=lib.links[:4],ask='请问我这版 PCB 对应哪个固件发布包或源码版本？能否提供板号、主控、下载链接、编译环境和依赖版本、下载器、接线、下载模式、文件地址表及首次启动现象？')
