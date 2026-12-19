import gzip
import socket
import time
import unittest
from email.message import Message
from unittest.mock import Mock, patch

from src.web_intake import PET
from src.web_intake.fetch import FetchError
from src.web_intake.public_page import (
    _MAX_HTML, _PinnedHTTPS, _fetch_public, _public_ip, _resolve,
    analyze_public_url, canonicalize_public_url,
)


PAGE="https://example.org/projects/demo"


class PublicPageTests(unittest.TestCase):
    def test_canonical_generic_and_external_limits(self):
        self.assertEqual(canonicalize_public_url(PAGE+r"?track=1\&id=222#comments"),PAGE)
        self.assertEqual(canonicalize_public_url("https://EXAMPLE.ORG:443/公开/README.md"),
                         "https://example.org/%E5%85%AC%E5%BC%80/README.md")
        for bad in ("http://example.org/","https://127.0.0.1/x","https://[::1]/",
                    "https://123456789/x","https://0xab.0x12/x","https://example.org:444/",
                    "https://account:passwd@example.org/","https://127.0.0.1@example.org/",
                    "https://example.org\\@another.org","https://example.org/%2e%2e/a",
                    "https://example.org/%2Fprivate","https://example.org/%0a","https://example.local/a",
                    "https://foo.home.arpa","https://a.internal/x","https://example.org/a.zip","https://example.org/login",
                    "https://pan.quark.cn/s/a","https://b23.tv/abcd","https://www.bilibili.com/comments/x"):
            with self.subTest(url=bad),self.assertRaises(ValueError):
                canonicalize_public_url(bad)

    def test_positive_html_scope_no_comments_nav_hidden_or_outlinks(self):
        html="""<html><head><title>Upstream demo</title></head><body>
          <nav>Vue 开发 <a href="https://pan.quark.cn/s/nav">下载</a></nav>
          <p>固件外部不应识别 phantom.hex</p>
          <main><aside>sidebar.zip</aside><h1>Demo</h1>
          <article itemprop="articleBody">
             <p>V1.2.1 必须下载原理图 <code>board.eprj3</code></p>
             <p>资料包 <a href="https://pan.quark.cn/s/abcd?pwd=1234">作者网盘</a></p>
             <div class="CommentThread">评论给了 wrong.hex</div>
             <div class="related-projects">其他项目 other.hex</div>
             <div hidden>隐藏项目 hidden.hex</div>
             <script>private.hex</script>
             <pre>secrets_preface unsafe.hex</pre>
             <p>api_key=sk-AbCdEfGh1234</p>
             <p>另有固件说明供读者自行核对。</p>
          </article>
          <div class="recommendation-list">推荐 old.zip</div></main>
          </body></html>"""
        f=Mock(return_value=(html,"text/html"))
        with patch("socket.getaddrinfo",side_effect=AssertionError("never real network")):
            result=analyze_public_url(PAGE+"?private=foobar#test",fetcher=f)
        f.assert_called_once_with(PAGE)
        self.assertEqual(result["source_status"],"live")
        self.assertEqual(result["title"],"Demo")
        self.assertIn("board.eprj3",result["public_excerpt"])
        self.assertTrue(any(x["url"]=="https://pan.quark.cn/s/abcd" for x in result["items"]))
        self.assertTrue(all(x["source"]=="本次公开网页的静态正文" for x in result["items"]))
        for secret in ("pwd=1234","sk-","wrong.hex","other.hex","phantom.hex","sidebar.zip","old.zip","private.hex","unsafe.hex"):
            self.assertNotIn(secret,repr(result))

    def test_live_article_without_material_vs_no_article(self):
        scopes=("<main><article><h1>环境数据记录器</h1><p>这个项目把桌面环境每隔一小时记下来，"
                "页面只介绍制作目标和一般用途。</p></article></main>")
        row=analyze_public_url(PAGE,fetcher=lambda u:(scopes,"text/html"))
        self.assertEqual((row["source_status"],row["items"]),("live",[]))
        for content in ("<div id='app'></div><script>app.js</script>","<p>没有正向正文作用域但写到 board.eprj3</p>",
                        "<head><title>Just a moment</title></head><main>反爬验证页面。</main>",
                        "<main><p>请先登录才能下载附件和访问作者提供的原理图。</p></main>"):
            with self.subTest(content=content):
                row=analyze_public_url(PAGE,fetcher=lambda u:(content,"text/html"))
                self.assertEqual((row["source_status"],row["items"],row["public_excerpt"]),("unavailable",[],""))

    def test_plain_readme_uses_scope_and_redacts_fenced_multiline(self):
        def get(url):
            body="# Useful board\nV1.2.0 资料含原理图 board.eprj3。\n"+chr(96)*3+"\nprivate-firmware.hex\n"+chr(96)*3
            return body,"text/plain"
        out=analyze_public_url("https://raw.githubusercontent.com/upstream/hw/main/README.md",fetcher=get)
        self.assertEqual(out["source_status"],"live")
        self.assertTrue(out["items"])
        self.assertIn("board.eprj3",out["public_excerpt"])
        self.assertNotIn("private-firmware.hex",repr(out))

    def test_bilibili_public_metadata_only(self):
        markup=('<head><meta property="og:title" content="本站 UP 主演示"><meta name="description"'
                ' content="只演示固件如何使用，V2.0.0 附图按作者说明领取。"></head>'
                '<main><article><p>推荐评论的 older.hex</p></article></main>')
        out=analyze_public_url("https://m.bilibili.com/video/BV1XRhyzGE2E?u=1",fetcher=lambda u:(markup,"text/html"))
        self.assertEqual(out["source_status"],"live")
        self.assertIn("只演示",out["public_excerpt"])
        self.assertNotIn("older.hex",repr(out))
        self.assertIn("没有读取视频、评论",out["source_detail"])
        self.assertNotIn("固件候选",{x["title"] for x in out["items"]})

    def test_exact_snapshot_on_failure_only(self):
        f=Mock(side_effect=FetchError("HTTP 403"))
        out=analyze_public_url(PET+"?track=user",fetcher=f)
        self.assertEqual(out["source_status"],"snapshot")
        self.assertIn("2026-12-19",out["source_detail"])
        self.assertEqual(out["public_excerpt"],"")
        out=analyze_public_url("https://oshwhub.com/a/second",fetcher=f)
        self.assertEqual((out["source_status"],out["items"]),("unavailable",[]))

    def test_nonpublic_aliases_and_ipv6_specials(self):
        for ip in ("127.0.0.1","10.0.0.1","172.31.0.5","192.168.1.1","0.0.0.0","192.0.0.9","100.64.2.2",
                   "198.18.0.2","192.88.99.1","169.254.169.254","224.0.0.1","255.255.255.255","::1","fc00::a",
                   "fe80::1","ff02::1","::ffff:8.8.8.8","64:ff9b::808:808","2002:808:808::","2001::1234",
                   "2001:db8::1","2001:20::1","3fff::1"):
            with self.subTest(address=ip):
                self.assertFalse(_public_ip(ip))
        for ip in ("8.8.8.8","2606:4700:4700::1111"):
            self.assertTrue(_public_ip(ip))
        r=[(socket.AF_INET,socket.SOCK_STREAM,6,"",(x,443)) for x in ("8.8.8.8","127.0.0.1")]
        with patch("socket.getaddrinfo",return_value=r),self.assertRaisesRegex(FetchError,"非公网"):
            _resolve("example.org",time.monotonic()+2)

    def test_pin_open_socket_and_check_original_tls_hostname(self):
        addr=(socket.AF_INET,("8.8.8.8",443))
        with patch("src.web_intake.public_page._resolve",return_value=[addr]) as dns,patch("socket.socket") as sock:
            conn=_PinnedHTTPS("example.org",time.monotonic()+2)
            tls=Mock()
            conn._context=tls
            conn.connect()
            sock.return_value.connect.assert_called_once_with(addr[1])
            tls.wrap_socket.assert_called_once_with(sock.return_value,server_hostname="example.org")
            dns.assert_called_once()

    def test_system_dns_deadline_returns_and_does_not_start_extra_worker(self):
        import threading
        gate=threading.Event()
        try:
            with patch("socket.getaddrinfo",side_effect=lambda *a,**k:gate.wait(2)):
                with self.assertRaises(TimeoutError):
                    _resolve("example.org",time.monotonic()+0.03)
                with self.assertRaisesRegex(FetchError,"上次 DNS"):
                    _resolve("another.org",time.monotonic()+1)
        finally:
            gate.set()
            from src.web_intake.public_page import _DNS_BUSY
            if _DNS_BUSY.acquire(timeout=2):
                _DNS_BUSY.release()

    def test_http_single_get_no_redirect_and_bound_media(self):
        status_media=((302,"text/html",None),(403,"text/html",None),(200,"application/zip",None),
                      (200,"text/html",str(_MAX_HTML+1)),(200,"text/plain",None))
        for status,media,length in status_media:
            with self.subTest(status=status,media=media),patch("src.web_intake.public_page._PinnedHTTPS") as factory:
                c=factory.return_value
                r=c.getresponse.return_value
                r.status=status
                r.headers=Message()
                r.headers["Content-Type"]=media
                if length:
                    r.headers["Content-Length"]=length
                with self.assertRaises(FetchError):
                    _fetch_public(PAGE)
                factory.assert_called_once()
                c.request.assert_called_once()
                self.assertEqual(c.request.call_args.args,("GET","/projects/demo"))
                self.assertNotIn("Cookie",c.request.call_args.kwargs["headers"])
                self.assertNotIn("Authorization",c.request.call_args.kwargs["headers"])
                r.read1.assert_not_called()
                c.close.assert_called_once()

    def test_abnormal_markup_depth_and_events_fail_closed(self):
        for html in ("<article>"+"<div>"*180+"project", "<article>"+"<br>"*48001+"project"):
            out=analyze_public_url(PAGE,fetcher=lambda u:(html,"text/html"))
            self.assertEqual(out["source_status"],"unavailable")
            self.assertIn("解析限制",out["source_detail"])

    def test_html_as_attachment_not_read(self):
        with patch("src.web_intake.public_page._PinnedHTTPS") as factory:
            response=factory.return_value.getresponse.return_value
            response.status=200
            response.headers=Message()
            response.headers["Content-Type"]="text/html"
            response.headers["Content-Disposition"]='attachment; filename="private.html"'
            with self.assertRaisesRegex(FetchError,"附件"):
                _fetch_public(PAGE)
            response.read1.assert_not_called()

    def test_bounded_gzip_response_and_corruption(self):
        payload=b"<article>Public upstream notes and files</article>"
        compressed=gzip.compress(payload)
        tests=((compressed,payload.decode(),"gzip"),
               (compressed[:-5],None,"gzip"),
               (compressed+compressed,None,"gzip"),
               (gzip.compress(b"x"*(_MAX_HTML+1)),None,"gzip"),
               (b"not-gzip",None,"gzip"),
               (compressed,None,"br"))
        for wire,result,encoding in tests:
            with self.subTest(result=result,wire_len=len(wire),encoding=encoding),patch("src.web_intake.public_page._PinnedHTTPS") as factory:
                response=factory.return_value.getresponse.return_value
                response.status=200
                response.headers=Message()
                response.headers["Content-Type"]="text/html; charset=utf-8"
                response.headers["Content-Encoding"]=encoding
                response.read1.side_effect=[wire[:9],wire[9:],b""] if len(wire)>9 else [wire,b""]
                if result is None:
                    with self.assertRaises(FetchError):
                        _fetch_public(PAGE)
                else:
                    self.assertEqual(_fetch_public(PAGE),(result,"text/html"))
                if encoding=="br":
                    response.read1.assert_not_called()

    def test_http_read_html_success_with_fake_transport(self):
        with patch("src.web_intake.public_page._PinnedHTTPS") as factory:
            response=factory.return_value.getresponse.return_value
            response.status=200
            response.headers=Message()
            response.headers["Content-Type"]="text/html; charset=utf-8"
            response.read1.side_effect=[b"<article>public scoped article</article>",b""]
            self.assertEqual(_fetch_public(PAGE),("<article>public scoped article</article>","text/html"))


if __name__=="__main__":
    unittest.main()
