"""Bounded evidence collection. No execution of project files."""
import re
import subprocess
import sys
from pathlib import PurePosixPath
from .reader import cleaned

SOURCE={'.ino','.c','.cpp','.h','.py'}
PRIVATE=re.compile(r'(?i)secret|password|passwd|private|token|wifi|ssid|credential|api.?key|\.env')
CUES={
 '物料':r'物料|采购|bom|清单|元件|\.xlsx',
 '制板':r'gerber|制板|pcb|打样|\.eprj3',
 '装配':r'装配|组装|焊接|外壳|\.stl|assembly',
 '程序':r'固件|烧录|编译|firmware|flash|\.ino|main\.(?:c|py)|\.hex|\.bin',
 '验证':r'验收|测试|调试|现象|演示|test|验证',
}


def extract(name,blob):
    if PRIVATE.search(name):
        raise ValueError('private')
    if name.lower().endswith('.pdf'):
        if not blob.startswith(b'%PDF-') or getattr(sys,'frozen',False):
            raise ValueError('pdf')
        script="""import io,sys
from pypdf import PdfReader
r=PdfReader(io.BytesIO(sys.stdin.buffer.read()),strict=True)
if r.is_encrypted:sys.exit(2)
for i,page in enumerate(r.pages):
 if i>=6:break
 for line in (page.extract_text() or '')[:1800].splitlines():
  if line.strip():print('p%d '%(i+1)+line[:300])
"""
        raw=subprocess.run([sys.executable,'-I','-B','-X','utf8','-c',script],input=blob,
                           stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,check=True)
        lines=[cleaned(s) for s in raw.stdout.decode('utf8').splitlines() if not PRIVATE.search(s)]
        return '\n'.join(filter(None,lines))[:4000]
    if len(blob)>512000 or b'\0' in blob:
        raise ValueError('binary')
    lines=[]
    for i,s in enumerate(blob.decode('utf-8-sig','replace').splitlines()[:4000],1):
        if PRIVATE.search(s) or len(s)>250:
            continue
        m=re.match(r'^\s*(?:#\s*include\s*[<"]([\w./-]{1,80})[>"]|(?:import|from)\s+([\w.]{1,60})|#\s*define\s+([A-Z][A-Z0-9_]{1,55})\s+(\d{1,7})\s*$)',s)
        if m:
            lines.append(f'L{i} '+('依赖 '+(m[1] or m[2]) if not m[3] else '宏 '+m[3]+' '+m[4]))
        if len(lines)>=24:
            break
    return ('源码静态线索，未确认实际构建\n'+'\n'.join(lines)) if lines else ''


def gaps(lib):
    content='\n'.join(v for k,v in lib.blocks.items() if not k.startswith(('G','R','D','S')))
    return [area for area,pattern in CUES.items() if not re.search(pattern,content,re.I)]


async def chase(tools, previous=()):
    lib=tools.lib
    missing=gaps(lib)
    terms=' '.join(previous)
    focus=set(missing)|{k for k,v in CUES.items() if re.search(v,terms,re.I)}
    if previous:
        focus.update(('装配','程序','验证'))
    if not hasattr(lib,'search_log'):
        lib.search_log=[]
    if not focus and not tools.repos:
        return
    if not focus:
        focus.add('程序')
    todo='、'.join(sorted(focus))
    tools.notify('补查 '+todo)
    for repo in tools.repos:
        if repo not in tools.results and len(tools.results)<8:
            await tools.github_tree(repo)
            break
    def score(item):
        key,(name,url)=item
        kinds=sum(bool(re.search(CUES[k],name,re.I)) for k in focus)
        return (3*kinds+2*bool(re.search(r'readme|教程|说明|guide|build',name,re.I))
                +int(name.lower().endswith(('.md','.pdf','.ino','.zip'))))
    picked=[]
    for item in sorted(list(tools.files.items()),key=score,reverse=True):
        key=item[0]
        if key in tools.results or score(item)<1:
            continue
        if len(picked)>=2 or len(tools.results)>=8:
            break
        response=await tools.inspect_attachment(key)
        picked.append(key+(' 已摘录' if key in response else ' 未取得'))
    lib.search_log.append('补查 '+todo+' · '+('、'.join(picked) or '无新的可读候选，需核对原页'))
