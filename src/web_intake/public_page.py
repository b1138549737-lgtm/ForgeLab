"""Read one explicit unauthenticated HTTPS article. Never follow material links or redirects."""
import http.client
import ipaddress
import queue
import re
import socket
import ssl
import threading
import time
import zlib
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urlsplit

from . import PET, PET_PACK, _VERSION, _snapshot
from .fetch import FetchError, _remaining, _stop_socket
from .materials import _SAFE_CLOUD, _lines, analyze_sources, sanitize_ai_materials
from .references import classify_reference, named_files, named_reference

_MAX_HTML=2*1024*1024
_TIMEOUT=7.0
_READ_BUDGET=26000
_MAX_EVENTS=48000
_MAX_DEPTH=110
_DNS_BUSY=threading.Lock()
_FETCH_BUSY=threading.Lock()
_BILI={"bilibili.com","www.bilibili.com","m.bilibili.com"}
_CLOUD=set(_SAFE_CLOUD)|{"quark.cn","baidu.com","alipan.com","aliyundrive.com","pan.123pan.com",
    "123pan.com","123865.com","onedrive.live.com","1drv.ms","dropbox.com","www.dropbox.com","mega.nz"}
_LOCAL_SUFFIX=(".localhost",".local",".internal",".lan",".home.arpa",".invalid",".test",".onion")
_NONARTICLE=re.compile(r"(?i)(?:^|/)(?:login|signin|sign-in|oauth|auth|logout|subscribe|checkout)(?:/|$)|"
                       r"\.(?:zip|rar|7z|tar|gz|bin|hex|uf2|elf|eprj3|stl|pdf|exe|msi|png|jpg|mp4)(?:/|$)")
_DNS_LABEL=re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
_FORMATS=("text/html","application/xhtml+xml","text/plain")


def canonicalize_public_url(url):
    if not isinstance(url,str) or len(url)>2600 or any(ord(c)<32 or ord(c)==127 for c in url):
        raise ValueError("请输入一条有效的公开 HTTPS 项目或说明网址。")
    try:
        p=urlsplit(re.split(r"[?#]",url.strip(),maxsplit=1)[0])
        h=p.hostname or ""
        port=p.port
        h=h.encode("idna").decode("ascii").lower()
    except (ValueError,UnicodeError):
        raise ValueError("公开网址格式无效。") from None
    if (p.scheme!="https" or re.search(r"[@\\%\[\]]",p.netloc)
            or p.netloc.endswith(":") or port not in (None,443) or len(h)>253 or "." not in h
            or not all(_DNS_LABEL.fullmatch(k) for k in h.split("."))
            or not re.fullmatch(r"(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})",h.split(".")[-1])
            or h.endswith(_LOCAL_SUFFIX) or h.startswith("localhost.")):
        raise ValueError("只支持 HTTPS 公网域名与 443 端口；不接受 IP、账号、内网地址或其他协议。")
    if h in _CLOUD or h=="b23.tv" or h.startswith("lanzou") or ".lanzou" in h:
        raise ValueError("这是网盘或短链入口，不自动访问；请粘贴原作者公开说明或可见文件名。")
    parts=[]
    for segment in (p.path or "/").split("/"):
        if re.search(r"%(?![0-9A-Fa-f]{2})",segment):
            raise ValueError("路径编码无效。")
        try:
            value=unquote(segment,errors="strict")
        except UnicodeError:
            raise ValueError("路径编码无效。") from None
        if value in (".","..") or re.search(r"[/\\%?#\x00-\x1f\x7f]",value):
            raise ValueError("路径包含不支持的编码或跳转。")
        parts.append(quote(value,safe="-._~!$&'()+,;=:@"))
    path="/".join(parts)
    if "//" in path or len(path)>1600 or _NONARTICLE.search(unquote(path)):
        raise ValueError("只读取公开说明页，不读取登录页面、附件或程序。")
    if h in _BILI and not re.fullmatch(r"/video/(?:BV[A-Za-z0-9]{7,20}|av[0-9]{1,18})/?",path):
        raise ValueError("B 站仅支持公开视频详情链接，不读取账号、评论或其他页面。")
    return "https://"+h+path


def _public_ip(address):
    ip=ipaddress.ip_address(address)
    if not ip.is_global or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_private:
        return False
    if ip.version==4:
        return not any(ip in ipaddress.ip_network(c) for c in ("192.0.0.0/24","192.88.99.0/24","100.64.0.0/10"))
    return (not (ip.ipv4_mapped or ip.teredo or ip.sixtofour or "%" in address)
            and ip in ipaddress.ip_network("2000::/3")
            and not any(ip in ipaddress.ip_network(c) for c in ("2001::/23","2001:db8::/32","3fff::/20")))


def _resolve(host,deadline):
    if not _DNS_BUSY.acquire(blocking=False):
        raise FetchError("上次 DNS 解析尚未结束，请稍后再试。")
    done=queue.Queue(maxsize=1)
    def lookup():
        try:
            result=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
        except Exception:
            result=None
        finally:
            _DNS_BUSY.release()
        done.put(result)
    thread=threading.Thread(target=lookup,daemon=True)
    try:
        thread.start()
    except RuntimeError:
        _DNS_BUSY.release()
        raise FetchError("无法启动 DNS 查询。") from None
    try:
        answers=done.get(timeout=_remaining(deadline))
    except queue.Empty:
        raise TimeoutError from None
    if not answers:
        raise FetchError("无法解析公开域名。")
    endpoints=[]
    for family,_,_,_,address in answers:
        if (family not in (socket.AF_INET,socket.AF_INET6) or address[1]!=443
                or (family==socket.AF_INET6 and address[3]!=0)
                or (family==socket.AF_INET)==(":" in address[0]) or not _public_ip(address[0])):
            raise FetchError("DNS 返回非公网或不受支持的地址，未进行连接。")
        if (family,address) not in endpoints:
            endpoints.append((family,address))
    return endpoints


class _PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self,host,deadline):
        self.deadline=deadline
        super().__init__(host,443,timeout=_TIMEOUT,context=ssl.create_default_context())

    def connect(self):
        for family,address in _resolve(self.host,self.deadline):
            raw=socket.socket(family,socket.SOCK_STREAM)
            try:
                raw.settimeout(_remaining(self.deadline))
                raw.connect(address)  # IP pinned; never perform a second lookup
                raw.settimeout(_remaining(self.deadline))
                self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
                return
            except TimeoutError:
                raw.close()
                raise
            except OSError:
                raw.close()
        raise FetchError("无法与公网地址建立 TLS 连接。")


def _fetch_public(source):
    if source!=canonicalize_public_url(source):
        raise ValueError("应先规范化公开网址。")
    return _resource(source)


def public_bom_bytes(url,project):
    # Only an explicit first-party link already seen in the page; no redirects or account.
    link=classify_reference(url,project,"物料表")
    if (not link or link.get("access_kind")!="direct_artifact" or link["url"]!=url
        or urlsplit(project).hostname!="oshwhub.com" or urlsplit(url).hostname!="oshwhub.com"
        or not re.search(r"(?i)\.(csv|xlsx|zip)$",urlsplit(url).path)):
        raise ValueError("仅自动读取站内公开的表格和 BOM 压缩包直链。")
    return _resource(url,attachment=True)


def _resource(source,attachment=False):
    if not _FETCH_BUSY.acquire(blocking=False):
        raise FetchError("已有一次公开页面读取，请稍后再试。")
    deadline=time.monotonic()+_TIMEOUT
    connection=response=timer=None
    try:
        p=urlsplit(source)
        connection=_PinnedHTTPS(p.hostname,deadline)
        connection.connect()
        sock=connection.sock
        sock.settimeout(_remaining(deadline))
        # Stop even trickling headers or a slowly dripped body at the total deadline.
        timer=threading.Timer(_remaining(deadline),_stop_socket,args=(sock,))
        timer.daemon=True
        timer.start()
        connection.request("GET",p.path,headers={"Accept":"*/*" if attachment else "text/html, application/xhtml+xml, text/plain",
            "Accept-Encoding":"identity","User-Agent":"ForgeLab (public article reader)"})
        response=connection.getresponse()
        if response.status!=200:
            raise FetchError(f"原站返回 HTTP {response.status}。没有使用账号、绕过限制或跟随跳转。")
        media=response.headers.get_content_type()
        if attachment:
            if media not in {"text/csv","text/plain","application/zip","application/octet-stream","application/x-zip-compressed",
                             "application/vnd.ms-excel","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}:
                raise FetchError("不是可读取的表格类型。")
        elif media not in _FORMATS or (media=="text/plain" and
               not re.search(r"(?i)(?:/(?:readme|license)(?:\.[a-z]{2,6})?$|\.(?:md|markdown|txt)$)",p.path)):
            raise FetchError("此网址没有返回说明页面；未读取附件正文。")
        encoding=response.headers.get("Content-Encoding","identity").strip().casefold()
        if encoding not in ("identity","gzip"):
            raise FetchError("原站返回了不支持的编码。")
        inflater=zlib.decompressobj(16+zlib.MAX_WBITS) if encoding=="gzip" else None
        if not attachment and response.headers.get_content_disposition()=="attachment" and media!="text/plain":
            raise FetchError("原站将响应标为附件；没有读取其正文。")
        size=response.headers.get("Content-Length")
        if size and (not size.isdecimal() or len(size)>10 or int(size)>_MAX_HTML):
            raise FetchError("页面超出读取大小限制。")
        buf=bytearray()
        wire=0
        while True:
            sock.settimeout(_remaining(deadline))
            block=response.read1(min(65536,_MAX_HTML+1-wire))
            if not block:
                break
            wire+=len(block)
            if wire>_MAX_HTML:
                raise FetchError("页面传输超出读取大小限制。")
            if inflater is None:
                buf.extend(block)
            else:
                buf.extend(inflater.decompress(block,_MAX_HTML+1-len(buf)))
                if len(buf)>_MAX_HTML or inflater.unconsumed_tail:
                    raise FetchError("页面解压后超出读取大小限制。")
                if inflater.unused_data:
                    raise FetchError("原站返回了异常的压缩正文。")
            if len(buf)>_MAX_HTML:
                raise FetchError("页面超出读取大小限制。")
        if inflater is not None and not inflater.eof:
            raise FetchError("压缩正文不完整。")
        _remaining(deadline)
        if attachment:
            return bytes(buf)
        enc=(response.headers.get_content_charset() or "utf-8").casefold()
        if enc not in ("utf-8","utf8","gb18030","gbk","gb2312","ascii"):
            raise FetchError("不支持这个网页的文字编码。")
        return bytes(buf).decode(enc),media
    except TimeoutError:
        raise FetchError("读取公开说明超时。") from None
    except zlib.error:
        raise FetchError("压缩正文无效。") from None
    except (OSError,http.client.HTTPException,ValueError):
        reason="读取公开说明超时。" if time.monotonic()>=deadline else "页面的网络、TLS 或内容读取失败。"
        raise FetchError(reason) from None
    finally:
        if timer is not None:
            timer.cancel()
        if response is not None:
            response.close()
        if connection is not None:
            connection.close()
        _FETCH_BUSY.release()


_VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
_HIDE={"script","style","head","template","noscript","iframe","textarea","pre","svg","form","nav","footer","aside","dialog"}
_BREAK={"p","div","section","h1","h2","h3","h4","li","tr","ul","ol","br","article","main","table","dd","dt"}
_HIDDEN_ROLE={"navigation","complementary","contentinfo","dialog","search"}
_CONTEXT_SKIP=re.compile(r"comment|repl(?:y|ies)|discussion|giscus|disqus|related|recommend|footer|sidebar|user-card|toolbar|login",re.I)
_BLOCKED=re.compile(r"访问被拦截|请先登录|登录后查看|验证后继续|访问被拒绝|人机验证|安全验证|开启\s*JavaScript|需要启用\s*JavaScript|"
                    r"verify you are human|access denied|just a moment|enable javascript|sign in to (?:view|continue)|"
                    r"log in to (?:view|continue)",re.I)
_HREF=re.compile(r"https://[A-Za-z0-9:/?&=%._~#+@-]{1,850}\Z",re.I)


class _Article(HTMLParser):
    """Capture only visible DOM text in positive scopes. No generic body scan."""
    def __init__(self,*,oshw=False):
        super().__init__(convert_charrefs=True)
        self.oshw=oshw
        self.frames=[]
        self.text={1:[],2:[],3:[]}
        self.counts={1:0,2:0,3:0}
        self.title=[]
        self.meta={}
        self.head_title=[]
        self.events=0
        self.anchors={1:[],2:[],3:[]}
        self.anchor=None
        self.tables={1:[],2:[],3:[]}
        self.table=self.row=self.cell=None
        self.spans=[]
        self.tab_chars=0

    def _event(self):
        self.events+=1
        if self.events>_MAX_EVENTS or len(self.frames)>_MAX_DEPTH:
            raise FetchError("静态页结构超出解析限制。")

    def _add(self,scope,text):
        if scope and self.counts[scope]<_READ_BUDGET:
            part=text[:_READ_BUDGET-self.counts[scope]]
            self.text[scope].append(part)
            self.counts[scope]+=len(part)

    def handle_starttag(self,tag,attrs):
        self._event()
        a={k:v or "" for k,v in attrs}
        if tag=="meta" and any(t=="head" for t,_,_,_ in self.frames):
            key=(a.get("property") or a.get("name","")).casefold()
            if key in ("description","og:description","og:title","og:type"):
                self.meta.setdefault(key,a.get("content","")[:3000])
        _,parent,hidden,in_h1=self.frames[-1] if self.frames else ("",0,False,False)
        tokens=" ".join((a.get("id",""),a.get("class",""),a.get("data-testid","")))
        itemprops=a.get("itemprop","").casefold().split()
        hidden=(hidden or tag in _HIDE or a.get("role") in _HIDDEN_ROLE or "hidden" in a
                or a.get("aria-hidden")=="true" or bool(_CONTEXT_SKIP.search(tokens))
                or bool(re.search(r"display\s*:\s*none|visibility\s*:\s*hidden",a.get("style",""),re.I)))
        own=(3 if (set(itemprops)&{"articlebody","description"} or
                   re.search(r"(?:project|article)[-_ ]description|markdown-body|readme",tokens,re.I)) else
             2 if tag=="article" else 1 if tag=="main" or a.get("role")=="main" else 0)
        if self.oshw:
            if re.search(r"(?:^|\s)(?:detail_(?:description-content|attachments|tinymce-content)__[A-Za-z0-9_-]+|"
                         r"appendixTable_table__[A-Za-z0-9_-]+|tinymce-content)(?:\s|$)",tokens):
                own=3
            elif re.search(r"(?:^|\s)detail_intro__[A-Za-z0-9_-]+(?:\s|$)",tokens):
                own=max(own,2)
        scope=max(own,parent)
        if scope and not hidden:
            if tag=="table" and len(self.tables[scope])<16:
                self.table=[]
                self.tables[scope].append(self.table)
                self.spans=[]
            elif tag=="tr" and self.table is not None and len(self.table)<820:
                self.row=[]
                self.table.append(self.row)
            elif tag in ("th","td") and self.row is not None and len(self.row)<55:
                self.cell=[]
                self.span=int(a["colspan"]) if re.fullmatch(r"[1-9]\d?",a.get("colspan","")) else 1
                if a.get("rowspan","1")!="1":
                    self.spans.append(self.table)
            if tag in _BREAK:
                self._add(scope,"\n")
            if tag=="a" and a.get("href") and len(a["href"])<=1600 and len(self.anchors[scope])<40:
                self.anchor=(scope,a["href"],[])
        if tag not in _VOID:
            self.frames.append((tag,scope,hidden,in_h1 or tag=="h1"))

    def handle_endtag(self,tag):
        self._event()
        for i in range(len(self.frames)-1,-1,-1):
            t,scope,hidden,_=self.frames[i]
            if t==tag:
                if not hidden and tag in ("th","td") and self.cell is not None and self.row is not None:
                    self.row.extend([" ".join(self.cell).strip()]+[""]*(min(55,self.span)-1))
                    self.cell=None
                elif not hidden and tag=="tr":
                    self.row=self.cell=None
                elif not hidden and tag=="table":
                    if self.spans and self.table is not None:
                        self.table.clear()
                    self.table=self.cell=self.row=None
                if tag=="a" and self.anchor:
                    a_scope,href,labels=self.anchor
                    self.anchors[a_scope].append((href," ".join(labels)))
                    self.anchor=None
                if not hidden and tag in _BREAK:
                    self._add(scope,"\n")
                del self.frames[i:]
                return

    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def handle_data(self,data):
        self._event()
        _,scope,hidden,in_h1=self.frames[-1] if self.frames else ("",0,False,False)
        if self.frames and self.frames[-1][0]=="title" and len(self.head_title)<3:
            self.head_title.append(data[:220])
        if scope and not hidden:
            if self.cell is not None and self.tab_chars<48000 and data.strip():
                self.cell.append(data[:1700])
                self.tab_chars+=len(data)
            if self.anchor is not None and len(self.anchor[2])<8:
                self.anchor[2].append(data[:130])
            if in_h1 and len(self.title)<3:
                self.title.append(data[:220])
            if data.strip():
                self._add(scope,data+" ")


def _short(value,cap):
    # A full supplied string is sanitized before slicing so a key can't straddle the display boundary.
    try:
        return sanitize_ai_materials(value)[:cap]
    except ValueError:
        return ""


def _available(source,title,excerpt,items,detail):
    return dict(title=title or "公开说明",source_url=source,source_status="live",source_detail=detail,
                public_excerpt=excerpt,items=items,
                next_action=("按原发布说明核实同版材料，再手动下载并在 ForgeLab 清点。" if items else
                             "页面可读，但没有明确材料线索。找作者的下载说明，或补贴视频简介／文件名。"))


def _unavailable(source,reason):
    if source.rstrip("/")==PET:
        payload=_snapshot(reason)
        payload["public_excerpt"]=""
        return payload
    return dict(title="公开页面暂不可整理",source_url=source,source_status="unavailable",
                source_detail=reason,public_excerpt="",items=[],
                next_action="在自己的浏览器查看原发布页并粘贴公开资料说明。登录、验证、视频和网盘内容不会自动读取。")


def analyze_public_url(url,*,fetcher=None):
    """Read exactly one public URL synchronously. GUI/MCP control its own consent and scheduling."""
    source=canonicalize_public_url(url)
    host=urlsplit(source).hostname
    try:
        html,media=(fetcher or _fetch_public)(source)
        if not isinstance(html,str) or len(html)>_MAX_HTML or media not in _FORMATS:
            raise FetchError("响应不是可识别的公开正文。")
        anchors=()
        if media=="text/plain" and host not in _BILI:
            title=head_title=""
            body=html if len(html)<=_READ_BUDGET else html[:_READ_BUDGET].rpartition("\n")[0]
        elif media in ("text/html","application/xhtml+xml"):
            page=_Article(oshw=host=="oshwhub.com")
            page.feed(html)
            page.close()
            head_title=" ".join(page.head_title)
            title=_short(" ".join(page.title) or page.meta.get("og:title","") or head_title,130)
            if host in _BILI:
                # Official public HTML metadata only; never treat recommendation/comments as author text.
                body=page.meta.get("og:description") or page.meta.get("description","")
            else:
                scope=next((n for n in (3,2,1) if "".join(page.text[n]).strip() or page.anchors[n]),0)
                body="".join(page.text[scope]) if scope else ""
                anchors=page.anchors[scope] if scope else ()
        else:
            raise FetchError("B 站未返回公开视频元数据。")
        if _BLOCKED.search(head_title or title) or _BLOCKED.search(body.strip()[:190]):
            raise FetchError("页面显示登录、验证或动态加载提示，未读取受限内容。")
        structured=(analyze_sources(video_text=body) if host in _BILI else analyze_sources(project_text=body))
        items=structured["items"]
        found=[]
        seen=set()
        if host in _BILI and body.strip():
            video=classify_reference(source,source,title,authorship="source_page")
            if video:
                video["title"]=title or video["title"]
                found.append(video)
                seen.add(video["url"])
        plain=[]
        for line in _lines(body):
            for match in re.finditer(r"https://[A-Za-z0-9:/?&=%._~#+@-]{1,850}",line):
                plain.append((match.group().rstrip("."),line))
            if len(plain)>=40:
                break
        for href,caption in tuple(anchors)+tuple(plain[:40]):
            clue=classify_reference(href,source,_short(caption,150))
            if clue and clue["url"] not in seen and len(found)<14:
                cap=_short(caption,120)
                if cap:
                    clue["note"]+=" 引文：「"+cap+"」。"
                found.append(clue)
                seen.add(clue["url"])
        known={x.get("filename") for x in found if x.get("filename")}
        if host not in _BILI:
            for line in (x for s in _lines(body) for x in re.split(r"[。；;]",s)):
                visible=re.sub(r"https://[A-Za-z0-9:/?&=%._~#+@-]{1,850}","",line)
                if not re.search(r"不提供|未提供|未上传|没有上传|未发布|首刷未单独发布|删除|下架|没有释放",visible):
                    for name in named_files(visible):
                        if name not in known and len(found)<20:
                            claim=named_reference(name,source,visible)
                            if claim:
                                found.append(claim)
                                known.add(name)
        for item in items:
            link=item.get("url")
            enriched=classify_reference(link,source,item.get("title","")) if link else None
            if enriched and enriched["url"] not in seen and len(found)<18:
                item.update({k:enriched[k] for k in ("access_kind","provider","filename","action_url","authorship","url")})
                found.append(item)
                seen.add(item["url"])
            elif not link and len(found)<24:
                names=set(named_files(item.get("title","")+" "+item.get("note","")))
                if not (names and names<=known):
                    item.update(access_kind="unavailable",filename="",action_url=None,provider="",authorship="unknown")
                    found.append(item)
        items=found
        excerpt="\n".join(x for x in (_short(line,230) for line in list(_lines(body))[:36]) if x)[:1650]
        if host=="oshwhub.com" and source.rstrip("/")!=PET:
            # Keep late hardware hints even when an introductory essay fills the excerpt.
            seen_lines=[]
            for line in _lines(body):
                if not re.search(r"物料|舵机|电机|清单|模块|主控|焊接|组装|下载|烧录|固件|显示屏|BOM|PCB",line,re.I):
                    continue
                short=_short(line,200)
                if short and short not in seen_lines:
                    seen_lines.append(short)
                if len(seen_lines)>=10:
                    break
            if seen_lines:
                excerpt="\n".join(seen_lines+[excerpt])[:1650]
        if source.rstrip("/")==PET:
            # An anchor's label can be the bare URL. Bind it to its own version line,
            # never an adjacent release, and do not require a separate, dynamic PCB viewer.
            relevant = []
            lines = [" ".join(line.split()) for line in body.splitlines() if line.strip()]
            for href, _caption in anchors:
                ref = classify_reference(href, source, "版本资料")
                if not ref or any(r["url"] == ref["url"] for r in relevant):
                    continue
                for line in lines:
                    if ref["url"] not in line or len(line) > 420 or line.count("https://") > 1:
                        continue
                    if re.search(r"失效|作废|已取消|下架|已删除|不适用|错误链接", line):
                        continue
                    versions = {v.lower().lstrip("v") for v in _VERSION.findall(line)}
                    if versions != {"1.2.1"}:
                        continue
                    if ref["url"] == PET_PACK and "资料汇总" in line:
                        name = "V1.2.1 资料包 · 夸克网盘"
                    elif ref["access_kind"] == "tutorial" and "教程" in line:
                        name = "V1.2.1 适用教程 · 核对视频版本"
                    else:
                        continue
                    ref.update(title=name, version="1.2.1", note="作者正文在同一行标注 V1.2.1。未打开外部内容。")
                    relevant.append(ref)
                    break
            if not any(r["url"] == PET_PACK for r in relevant):
                raise FetchError("未核对到作者正文中同一行的 V1.2.1 资料包。")
            items = relevant
            title = "STM32 智能桌面宠物"
            # Avoid cross-revision wiring advice when the author describes several PCBs.
            excerpt = "\n".join(_short(l, 230) for l in lines
                if "https://" not in l and any(x in l for x in ("本项目是基于", "断电复位", "组装时", "烧录单片机与语音程序")))[:1200]
        if (not excerpt or len(excerpt)<18) and not items:
            raise FetchError("没有找到可读取的公开正文；可能需要客户端渲染、登录或原页资料已变更。")
        mode="B 站视频公开元数据" if host in _BILI else "本次公开网页的静态正文"
        for item in items:
            item["source"]=mode
            item["evidence_url"]=source
            item["note"]=re.sub(r"^来自粘贴的[^：]+：",f"来自{mode}：",item["note"])
        result=_available(source,title,excerpt,items,
               f"只读取{mode}；线索和版本仍需核实。没有读取视频、评论、网盘或附件，也没有访问出站链接。")
        if source.rstrip("/")!=PET:
            from .discovery import passages, version_alert
            study=body
            if host=="oshwhub.com" and media!="text/plain" and scope==3:
                intro=" ".join("".join(page.text[2]).split())
                if intro.startswith(("简介：","简介:")) and len(intro)<=800:
                    study=intro+"\n"+body
            result["stage_passages"]=passages(study)
            result["revision_clues"]=version_alert(study)
            from .bom import sources
            tables=page.tables[scope] if media!="text/plain" and host not in _BILI and scope else []
            result["bom_sources"]=sources(study,tables)
            result["bom_files"]=[rec["filename"] for rec in items if rec.get("filename") and
                   re.search(r"(?i)[.](?:csv|xlsx|xls|tsv|zip|pdf)$",rec["filename"])]
        return result
    except FetchError as err:
        return _unavailable(source,str(err))
