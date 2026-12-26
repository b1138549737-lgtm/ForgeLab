"""Restricted adapters for source-linked public resources. No credentials or execution."""
import json
import re
import time
from pathlib import PurePosixPath
from urllib.parse import urlsplit, unquote
from src.web_intake.public_page import _PinnedHTTPS, _remaining
from src.intake.bom_file import _archive, decode_file, MAX_BYTES
from .reader import cleaned

HOSTS = {"image.easyeda.com", "image.lceda.cn", "oshwhub.com", "static.oshwhub.com", "api.github.com", "raw.githubusercontent.com"}
from .depth import SOURCE, PRIVATE, extract
EXT = SOURCE | {".pdf",".txt",".md",".csv",".tsv",".xlsx",".zip",".rst"}
CAD = {".stl",".step",".stp",".dxf",".dwg",".kicad_pcb",".epro",".eprj3",".3mf",".gbr",".bin",".hex",".pdf",".ino",".c",".cpp",".py",".yaml",".toml",".uvprojx",".ioc",".h",".xls",".rar",".7z",".uf2"}
DOCS = {".txt",".md",".rst"}
GITHUB = re.compile(r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_][A-Za-z0-9_.-]{0,99})(?=/|[?#\s)]|$)",re.I)


def get(url, limit=MAX_BYTES, raw=False):
    p=urlsplit(url)
    if (p.scheme!="https" or p.netloc not in HOSTS or p.fragment or
            (p.query and not (p.netloc=="api.github.com" and p.query=="recursive=1")) or
            any(c in unquote(p.path) for c in ("\\","\r","\n","\0","?","#")) or
            ".." in unquote(p.path).split("/")):
        raise ValueError("URL")
    if p.hostname=="image.lceda.cn" and re.fullmatch(r"/oshwhub/[a-fA-F0-9]{32}\.(?:png|jpe?g)",p.path,re.I):
        pass
    elif p.hostname in {"image.easyeda.com","image.lceda.cn"} and re.fullmatch(r"/oshwhub/pullImage/[a-fA-F0-9]{32}\.(?:png|jpe?g)",p.path,re.I):
        pass
    elif p.hostname=="image.easyeda.com":
        raise ValueError("URL")
    elif p.hostname=="image.lceda.cn" and not re.fullmatch(r"/(?:attachments|oshwhub/project|pullimage)/[\w/-]+\.[a-zA-Z0-9]{1,8}",p.path):
        raise ValueError("URL")
    deadline=time.monotonic()+15
    conn=_PinnedHTTPS(p.hostname,deadline)
    try:
        conn.connect()
        conn.request("GET",p.path+("?"+p.query if p.query else ""),
                     headers={"User-Agent":"ForgeLab-public-project-review","Accept-Encoding":"identity",
                              "Accept":"application/vnd.github.raw+json" if raw else "*/*"})
        res=conn.getresponse()
        if res.status!=200:
            raise ValueError("HTTP "+str(res.status))
        if res.headers.get_content_type()=="text/html" or res.getheader("Content-Encoding","identity")!="identity":
            raise ValueError("not_file")
        out=bytearray()
        while len(out)<=limit:
            if conn.sock:
                conn.sock.settimeout(_remaining(deadline))
            buf=res.read1(min(65536,limit+1-len(out)))
            if not buf:
                if res.getheader("Content-Length") is not None and not res.chunked and len(out)!=int(res.getheader("Content-Length")):
                    raise OSError("incomplete")
                return bytes(out)
            out.extend(buf)
        raise ValueError("size")
    finally:
        conn.close()


def repository(repo,exact_name=None):
    if not GITHUB.fullmatch("https://github.com/"+repo):
        raise ValueError("repo")
    api="https://api.github.com/repos/"+repo+"/git/"
    tree=json.loads(get(api+"trees/HEAD?recursive=1",4*1024*1024))
    files=[]
    for x in tree["tree"]:
        name=x.get("path","")
        if (x["type"]!="blob" or x.get("mode")=="120000" or
                not re.fullmatch("[0-9a-f]{40}",x["sha"]) or
                re.search(r"(?i)(?:^|/)(?:\.|node_modules/|venv/)|secret|token|passwd|credential|password|wifi|private",name)):
            continue
        path=PurePosixPath(name)
        if exact_name and path.name!=exact_name:continue
        ext=path.suffix.lower()
        if ext not in EXT|CAD:
            continue
        priority=-1 if re.search(r"(?i)(build_and_flash|assembly|getting.started|quick.start|复刻指南|装配说明|BOM.*[.](xlsx|csv)|gerber.*zip)$",path.stem if ext==".md" else path.name) else 0 if re.search(r"(?i)bom|物料|清单|gerber|原理图|装配|打印|焊接|固件|复刻|教程",name) else 1 if path.name.lower().startswith("readme") else 2 if ext in {".bin",".stl",".step",".zip",".csv",".xlsx",".ino",".uf2",".uvprojx"} else 4 if ext in {".c",".h",".cpp",".py"} else 3
        files.append((priority,len(path.parts),name,api+"blobs/"+x["sha"],x.get("size",0)))
    return tree["sha"],sorted(files)[:80],bool(tree.get("truncated") or len(files)>80)


def inspect(name,blob):
    ext=PurePosixPath(name).suffix.lower()
    if not blob or len(blob)>MAX_BYTES or ext not in EXT:
        raise ValueError("unsupported")
    if blob.startswith(b"version https://git-lfs.github.com"):
        raise ValueError("lfs_pointer")
    if ext in SOURCE or ext=='.pdf':
        return extract(name,blob)
    if ext in DOCS:
        if b"\0" in blob:
            raise ValueError("binary")
        try:
            body=blob.decode("utf-8-sig")
        except UnicodeDecodeError:
            body=blob.decode("gb18030")
        lines=[cleaned(s)[:360] for s in body.splitlines()[:1200] if s.strip()]
        return "\n".join(t for t in lines if t)[:4200]
    result=[]
    if ext==".zip":
        with _archive(blob) as z:
            paths=[f for f in z.infolist() if not f.is_dir()]
            result.append(f"包内 {len(paths)} 文件，仅核对目录、部分说明和可读表格；未验证模型或程序。")
            for f in sorted(paths,key=lambda f:PurePosixPath(f.filename).suffix.lower() not in CAD|EXT)[:40]:
                result.append(cleaned(f.filename)[:84])
            notes=[f for f in paths if f.file_size<=65536 and
                   re.search(r"(?i)(?:readme|说明|必读|注意|装配|教程)[^/]*\.(?:md|txt)$",f.filename)]
            for note in notes[:2]:
                try:
                    text=inspect(note.filename,z.read(note))
                except (ValueError,RuntimeError):
                    continue
                result.append(cleaned(note.filename)+" 摘录 "+text[:550])
            deep=[f for f in paths if f.file_size<=2000000 and not PRIVATE.search(f.filename)
                  and PurePosixPath(f.filename).suffix.lower() in SOURCE|{'.pdf'}]
            deep.sort(key=lambda f:not re.search(r'(?i)main[.]|[.]ino$|教程|说明|guide',f.filename))
            for member in deep[:3]:
                try:
                    body=extract(member.filename,z.read(member))
                except Exception:
                    continue
                if body:
                    result.insert(1,cleaned(member.filename)+' 内容摘录 '+body[:750])
    try:
        sheets=decode_file(name,blob)
    except ValueError:
        if ext!=".zip":
            raise
        sheets=[]
    for sheet in sheets[:4]:
        result.append(f"{cleaned(sheet['title'])} 共 {len(sheet['rows'])} 行")
        result.append("名称 | 型号 | 规格 | 封装 | 编码 | 数量 | 位号 | 状态 | 备注")
        for r in sheet["rows"][:100]:
            result.append(cleaned(" | ".join(str(r[k] or "—") for k in ("name","model","spec","package","code","qty","ref","status","note")))[:140])
    if not result and ext in {".csv",".tsv"}:
        return "普通表格，未判定为BOM。\n"+"\n".join(cleaned(s)[:160] for s in blob.decode("utf-8-sig").splitlines()[:24])
    return "\n".join(result)[:5500]
