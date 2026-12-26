"""Text-only shared context for the general tutorial and chat. No private uploads."""
import re
from src.agent_lab.reader import cleaned

LIMIT = 24000
HISTORY = 24


def mark_public(lib, local_paths, clipped):
    lib.context45={"clipped":bool(clipped or lib.partial),"entries":[],"tables":[]}
    if local_paths:
        return
    mark=lib.context45
    mark["publicSections"]={k:v for k,v in lib.blocks.items() if re.fullmatch(r"[AD]\d+",k) and isinstance(v,str)}
    if len(getattr(lib,"programs",[]))>80 or len(getattr(lib,"boms",[]))>8:
        mark["clipped"]=True
    for row in getattr(lib,"programs",[])[:80]:
        name=re.split(r"[\\/]",str(row.get("name","")))[-1]
        if re.fullmatch(r"[\w .()-]{1,100}\.(?:c|cpp|ino|hex|bin|uf2|py|h|uvprojx|wvproj)",name,re.I):
            lib.context45["entries"].append(name)
    # Only structured BOM rows from the public download branch, not archive contents.
    for b in getattr(lib,"boms",[])[:8]:
        for row in b.get("bom",[])[:100]:
            lib.context45["tables"].append(" · ".join(map(str,row[:8])))


def collect(lib, extra=None):
    from .companion44 import PRIVATE, redact
    mark=getattr(lib,"context45",{}) or {}
    result={}
    count=0
    omitted=0
    partial=False
    def add(prefix,text):
        nonlocal count,omitted,partial
        if not isinstance(text,str) or not text.strip():
            return
        if len(text)>=7400:
            partial=True
            return
        line=cleaned(text)
        if not line or PRIVATE.search(line) or '[已隐藏]' in line or redact(line)!=line:
            omitted+=1
            return
        if re.fullmatch(r'序号\s*\|.*|暂无数据|3D模型|项目简介|项目功能|项目整体介绍|项目参数|注意事项|实物图',line):
            return
        for sentence in re.split(r'(?<=[。！？；])',line):
            for start in range(0,len(sentence),240):
                part=sentence[start:start+240].strip()
                if not part:continue
                if count+len(part)>LIMIT or len(result)>=480:
                    partial=True
                    return
                count+=len(part)
                result[f"{prefix}-{len(result)+1}"]=part
    for k,block in getattr(lib,"blocks",{}).items():
        if isinstance(k,str) and re.fullmatch("P[0-9]+",k) and isinstance(block,str):
            for original in block.splitlines():add(k,original)
    reports=mark.get('reports',[])
    for i,r in enumerate(reports,1):
        for line in r['lines']:add('C'+str(i),line)
    if isinstance(extra,dict):
        evidence=extra.get('evidence')
        if isinstance(evidence,dict):
            value=evidence.get('text','')
            if not isinstance(value,str) or len(value)>50000:raise ValueError('请按单板拆分表格')
            for line in value.splitlines():add('E1','用户工程摘要，版号待核 · '+line)
        for key,prefix,label in [('note','U1','用户补充，待核实'),('vision','V1','AI 识图，待核实')]:
            value=extra.get(key,'')
            if not isinstance(value,str) or len(value)>3000:raise ValueError('补充内容过长')
            for line in value.splitlines():
                if line.strip():add(prefix,label+' · '+line)
    for name in mark.get("entries",[]):
        add("F1","公开附件目录，仅文件名，内容及版本未确认 · "+name)
    for k,block in mark.get("publicSections",{}).items():
        if not re.fullmatch(r"[AD]\d+",k) or not isinstance(block,str):
            continue
        for line in block.splitlines():
            if re.search(r"(?i)(?:^|\s)(?:[a-z]:[\\/]|\\\\|/(?:users|home|private|mnt|var)/)|(?:\.\.[/\\])",line):
                omitted+=1
                continue
            add(k,line)
    for line in mark.get("tables",[]):
        add("B1","公开物料行 · "+line)
    summary={"入选字符":count,"入选片段":len(result),"已过滤行":omitted,
             "范围":"按容量截取" if partial else "全部可用脱敏片段",
             "采集提示":"采集可能截断" if mark.get("clipped") else "仅限已加载文字，不含图片与未解析内容",
             "附件目录或物料行":sum(k.startswith(("F","B","A","D")) for k in result)}
    if any(k.startswith('E') for k in result):summary['工程摘要行']=sum(k.startswith('E') for k in result)
    if reports:summary['压缩包']=[{k:r[k] for k in ('files','read','status')} for r in reports]
    if mark.get('images'):summary['正文图片数']=mark['images']
    if isinstance(extra,dict) and (extra.get('vision') or extra.get('note')):
        summary['采集提示']='含已选识图文字或用户补充，不含原图和未解析内容'
        summary['补充及识图片段']=sum(k.startswith(('V','U')) for k in result)
    return result,summary
