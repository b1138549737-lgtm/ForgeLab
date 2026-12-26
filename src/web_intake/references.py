"""Classify source-linked browser handoffs. Pure metadata: no probing or opening links."""
import re
from urllib.parse import parse_qs, quote, unquote, urljoin, urlsplit

_HOST=re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})\Z")
_PRIVATE=(".localhost",".local",".internal",".lan",".home.arpa",".invalid",".test",".onion")
_EXE=re.compile(r"(?i)\.(?:exe|msi|msp|appx|msix|cmd|bat|ps1|psm1|vbs|dll|scr|com|reg|lnk|jar|hta|apk|sh|deb|rpm|pkg|dmg|iso|js|py)(?:\.|/|$)")
_ARTIFACT=re.compile(r"(?i)\.(?:zip|7z|rar|tar\.gz|tgz|pdf|md|txt|csv|xlsx?|ods|"
                     r"eprj3|epro|esch2|epcb2|kicad_(?:pro|sch|pcb)|gerber|gbr|stl|stp|step|hex|bin|uf2)\Z")
_VERSION=re.compile(r"(?i)(?<![a-z0-9])v?([0-9]{1,4}\.[0-9]{1,4}(?:\.[0-9]{1,4}){0,2})(?![a-z0-9]|\.[0-9])")
_INTENT=re.compile(r"资料|附件|源码|下载|发布|工程|图纸|电路|固件|教程|说明|源文件|版本|release|download|asset|schematic|firmware|BOM|readme|source",re.I)
_NETDISK={
    "pan.quark.cn":(r"/s/[\w-]+/?","夸克网盘"),"pan.baidu.com":(r"/s/[\w-]+/?","百度网盘"),
    "www.alipan.com":(r"/s/[\w-]+/?","阿里云盘"),"www.aliyundrive.com":(r"/s/[\w-]+/?","阿里云盘"),
    "pan.xunlei.com":(r"/s/[\w-]+/?","迅雷网盘"),"www.123pan.com":(r"/s/[\w-]+/?","123云盘"),
    "www.123865.com":(r"/s/[\w-]+/?","123云盘"),"cloud.189.cn":(r"/t/[\w-]+/?","天翼云盘"),
    "share.weiyun.com":(r"/[\w-]+/?","腾讯微云"),"drive.google.com":(r"/file/d/[\w-]+(?:/view)?/?","Google Drive"),
}
_BILI={"www.bilibili.com","bilibili.com","m.bilibili.com"}
_YT={"www.youtube.com","youtube.com","m.youtube.com","youtu.be"}
_GH_RELEASE=re.compile(r"^/[\w.-]+/[\w.-]+/releases/download/([^/]+)/([^/]+)$")
_GH_PAGE=re.compile(r"^/[\w.-]+/[\w.-]+(?:/(?:releases|tree|blob|wiki)(?:/[^?#]*)?)?/?$")
_GH_ARCHIVE=re.compile(r"^/[\w.-]+/[\w.-]+/(?:zip|tar\.gz)/refs/(?:heads|tags)/[^?#]+$")
_OSHW=re.compile(r"^/[\w-]+/[\w-]+/?$")


def _normalized(link,base):
    if (not isinstance(link,str) or not link or len(link)>1800 or
            any(ord(ch)<32 or ord(ch)==127 for ch in link) or link.startswith("//") or "\\" in link):
        return None
    try:
        raw=urlsplit(link.strip())
        if raw.scheme and raw.scheme!="https":
            return None
        p=urlsplit(urljoin(base,link))
        host=p.netloc.casefold()
    except ValueError:
        return None
    if p.scheme!="https" or not _HOST.fullmatch(host) or host.startswith("localhost.") or host.endswith(_PRIVATE):
        return None
    try:
        before=unquote(raw.path,errors="strict")
        decoded=unquote(p.path,errors="strict")
    except UnicodeError:
        return None
    if (re.search(r"[/]{2}|[\\%?#\x00-\x1f\x7f]",decoded) or
            len(before.split("/"))!=len(raw.path.split("/")) or
            any(seg in (".","..") for seg in before.split("/")) or _EXE.search(decoded)):
        return None
    return p,host,decoded or "/"


def _attachment_label(filename,label):
    x=filename.casefold()
    if re.search(r"\.(?:eprj3|epro|esch2|epcb2|kicad_(?:pro|sch|pcb)|gerber|gbr)$",x):
        return "图纸／工程"
    if re.search(r"\.(?:stl|stp|step)$",x):
        return "结构文件"
    if re.search(r"\.(?:bin|hex|uf2)$",x):
        return "升级／OTA" if re.search(r"ota|升级|update|(?:^|[-_.])patch(?:[-_.]|$)",filename+" "+label,re.I) else "固件"
    if re.search(r"BOM|物料|器件清单",filename+" "+label,re.I):
        return "物料清单"
    if re.search(r"\.(?:zip|7z|rar|tar\.gz|tgz)$",x):
        return "资料包"
    return "说明／表格"


_NAMED=re.compile(r"""(?i)(?<![\w.])([A-Za-z0-9_\u3400-\u9fff][A-Za-z0-9_.\-\u3400-\u9fff()（）]{0,100}\.(?:zip|7z|rar|tar\.gz|tgz|pdf|md|txt|csv|xlsx?|ods|eprj3|epro|esch2|epcb2|kicad_(?:pro|sch|pcb)|gerber|gbr|stl|stp|step|hex|bin|uf2))(?![\w.-])""")


def named_files(value):
    if not isinstance(value,str):
        return ()
    return tuple(dict.fromkeys(m.group(1) for m in _NAMED.finditer(value) if not _EXE.search(m.group(1))))[:12]


def _version(*evidence):
    values={m.group(1) for v in evidence for m in _VERSION.finditer(v)}
    return next(iter(values)) if len(values)==1 else "未标注"


def named_reference(filename,source_url,label=""):
    """A visible filename, not a guessed path under the source domain."""
    if filename not in named_files(filename):
        return None
    return dict(access_kind="author_page",provider=(urlsplit(source_url).hostname or ""),title=_attachment_label(filename,label)+" · "+filename,
                filename=filename,url=None,action_url=source_url,authorship="linked_by_source",priority="conditional",
                version="未标注",note="原页正文可见的文件名。请在作者页按文件名查找；没有直链，未下载或核对内容。")


def classify_reference(href,source_url="",label="",*,authorship="linked_by_source"):
    """Return one suitable reference, or None. A host/path shape is not a download test."""
    normalized=_normalized(href,source_url)
    if not normalized:
        return None
    p,host,path=normalized
    base="https://"+host+quote(path,safe="/-._~!$&'()+,;=:@")
    source_host=urlsplit(source_url).hostname if source_url else ""
    label=label if isinstance(label,str) else ""
    authority=authorship if authorship in ("linked_by_source","source_page","pasted_unverified","unknown") else "unknown"
    def row(kind,provider,title,*,filename="",action=base,note="",version=None,priority="conditional"):
        return dict(access_kind=kind,provider=provider,title=title,filename=filename,
                    url=base if action is None else action,action_url=action,note=note,authorship=authority,
                    priority=priority,version=version or _version(label,filename))
    if host in _BILI and re.fullmatch(r"/video/(?:BV[A-Za-z0-9]{7,20}|av[0-9]{1,18})/?",path):
        return row("tutorial","哔哩哔哩","视频教程／资料入口",
                   action="https://www.bilibili.com"+path.rstrip("/")+"/",priority="optional",
                   note="视频详情入口；未检查视频、评论或是否适配所选板版。")
    if host in _YT:
        vid=path.lstrip("/") if host=="youtu.be" else ((parse_qs(p.query).get("v") or [""])[0] if path=="/watch" else "")
        if re.fullmatch(r"[A-Za-z0-9_-]{11}",vid):
            return row("tutorial","YouTube","视频教程／资料入口",priority="optional",
                       action="https://www.youtube.com/watch?v="+vid,
                       note="视频详情入口；未检查视频、评论或是否适配所选板版。")
    if host=="b23.tv" and re.fullmatch(r"/[A-Za-z0-9]{3,18}/?",path):
        return row("tutorial","哔哩哔哩短链","B 站短链／教程线索",priority="optional",action=None,
                   note="短链未展开，目标无法确认；回作者原页查看完整视频地址。")
    if host in _NETDISK and re.fullmatch(_NETDISK[host][0],path,re.ASCII):
        return row("netdisk",_NETDISK[host][1],"网盘／浏览器领取",
                   note="原入口，未访问网盘、验证权限或读取文件。请按作者原页说明领取。")
    release=_GH_RELEASE.fullmatch(path) if host in ("github.com","gitee.com") else None
    archive=_GH_ARCHIVE.fullmatch(path) if host=="codeload.github.com" else None
    name=path.rstrip("/").rsplit("/",1)[-1]
    filename=unquote(name)
    if not path.endswith("/") and _ARTIFACT.search(filename) and (
            release or (source_host==host and (bool(_INTENT.search(label)) or filename.casefold() in label.casefold())) or
            (host=="raw.githubusercontent.com" and source_host in ("raw.githubusercontent.com","github.com"))):
        provider="GitHub" if host in ("github.com","raw.githubusercontent.com") else "Gitee" if host=="gitee.com" else host
        return row("direct_artifact",provider,_attachment_label(filename,label)+" · "+filename,filename=filename,
                   note="来源列出的文件地址；未打开附件、验证可领取性、校验值或配套。不要运行下载包内程序。",
                   version=_version(label,filename,release.group(1) if release else ""))
    if (host in ("github.com","gitee.com") and _GH_PAGE.fullmatch(path) or archive or
            (host=="oshwhub.com" and _OSHW.fullmatch(path)) or
            (source_host==host and _INTENT.search(label) and not _ARTIFACT.search(filename)
             and not re.search(r"/(?:login|oauth|auth|signin|checkout)(?:/|$)",path,re.I))):
        provider={"github.com":"GitHub","codeload.github.com":"GitHub","gitee.com":"Gitee","oshwhub.com":"嘉立创开源硬件平台"}.get(host,host)
        return row("author_page",provider,"项目／发布页入口",
                   note="打开来源页后自行找对应板版与下载入口，不是已读取或可直接取得的附件。")
    return None
