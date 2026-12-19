"""Conservative public HTML/text anchor extraction. Nothing here follows an outlink."""
from html.parser import HTMLParser
import re
from urllib.parse import urljoin, urlsplit

HOST="oshwhub.com"
PATH=re.compile(r"/([A-Za-z0-9][A-Za-z0-9_-]{0,77})/([A-Za-z0-9][A-Za-z0-9_-]{0,124})/?\Z")
SCOPE=("登录","注册","购买","下单","立即购买","插件","安装包",".exe",".msi",".bat",".cmd","加群","微信","赞助")
LABELS=("网盘","资料","附件","下载","固件","源码","图纸","原理图","工程","BOM","物料","教程","演示","说明","复刻")
EXCLUDED=("script","style","head","template","noscript","iframe","nav","footer","form","header","aside")
FOLDERS = {"pan.quark.cn":"/s/","pan.baidu.com":"/s/","www.alipan.com":"/s/","www.aliyundrive.com":"/s/",
           "www.bilibili.com":"/video/","github.com":"/","gitee.com":"/"}
ROLES=(
    (("原理图","图纸","PCB","绘制电路","EDA"),"required","图纸 / 工程"),
    (("物料","BOM"),"required","物料清单"),
    (("固件","HEX","BIN","烧录"),"required","固件候选"),
    (("源码","代码","GitHub","Gitee"),"conditional","源码候选"),
    (("教程","演示","视频"),"optional","教程 / 演示"),
    (("外壳","结构","STL","STEP"),"conditional","结构文件"),
)


def canonicalize(url):
    if (not isinstance(url,str) or len(url)>2300 or any(ch in url for ch in ("\r","\n","\t"))
            or any(ord(ch)<32 or ord(ch)==127 for ch in url)):
        raise ValueError("请粘贴完整的嘉立创开源硬件平台 HTTPS 工程网址。")
    try:
        p=urlsplit(re.split(r"[?#]",url.strip(),maxsplit=1)[0])
    except ValueError:
        raise ValueError("工程网址无效。") from None
    if p.scheme!="https" or p.netloc.lower()!=HOST or not PATH.fullmatch(p.path):
        raise ValueError("只支持 https://oshwhub.com/作者/工程。不要粘贴网盘、登录页或其他网站。")
    # Drop tracking, fragments and anything not part of stable project identity.
    return "https://"+HOST+p.path.rstrip("/")


def clean(value,limit=125):
    return " ".join(value.split())[:limit].strip()


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip=[]
        self.block=[]
        self.pending=[]
        self.anchor=None
        self.h1=None
        self.title=""
        self.og=""
        self.records=[]
        self.keep=""  # most recent short heading/description block, not arbitrary raw page text

    def handle_starttag(self,tag,attrs):
        if tag=="meta" and not any(x!="head" for x in self.skip):
            a=dict(attrs)
            if a.get("property")=="og:title" and isinstance(a.get("content"),str):
                self.og=clean(a["content"])
        if tag in EXCLUDED:
            self.skip.append(tag)
            return
        if self.skip:
            return
        if tag in ("p","li","section","article","h1","h2","h3","br","tr","div"):
            self._flush()
        if tag=="a":
            if self.anchor:
                self.handle_endtag("a")
            self.anchor=(dict(attrs).get("href"),[])
        if tag=="h1":
            self.h1=[]

    def handle_endtag(self,tag):
        if tag in EXCLUDED:
            if self.skip and tag==self.skip[-1]:
                self.skip.pop()
            return
        if self.skip:
            return
        if tag=="a" and self.anchor:
            self.pending.append((self.anchor[0],clean(" ".join(self.anchor[1]))))
            self.anchor=None
        if tag=="h1" and self.h1 is not None:
            self.title=self.title or clean(" ".join(self.h1))
            self.h1=None
        if tag in ("p","li","section","article","h1","h2","h3","tr","div"):
            self._flush()

    def handle_data(self,data):
        if self.skip:
            return
        self.block.append(data[:160])
        if self.anchor:
            self.anchor[1].append(data[:160])
        if self.h1 is not None:
            self.h1.append(data[:160])

    def _flush(self):
        ctx=clean(" ".join(self.block),160)
        if len(self.records)<200:
            self.records.extend(((link,label,ctx or self.keep) for link,label in self.pending[:200-len(self.records)]))
        self.pending.clear()
        self.block.clear()
        self.keep=ctx or self.keep

    def close(self):
        super().close()
        self._flush()


def asset_url(link,source):
    # Do not display arbitrary hosts, userinfo, IPs, queries or traversal as actionable.
    if not isinstance(link,str) or not re.fullmatch(r"[A-Za-z0-9%:/._~?=+&#-]{1,850}",link):
        return None
    raw=urlsplit(link)
    if link.startswith("//") or not (raw.scheme=="https" or link.startswith("/")):
        return None
    p=urlsplit(urljoin(source,link))
    host=p.netloc
    path=p.path
    if "%" in path or "//" in path or any(segment in (".","..") for segment in raw.path.split("/")):
        return None
    if host==HOST:
        if not path.startswith(urlsplit(source).path+"/") or not path.lower().endswith((".zip",".7z",".pdf",".hex",".bin",".csv",".eprj3",".stl")):
            return None
    elif not host in FOLDERS or not path.startswith(FOLDERS[host]):
        return None
    elif host in ("github.com","gitee.com") and not re.match(r"^/[\w.-]+/[\w.-]+(?:/|$)",path):
        return None
    elif host=="www.bilibili.com" and not re.fullmatch(r"/video/(?:BV[A-Za-z0-9]+|av[0-9]+)/?",path):
        return None
    elif host not in ("github.com","gitee.com","www.bilibili.com") and not re.fullmatch(r"/s/[A-Za-z0-9_-]+/?",path):
        return None
    return "https://"+host+path


def list_items(anchors,source,location):
    out=[]
    urls=set()
    for href,label,ctx in anchors:
        url=asset_url(href,source)
        if not url or url in urls or len(out)>=12:
            continue
        label=clean(label or ctx,85)
        signals=label.casefold()
        if any(token in signals for token in SCOPE) or not any(token in signals for token in LABELS):
            continue
        if "pan.quark.cn/" in url or "pan.baidu.com/" in url or "www.alipan.com/" in url or "aliyundrive.com/" in url:
            priority,category="required","资料包候选"
        elif "bilibili.com/video/" in url:
            priority,category="optional","教程 / 演示"
        else:
            priority,category=next(((priority,text) for words,priority,text in ROLES
                                     if any(word.casefold() in signals for word in words)),("conditional","资料候选"))
        urls.add(url)
        out.append(dict(title=category,priority=priority,url=url,
                        note=f"依据{location}的文字「{label}」。仅列链接；版本、内容和提取码请回原页核实。"))
    for category in ("资料包候选","固件候选","图纸 / 工程"):
        variants=[x for x in out if x["title"]==category]
        if len(variants)>1:
            for x in variants:
                x["priority"]="conditional"
                x["note"]+=" 有多个候选，请先按板版或作者版本说明选取，不必全下。"
    return out


def parse_html(html,source,location="公开网页链接"):
    page=_Page()
    page.feed(html)
    page.close()
    return page.title or page.og,list_items(page.records,source,location)


def parse_paste(text,source):
    if not isinstance(text,str) or len(text)>48000:
        raise ValueError("请只粘贴原页的公开资料说明（最多 48000 字）。")
    if text.lstrip().startswith(("<!DOCTYPE","<!doctype","<html","<p","<a","<div")):
        return parse_html(text,source,location="粘贴的未核验描述")
    links=[]
    for line in text.splitlines()[:450]:
        for m in re.finditer(r"https://[A-Za-z0-9%:/._~?=+&#-]{1,850}",line):
            label=clean(re.sub(r"https://\S+", "", line),125)
            links.append((m.group().rstrip("."),label,label))
            if len(links)>=200:
                return "",list_items(links,source,"粘贴的未核验文字")
    return "",list_items(links,source,"粘贴的未核验文字")
