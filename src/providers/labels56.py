"""Public title, design and attachment labels. These never prove version compatibility."""
import re
def labels(title,context):
    source=(context or {}).get('publicSections') or {}
    seen=set()
    out=[]
    def add(kind,text):
        text=' '.join(text.split())[:124]
        if not text or (kind,text) in seen or len(out)>=20:return
        seen.add((kind,text))
        match=re.search(r'(?<![\d.])[vV]?(\d{1,3}(?:\.\d{1,3}){1,3})(?!\d|\.\d)',text)
        out.append(dict(kind=kind,text=text,version=match.group(1) if match else ''))
    add('标题',str(title).split(' - 立创')[0])
    for key,block in source.items():
        if not str(key).startswith('D') or not isinstance(block,str):continue
        for line in block.splitlines():
            if ' · ' not in line:continue
            s=line.split(' · ')[1].split('（尚未')[0].strip()
            if line.startswith('原页设计入口'):
                if s.endswith('在编辑器中打开'):add('设计入口',s.removesuffix('在编辑器中打开').strip())
            elif re.search('烧录工具|下载工具|驱动安装|programmer|flashtool',s,re.I):add('工具',s)
            elif re.search(r'\.(bin|uf2|hex)$',s,re.I):add('固件候选',s)
            elif re.search(r'\.(stl|step|dxf|stp)$',s,re.I):add('结构件',s)
            elif re.search(r'\.(rar|zip|7z)$',s,re.I):add('压缩包',s)
    return out
