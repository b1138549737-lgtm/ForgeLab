"""User-controlled WebView2. No application API on the remote window."""
import re
from pathlib import Path
from urllib.parse import urlsplit
from src.agent_lab.reader import Library, cleaned
from src.web_intake.public_page import canonicalize_public_url

SCRIPT = r"""(()=>{
 const selector='[class*="description-content"],[class*="detail_attachments"],article';
 const roots=[...document.querySelectorAll(selector)].filter(n=>n.offsetHeight&&!n.parentElement.closest(selector));
 const links=new Set(), external=new Set(), lines=[],bili=new Set();
 let clipped=false,size=0;
 function add(s){if(size>=60000){clipped=true;return}
   lines.push(s.slice(0,60000-size));size+=s.length;if(size>60000)clipped=true}
 for(const root of roots){
  const skip='form,input,textarea,select,nav,aside,script,style,[contenteditable], [class*="comment"],[hidden]';
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  let node,last=null,row='';
  while(node=walker.nextNode()){
   const p=node.parentElement;
   if(p.closest(skip)||!p.getClientRects().length||getComputedStyle(p).visibility!=='visible')continue;
   const block=p.closest('tr,p,li,h1,h2,h3,h4,div,pre');
   if(last!==block&&row){add(row);row=''}
   last=block;
   if(p.closest('td,th')&&node===p.closest('td,th').firstChild&&row.trim())row+=' |';
   row+=' '+node.textContent.trim();
   if(row.length>1500){add(row);row=''}
  }
  if(row)add(row);
  for(const a of root.querySelectorAll('a[href]')){
   if(!a.getClientRects().length||a.closest(skip))continue;
   if(['www.bilibili.com','m.bilibili.com','bilibili.com'].includes(a.hostname)&&/^\/video\/(BV[A-Za-z0-9]{10}|av\d+)\/?$/.test(a.pathname))bili.add('https://www.bilibili.com'+a.pathname+'?p='+(Number(new URL(a.href).searchParams.get('p'))||1))
   const m=a.href.match(/^https:\/\/github\.com\/([\w.-]+\/[\w.-]+)(?:[/?#]|$)/);
   if(m)links.add('https://github.com/'+m[1])
   else if(/^https?:$/.test(a.protocol))external.add(a.hostname+' · '+a.innerText.trim().slice(0,70))
  }
 }
 const downloads=[...document.querySelectorAll('[class*="detail_attachments"] [class*="appendixTable_download"][data-href]')]
 .filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility==='visible')
 .slice(0,40).map(e=>[e.innerText.trim(),e.dataset.href]);
 for(const a of document.querySelectorAll('[class*="detail_attachments"] a[href], [class*="description-content"] a[download]')){
  if(downloads.length>=40)break;
  if(!a.getClientRects().length||getComputedStyle(a).visibility==='hidden'||downloads.some(d=>d[1]===a.href))continue;
  if(/^https:\/\/image\.lceda\.cn\/(attachments|oshwhub\/project)\//.test(a.href))downloads.push([a.download||a.innerText.trim()||a.pathname.split('/').pop(),a.href])
 }
 const imageNodes=[...document.querySelectorAll('[class*="description-content"] img,article img')]
 .filter(n=>!n.closest('form,aside,nav,[class*="comment"],[hidden]')&&n.getClientRects().length)
 .slice(0,30)
 const images=imageNodes.map(n=>n.currentSrc||n.src)
 const flashImages=imageNodes.filter(n=>/烧录|编译|开发板管理|容量|分区|下载工具|flash.download|upload speed/i.test((n.closest('p')||n).previousElementSibling?.innerText?.slice(-180)||'')).map(n=>n.currentSrc||n.src).slice(0,4)
 const designs=[...document.querySelectorAll('[class*="pcb-opera"],[class*="sch-opera"],a.ant-btn,button,[class*="detail_clone"]')]
 .filter(e=>e.offsetHeight&&e.innerText.length<90&&/在编辑器中打开|打开设计图|克隆工程/.test(e.innerText))
 .map(e=>e.innerText.trim().replace(/\s+/g,' '))
 return {cover:document.querySelector('img[class*="detail_thumb"]')?.src||'',bili:[...bili].slice(0,12),external:[...external].slice(0,40),designs:[...new Set(designs)],images,flashImages,downloads,url:location.origin+location.pathname,title:document.title.slice(0,150),lines,links:[...links].slice(0,4),clipped}
})()"""

def target(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.netloc!='oshwhub.com' or not re.fullmatch(r'/[^/]+/[^/]+/?',u.path):
        raise ValueError
    return canonicalize_public_url('https://oshwhub.com'+u.path).rstrip('/')

def rar_candidates(data,libraries=False):
    import io,rarfile
    if len(data)>(24*1024*1024 if libraries else 8388608) or not data.startswith(b'Rar!\x1a\x07'):
        raise ValueError('format')
    with rarfile.RarFile(io.BytesIO(data),errors='strict') as archive:
        rows=archive.infolist()
        if archive.needs_password() or len(rows)>2048:
            raise ValueError('archive')
        names=[]
        for item in rows:
            name=item.filename
            if (item.is_file() and not item.is_symlink() and len(name)<150 and
                all(re.fullmatch(r'[\w .()-]+',part) and part not in ('.','..') for part in name.split('/'))
                and ((libraries and re.search(r'(?i)(?:library\.properties|\.h)$',name)) or re.search(r'(?i)(?:\.(?:ino|hex|bin|elf|uf2|wvproj|uvprojx|mrs-workspace)|(?:^|/)main\.(?:c|cpp))$',name))):
                names.append(name)
        if not names:
            raise ValueError('no candidates')
        return names[:20]

def fetch_attachment(get,*args):
    import time
    from http.client import IncompleteRead
    try:
        return get(*args)
    except (OSError,IncompleteRead,ValueError) as error:
        if isinstance(error,ValueError) and str(error) not in ('HTTP 502','HTTP 503','HTTP 504'):
            raise
        time.sleep(.45)
        return get(*args)


def public_files(entries,limit,lib=None):
    """Only anonymous public assets. No browser credentials, redirects or disk writes."""
    from src.agent_lab.resources import get, inspect, EXT
    seen=set()
    library_budget=True
    def priority(pair):
        name=pair[0].lower()
        from .board_files import kind
        return (kind(name) not in ('制板','物料'),not name.endswith(('.xlsx','.csv','.tsv')), 'bom' not in name, name.endswith('.zip'))
    for name,link in sorted(entries,key=priority):
        if len(seen)>=limit:
            break
        if (Path(name).suffix.lower() not in (*EXT,".3mf",".stl",".step",".stp",".rar",".hex",".uf2",".bin",".ino") or len(name)>160 or
                not re.fullmatch(r'https://image\.lceda\.cn/(?:attachments|oshwhub/project)/[\w/-]+\.[a-zA-Z0-9]{1,8}',link)
                or link in seen):
            continue
        seen.add(link)
        label=cleaned(name)
        try:
            libraries=label.lower().endswith('.rar') and bool(re.search(r'(?i)用到的库|依赖库|库文件|libraries|^libs?\.',label))
            if libraries and library_budget:
                library_budget=False
                data=fetch_attachment(get,link,24*1024*1024)
            else:
                data=fetch_attachment(get,link)
            if data.lstrip()[:1]==b'<':
                raise ValueError
            if lib is not None:
                if label.lower().endswith(('.step','.stp','.3mf','.zip','.stl')):
                    try:
                        from src.agent_lab.assembly33 import read_models
                        if not hasattr(lib,'models33'):lib.models33=[]
                        if len(lib.models33)<10:
                            lib.models33.extend(read_models(label,data)[:10-len(lib.models33)])
                    except Exception:pass
                    if label.lower().endswith(('.step','.stp','.3mf','.stl')):
                        yield label,[],None,'结构模型 · 请在装配向导核对解析结果'
                        continue
                from .board_files import record
                record(lib,label,data)
                from src.providers.material46 import deepen
                deepen(lib,label,data)
                if hasattr(lib,'programs') and label not in lib.fw_blobs:
                    from src.agent_lab.firmware import scan
                    try:scan(lib,label,data)
                    except Exception:lib.partial=True
                    if label.lower().endswith(('.bin','.hex','.uf2')) and label in lib.fw_blobs:
                        yield label,[],'候选程序，未核实板号','已读取程序'
                        continue
            if label.lower().endswith('.rar'):
                names=rar_candidates(data,True) if libraries else rar_candidates(data)
                if lib is not None:
                    lib.rar_index[label]=names
                    if libraries and hasattr(lib,'programs'):
                        lib.fw_blobs[label]=data
                        lib.programs.append(dict(package=label,name='配套库候选',status='仅目录，核对库版本后再安装',tool='',size=None,sha=None))
                        yield label,[],None,'已读取依赖目录，未验证库版本'
                        continue
                    if hasattr(lib,'programs'):
                        from src.agent_lab.depth import PRIVATE
                        for n in names:
                            if PRIVATE.search(n) or len(lib.programs)>=32:continue
                            lib.programs.append(dict(package=label,name=cleaned(n),status='仅目录，未解压验证',tool='Arduino' if n.lower().endswith('.ino') else '',size=None,sha=None))
                            lib.fw_blobs[label]=data
                yield label,[],None,'已读取目录，文件内容未验证'
                continue
            value=inspect(name,data)
            sheets=[]
            if Path(name).suffix.lower() in ('.xlsx','.csv','.tsv','.zip'):
                from src.intake.bom_file import decode_file
                try:
                    sheets=decode_file(name,data)
                except ValueError:
                    pass
            if not value.strip():
                raise ValueError
        except Exception as exc:
            status=str(exc)
            denied=status in ('HTTP 401','HTTP 403','HTTP 418','HTTP 429')
            note='请回原页登录或验证后手动下载' if denied else '未解析，请在原页核对并下载'
            if status=='size':note='超过自动读取上限，回原页下载并核对文件清单'
            if status=='size' and label.lower().endswith('.zip') and lib is not None and not hasattr(lib,'source_calls'):
                from src.agent_lab.range_source import inspect as scan_source
                try:
                    calls,total=scan_source(link)
                    lib.source_calls=calls
                    if calls:note=f'按需读取 {total} 字节，发现 {len(calls)} 条项目级源码线索，未验证编译'
                except Exception:pass
            if '外部引用或嵌入对象' in status:
                note='工作簿保护已触发，请向作者索取纯数据 CSV，不要启用宏或外部链接'
            yield label,[],None,note
            if denied:
                break
        else:
            yield label,sheets,value,'公开附件已摘录'


def programming_clues(raw,known=None):
    """Preserve tool names from public text even when operational advice is filtered."""
    text='\n'.join(str(v)[:2000] for v in raw.get('lines',[])[:200])[:60000]
    tools=list(dict.fromkeys(re.findall(
        r'(?i)(?<![a-z0-9.-])(?:WCH[- ]?LINK(?:[- ][EW])?|ST[- ]?LINK(?:/V[23])?|MounRiver Studio\s*2?|Keil MDK|Arduino IDE|ESP-IDF|OpenOCD|J-Link)(?![a-z0-9])',
        text)))[:8]
    archives=[cleaned(str(name)).strip() for name,_ in raw.get('downloads',[])[:40]]
    archives=[n for n in archives if re.fullmatch(r'[\w .()（）-]{1,80}\.(?:rar|7z|zip)',n,re.I)
              and re.search(r'例程|源码|程序|固件|demo|firmware|pwm|blink|source',n,re.I)]
    cards=[]
    if tools:
        cards.append(dict(name='核对作者提及的开发工具 · '+'、'.join(t.strip() for t in tools),
            source='原页正文 · 名称线索',hold=True,text='在作者原文区分下载器和开发软件，确认芯片支持与版本。列表可能包含替代选项，无需全部购买。'))
    for n in archives[:4]:
        if n in (known or {}):continue
        cards.append(dict(name='检查程序候选包 · '+n,source='原页附件 · 仅按文件名分类',hold=True,
            text='打开原页获取附件，先核对目录和说明。若为源码，先确认编译目标与工具链。压缩包不能直接烧录。'))
    return cards

def snapshot(url,raw,paths):
    if target(raw['url'])!=target(url):
        raise ValueError
    from src.agent_lab.resources import inspect
    lib=Library()
    lib.cover64=raw.get('cover','')
    lib.links=[s for s in raw['links'] if re.fullmatch(r'https://github\.com/[\w.-]+/[\w.-]+',s)]
    lib.interactive=True
    lib.downloads84=raw.get('downloads',[])[:40]
    lib.partial=bool(raw.get('clipped')) or len(raw.get('downloads',[]))>=40 or len(raw.get('images',[]))>=30
    lib.external=[cleaned(e) for e in raw.get('external',[])]
    lib.image_count=len(raw.get('images',[]))
    lib.add('P',[cleaned(s) for s in raw['lines']])
    if sum(map(len,lib.blocks.values()))<40:
        raise ValueError
    lib.boms=[]
    lib.rar_index={}
    lib.programs=[]
    lib.fw_blobs={}
    lib.gaps=[]
    from .board_files import inventory,finish
    inventory(lib,raw)
    files=[]
    lib.reports105=[]
    for extra in paths[4:]:
        files.append(cleaned(Path(extra).name)+' · 跳过，本次最多 4 个本地文件')
    for path in paths[:4]:
        name=cleaned(Path(path).name)
        try:
            from .board_files import record
            from .local105 import read,describe,summary
            data=read(path)
            info=describe(name,data)
            brief=summary(info)
            lib.reports105.append(brief)
            for table in info['tables']:
                rows=[[cleaned(str(r.get(k) or '—'))[:120] for k in ('name','model','spec','package','code','qty','ref','status')] for r in table['rows'][:100]]
                lib.add('A',['本地物料表 · '+cleaned(table['title'])+' · 版本待核']+[' · '.join(row)[:220] for row in rows])
                lib.boms.append(dict(name='核对 '+table['title'],source='本地附件 · 版本待核',text=f"共 {len(table['rows'])} 行，仅供核对",bom=rows))
            if name.lower().endswith('.zip') or info['tables'] or info['programs']:
                files.append(f"{name} · {len(data)/1048576:.2f} MiB · 物料 {brief['rows']} 行 · 程序候选 {len(info['programs'])} · 源码标记 {len(info['symbols'])} · 未核版")
            try:record(lib,name,data)
            except Exception:files.append(name+' · 制板内容未核实')
            if len(data)>8*1024**2 or info['tables'] or info['programs']:continue
            excerpt=inspect(name,data)
            if not excerpt.strip():
                raise ValueError
            lib.add('A',['附件摘录 '+name]+[cleaned(s) for s in excerpt.splitlines()])
            files.append(name+' · 已摘录')
        except Exception as e:
            files.append(name+' · 跳过 · '+(str(e) if type(e)==ValueError and str(e).startswith(('请选择','不处理','压缩包')) else '格式不支持或内容损坏，请拆分后导入'))
    lib.localStatus105=files[:]
    for name,sheets,value,state in public_files(raw.get('downloads',[]),8-len(paths),lib):
        files.append(name+' · '+state)
        if name in lib.rar_index:
            files.extend(lib.rar_index[name])
            continue
        if not value:
            lib.gaps.append(dict(name='补齐资料 · '+name,text=state,source='未读取',hold=True))
        if value:
            lib.inventory[:]=[s.replace("仅文件名","已摘录") if " · "+name+" · " in s else s for s in lib.inventory]
        lib.partial |= len(sheets)>4 or any(len(sheet['rows'])>100 for sheet in sheets)
        for sheet in sheets[:4]:
            title=cleaned(sheet['title'].removeprefix(name+' / '))
            from .board_files import versions
            version=lambda s:set(versions(s))
            mismatch=version(name) and version(title) and version(name).isdisjoint(version(title))
            keys=('name','model','spec','package','code','qty','ref','status')
            rows=[[cleaned(str(r[k] or '—'))[:120] for k in keys] for r in sheet['rows'][:100]]
            label='版本冲突，请向作者确认后再选表' if mismatch else '请按板版选表，不合并数量'
            lib.inventory.append("物料表 · "+name+" / "+title+" · "+label)
            if mismatch:
                files.append(name+' · '+label)
            lib.boms.append(dict(name='核对 '+name+' / '+title,source=label,
                text=f"共 {len(sheet['rows'])} 行，展示 {len(rows)} 行。仅供核对，缺型号或数量请先补证。",bom=rows))
        if sheets:
            # Keep sheet boundaries, including when a ZIP contains several boards.
            for sheet in sheets[:4]:
                head=cleaned(sheet["title"])
                before=set(lib.blocks)
                lines=[cleaned(" · ".join(str(r[k] or "—") for k in (*keys,"note")))[:200] for r in sheet["rows"][:100]]
                lib.add('A',lines)
                for k in lib.blocks.keys()-before:
                    lib.blocks[k]=f"附件摘录 {name} / {head} 共 {len(sheet['rows'])} 行，最多展示前100行\n名称 · 型号 · 规格 · 封装 · 编码 · 数量 · 位号 · 状态 · 备注\n"+lib.blocks[k]
            if name.lower().endswith('.zip'):
                value=value.split(cleaned(sheets[0]["title"])+" 共 ")[0]
            else:
                value=""
        if value:
            lines=[cleaned(s.replace(' | ', ' · ')) for s in value.splitlines()]
            before=set(lib.blocks)
            lib.add('A',lines)
            for k in lib.blocks.keys()-before:
                lib.blocks[k]='附件摘录 '+name+'\n'+lib.blocks[k]
    finish(lib)
    lib.firmware[:0]=programming_clues(raw,lib.rar_index)
    for label,names in lib.rar_index.items():
        lib.add('D',[f'仅目录，未验证文件内容 · {cleaned(label)} · {cleaned(n)}' for n in names[:40]])
        lib.partial |= len(names)>40
        lib.firmware.insert(0,dict(name='核对压缩包中的工程与固件 · '+label,source='实际 RAR 目录',hold=True,
            text='仅核实目录。核对目标芯片、构建记录和烧录说明，不能根据同包推断固件与源码一致。',inventory=names))
    title=cleaned(raw['title']) or '立创项目'
    note='页面有截断' if raw['clipped'] or lib.partial else '仅含已加载的文字'
    from src.agent_lab.firmware import finish as finish_programs
    if not paths and raw.get('links'):
        from src.agent_lab.firmware import linked_image
        try:
            report=linked_image(lib,raw)
            if report:files.append(report)
        except Exception:
            files.append('仓库固件未能读取，请从作者链接核对。')
    finish_programs(lib,raw)
    from src.providers.context45 import mark_public
    mark_public(lib,paths,raw.get('clipped'))
    lib.context45['reports']=getattr(lib,'reports46',[])
    lib.context45['images']=lib.image_count
    lib.context45['bili']=raw.get('bili',[])[:12]
    body='\n'.join(lib.blocks.values())
    lib.file_report=files[:]
    preview='\n'.join([title,note,*files,*lib.links,'',body])
    return title,lib,body,preview

class Portal:
    def __init__(self,main,url,background=False):
        import webview
        self.main=main
        self.url=target(url)
        self.files=[]
        self.bound=False
        self.cached=None
        self.progress66={}
        self.win=webview.create_window('ForgeLab   /   立创原页 · 验证后返回工作台',self.url,
            width=1060,height=730,text_select=True,hidden=background)
        from src.ui.caption64 import style
        style(self.win,main)
        self.win.events.loaded+=self.bind

    def bind(self):
        import System
        def hook():
            if not self.bound:
                core=self.win.native.webview.CoreWebView2
                core.DownloadStarting+=self.download
                self.bound=True
        self.win.native.Invoke(System.Action(hook))

    def download(self,sender,args):
        try:
            valid=target(str(sender.Source))==self.url
        except ValueError:
            return
        if args.Cancel or not valid:
            return
        op=args.DownloadOperation
        path=str(args.ResultFilePath)
        def done(obj,event):
            if str(obj.State)=='Completed' and path not in self.files:
                self.files.append(path)
        op.StateChanged+=done

    def preview(self,choose):
        import webview
        if target(self.win.get_current_url())!=self.url:
            raise ValueError
        raw=self.win.evaluate_js(SCRIPT)
        if choose=='clear':
            raw['downloads']=[]
        if choose=='clear':
            self.files=[]
        elif choose:
            picked=self.main.create_file_dialog(webview.FileDialog.OPEN,allow_multiple=True)
            if picked:
                self.files=list(picked)
        self.progress66=dict(stage='files',chars=sum(len(str(t)) for t in raw.get('lines', [])),
                             links=len(raw.get('downloads', [])), pictures=len(raw.get('images', [])))
        self.cached=snapshot(self.url,raw,self.files)
        lib=self.cached[1]
        self.progress66=dict(self.progress66,stage='images',boms=len(lib.boms),gaps=len(lib.gaps),
                             reports=len(lib.file_report), programs=len(lib.programs)+sum(len(r['programs']) for r in lib.reports105))
        from src.agent_lab.vision import prepare
        urls=list(dict.fromkeys(raw.get("images",[])))
        priority=raw.get('flashImages',[])
        self.cached[1].flash_ids=['I'+str(i+1) for i,u in enumerate(urls) if u in priority]
        self.cached[1].pics=prepare(urls,priority) if choose!='clear' else {}
        self.progress66=dict(self.progress66,stage='review',images=len(lib.pics),partial=bool(lib.partial))
        lib.metrics66=self.progress66.copy()
        return self.cached[-1]
