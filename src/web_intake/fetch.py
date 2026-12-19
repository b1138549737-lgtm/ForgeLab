"""Read only the canonical oshwhub.com project HTML; no cookies, proxy, redirects or downloads."""
import http.client
import ipaddress
import socket
import ssl
import threading
import time
from urllib.parse import urlsplit

HOST = "oshwhub.com"
MAX_HTML = 2 * 1024 * 1024
TIMEOUT = 7.0
_BUSY = threading.Lock()


class FetchError(Exception):
    """A safe, non-sensitive reason for not treating an HTTP result as evidence."""


def _resolve():
    addresses = []
    for family, _, _, _, sockaddr in socket.getaddrinfo(HOST,443,type=socket.SOCK_STREAM):
        ip=ipaddress.ip_address(sockaddr[0])
        # Exclude transition policies where a nominal public IP could reach a private IPv4.
        if (not ip.is_global or ip.is_multicast or (ip.version==6 and
                (ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip in ipaddress.IPv6Network("64:ff9b::/96") or
                 ip in ipaddress.IPv6Network("64:ff9b:1::/48")))):
            raise FetchError("域名未解析到公网地址；没有发送请求。")
        addresses.append((family,sockaddr))
    if not addresses:
        raise FetchError("没有可用的公网地址。")
    return addresses


def _remaining(deadline):
    remaining=deadline-time.monotonic()
    if remaining<=0:
        raise TimeoutError
    return remaining


class _PublicHTTPS(http.client.HTTPSConnection):
    def __init__(self,deadline):
        self.deadline=deadline
        super().__init__(HOST,443,timeout=TIMEOUT,context=ssl.create_default_context())

    def connect(self):
        for family,address in _resolve():
            raw=socket.socket(family,socket.SOCK_STREAM)
            try:
                raw.settimeout(_remaining(self.deadline))
                raw.connect(address)
            except TimeoutError:
                raw.close()
                raise
            except OSError:
                raw.close()
                continue
            try:
                raw.settimeout(_remaining(self.deadline))
                self.sock=self._context.wrap_socket(raw,server_hostname=HOST)
            except BaseException:
                raw.close()
                raise
            return
        raise FetchError("无法建立到公网地址的连接。")


def _stop_socket(sock):
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


def fetch(canonical_url):
    from .links import canonicalize
    if canonicalize(canonical_url)!=canonical_url:
        raise ValueError("请先规范化工程网址。")
    if not _BUSY.acquire(blocking=False):
        raise FetchError("上一请求尚未退出；请稍后重试。")
    deadline=time.monotonic()+TIMEOUT
    try:
        conn=_PublicHTTPS(deadline)
        timer=resp=None
        try:
            conn.connect()
            sock=conn.sock
            sock.settimeout(_remaining(deadline))
            # Socket timeout alone applies to each read; this deadline also stops trickling headers.
            timer=threading.Timer(_remaining(deadline),_stop_socket,args=(sock,))
            timer.daemon=True
            timer.start()
            conn.request("GET",urlsplit(canonical_url).path,headers={
                "Accept":"text/html, application/xhtml+xml",
                "Accept-Encoding":"identity",
                "User-Agent":"ForgeLab (public project metadata reader)",
            })
            resp=conn.getresponse()
            if resp.status!=200:
                raise FetchError(f"原页返回 HTTP {resp.status}。没有跟随跳转或绕过访问限制。")
            if resp.headers.get_content_type() not in ("text/html","application/xhtml+xml"):
                raise FetchError("原页不是可读取的 HTML，未下载其响应正文。")
            if resp.headers.get("Content-Encoding","identity").lower()!="identity":
                raise FetchError("原页使用了未请求的压缩格式。")
            size=resp.headers.get("Content-Length")
            if size and (not size.isdecimal() or len(size)>10 or int(size)>MAX_HTML):
                raise FetchError("页面超出大小限制。")
            chunks=[]
            count=0
            while count<=MAX_HTML:
                sock.settimeout(_remaining(deadline))
                chunk=resp.read1(min(65536,MAX_HTML+1-count))
                if not chunk:
                    break
                count+=len(chunk)
                chunks.append(chunk)
            if count>MAX_HTML:
                raise FetchError("页面超出大小限制。")
            _remaining(deadline)
            enc=(resp.headers.get_content_charset() or "utf-8").casefold()
            if enc not in ("utf-8","utf8","gb18030","gbk","gb2312","ascii"):
                raise FetchError("页面不是支持的公开文本编码。")
            return b"".join(chunks).decode(enc)
        finally:
            if timer is not None:
                timer.cancel()
            if resp is not None:
                resp.close()
            conn.close()
    except TimeoutError:
        raise FetchError("读取公开页面超时。") from None
    except (OSError,http.client.HTTPException,ValueError):
        reason="读取公开页面超时。" if time.monotonic()>=deadline else "公开页面网络、TLS 或内容读取失败。"
        raise FetchError(reason) from None
    finally:
        _BUSY.release()
