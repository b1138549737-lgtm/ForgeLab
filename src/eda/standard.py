"""Visible Standard editor anchors only. Never treat an anchor as a PCB export."""
import re
from urllib.parse import urlsplit
from src.agent_lab.reader import cleaned

LINKS="""[...document.querySelectorAll('[class*="pcb-opera"] a[href]')]
.filter(a=>a.getClientRects().length&&a.innerText.includes('在编辑器中打开'))
.map(a=>[a.href,a.closest('[class*="pcb-opera"]').innerText.split('在编辑器中打开')[0].trim()])"""


def collect(lib,entries):
    docs={}
    for href,name in entries:
        url=urlsplit(href)
        if (url.scheme,url.netloc,url.path)!=('https','lceda.cn','/editor') or not re.fullmatch('id=[a-f0-9]{32}',url.fragment):
            raise ValueError('standard anchor')
        uid=url.fragment[3:]
        label=cleaned(' '.join(name.split()))[:80]
        if docs.get(uid) and label and docs[uid]!=label:
            raise ValueError('conflicting titles')
        docs[uid]=label or docs.get(uid,'')
    if not 1<=len(docs)<=10:raise ValueError('standard count')
    lib.board_index=[]
    lib.board_rows={}
    lines=[]
    for i,(uid,name) in enumerate(docs.items(),1):
        tag=f'B{i:02}'
        name=name or '未命名 PCB'
        note=f'{tag} 标准版设计名 · {name}。仅获取公开入口，未读取工程源文件、BOM 或 Gerber。'
        lines.append(note)
        lib.blocks[f'M{i:02}']=note
        lib.board_index.append(dict(tag=tag,name=name,standard=uid,files=[],groups=0,positions=0,geometry=False,label=note,gap='标准版需导出文件'))
    return '\n'.join(lines)
