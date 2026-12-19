import socket
from email.message import Message
import unittest
from unittest.mock import Mock, patch

from src.web_intake import analyze, PET
from src.web_intake.fetch import FetchError, fetch, _resolve, MAX_HTML
from src.web_intake.links import asset_url, canonicalize


GENERIC="https://oshwhub.com/public-author/demo-v1"


class UrlTests(unittest.TestCase):
    def test_entire_input_identity_checked_before_network(self):
        for url in ("https://127.0.0.1/a/b","https://oshwhub.com.invalid/a/b","https://oshwhub.com@localhost/a/b",
                    "https://evil@oshwhub.com/a/b","https://oshwhub.com:443/a/b","http://oshwhub.com/a/b",
                    "https://oshwhub.com/a/b/c","https://oshwhub.com/a/%2e%2e","https://oshwhub.com/a/../b",
                    "https://oshwhub.com/a/b\\c","https://oshwhub.com/a/b\n","file:///E:/private"):
            with self.subTest(url=url),patch("src.web_intake.fetch") as f:
                with self.assertRaises(ValueError):
                    analyze(url)
                f.assert_not_called()
        self.assertEqual(canonicalize("  https://oshwhub.com/public-author/demo-v1/?user=1#comments  "),GENERIC)
        self.assertEqual(canonicalize(GENERIC+r"?jspm=share\&from=project#comments"),GENERIC)

    def test_link_allowlist_and_only_project_assets(self):
        for link in ("//pan.quark.cn/s/abc","https://pan.quark.cn@8.8.8.8/s/abc",
                     "https://pan.quark.cn.evil.net/s/abc","https://api.host.test/download/file.zip",
                     "javascript:alert(1)","http://pan.quark.cn/s/abc","/a/b/f.zip","/public-author/demo-v1/run.exe",
                     "/public-author/demo-v1/../c/f.zip","https://github.com/a","/public-author/demo-v1/%2e%2e/fs.zip"):
            with self.subTest(link=link):
                self.assertIsNone(asset_url(link,GENERIC))
        self.assertEqual(asset_url("https://pan.quark.cn/s/abc?pwd=not-exported",GENERIC),"https://pan.quark.cn/s/abc")
        self.assertEqual(asset_url("/public-author/demo-v1/board.zip",GENERIC),GENERIC+"/board.zip")

    def test_live_html_ignores_hidden_unrelated_links(self):
        html='''<html><head><meta property="og:title" content="公开名称"></head>
        <nav><a href="https://pan.quark.cn/s/hidden">资料下载</a></nav>
        <script>var s='<a href="https://pan.quark.cn/s/hidden2">资料下载</a>';</script>
        <h1>我的工程</h1><p><a href="/public-author/demo-v1/board.zip?token=large-private">V1.2.1 图纸下载</a></p>
        <p><a href="https://www.bilibili.com/video/BV1XRhyzGE2E/?from=home">复刻教程</a></p>
        <p><a href="https://pan.quark.cn/s/unknown">企业微信加群资料</a></p></html>'''
        with patch("src.web_intake.fetch",return_value=html) as f,patch("socket.getaddrinfo",side_effect=AssertionError):
            row=analyze(GENERIC+"?user=1")
        f.assert_called_once_with(GENERIC)
        self.assertEqual(row["title"],"我的工程")
        self.assertEqual(row["source_status"],"live")
        self.assertEqual([(x["priority"],x["url"]) for x in row["items"]],
                        [("required",GENERIC+"/board.zip"),("optional","https://www.bilibili.com/video/BV1XRhyzGE2E/")])
        self.assertIn("V1.2.1",row["items"][0]["note"])

    def test_generic_multiple_versions_each_remain_conditional(self):
        html='<a href="https://pan.quark.cn/s/old">V1.0.0 资料下载</a><a href="https://pan.quark.cn/s/new">V2.0.0 资料下载</a>'
        with patch("src.web_intake.fetch",return_value=html):
            row=analyze(GENERIC)
        self.assertEqual([x["priority"] for x in row["items"]],["conditional","conditional"])
        self.assertIn("不必全下",row["items"][0]["note"])

    def test_unknown_or_login_only_fail_closed(self):
        with patch("src.web_intake.fetch",return_value="<h1>工程</h1><p>请登录</p>"):
            row=analyze(GENERIC)
        self.assertEqual(row["source_status"],"unavailable")
        self.assertEqual(row["items"],[])

    def test_pet_snapshot_does_not_masquerade_as_live(self):
        with patch("src.web_intake.fetch",side_effect=FetchError("HTTP 403")):
            row=analyze(PET+"?from=home")
        self.assertEqual(row["source_status"],"snapshot")
        self.assertIn("2026-12-19",row["source_detail"])
        self.assertIn("HTTP 403",row["source_detail"])
        self.assertEqual(row["items"][0]["url"],"https://pan.quark.cn/s/c42a0e2e4523")
        self.assertIn("未核验",row["items"][0]["note"])
        self.assertEqual(row["items"][1]["url"],PET)
        self.assertEqual(row["items"][2]["priority"],"conditional")
        self.assertEqual(row["items"][3]["priority"],"optional")

    def test_pet_older_and_mixed_version_anchors_do_not_replace_snapshot(self):
        html='<a href="https://pan.quark.cn/s/old">V1.2.0 固件下载</a><a href="https://pan.quark.cn/s/c42a0e2e4523">V1.2.1 / V1.2.10 固件下载</a>'
        with patch("src.web_intake.fetch",return_value=html):
            row=analyze(PET)
        self.assertEqual(row["source_status"],"snapshot")
        self.assertNotIn("https://pan.quark.cn/s/old",[x["url"] for x in row["items"]])

    def test_edited_paste_never_fetches_or_uses_snapshot(self):
        with patch("src.web_intake.fetch",side_effect=AssertionError("offline paste")):
            a=analyze(PET,pasted_text="")
            b=analyze(GENERIC,pasted_text="源码下载 https://github.com/vendor/repo\n登录下载 https://pan.quark.cn/s/excluded")
            self.assertEqual(a["items"],[])
            self.assertEqual(a["source_status"],"pasted")
            self.assertEqual(b["source_status"],"pasted")
            self.assertEqual(b["items"][0]["url"],"https://github.com/vendor/repo")
            self.assertEqual(len(b["items"]),1)
            with self.assertRaises(ValueError):
                analyze(PET,pasted_text="x"*48001)

    def test_rejects_nonpublic_dns_even_when_mixed_with_public_dns(self):
        fixture=[(socket.AF_INET,socket.SOCK_STREAM,6,"",(x,443)) for x in ("8.8.8.8","127.0.0.1")]
        with patch("socket.getaddrinfo",return_value=fixture),self.assertRaises(FetchError):
            _resolve()

    def test_transport_follows_no_redirect_and_checks_media_and_bounds(self):
        examples=((302,"text/html",None),(403,"text/html",None),(200,"application/zip",None),
                  (200,"text/html",str(MAX_HTML+1)))
        for status,mode,size in examples:
            with self.subTest(status=status,mode=mode),patch("src.web_intake.fetch._PublicHTTPS") as c:
                response=c.return_value.getresponse.return_value
                response.status=status
                headers=Message()
                headers["Content-Type"]=mode
                if size is not None:
                    headers["Content-Length"]=size
                response.headers=headers
                with self.assertRaises(FetchError):
                    fetch(GENERIC)
                response.read1.assert_not_called()
                self.assertEqual(c.call_count,1)
                actual=c.return_value.request.call_args
                self.assertEqual(actual.args[:2],("GET","/public-author/demo-v1"))
                self.assertNotIn("Cookie",actual.kwargs["headers"])
                c.return_value.close.assert_called_once()

    def test_reads_only_bounded_html(self):
        with patch("src.web_intake.fetch._PublicHTTPS") as c:
            r=c.return_value.getresponse.return_value
            r.status=200
            r.headers=Message()
            r.headers["Content-Type"]="text/html; charset=UTF-8"
            r.read1.side_effect=[b"<p>example</p>",b""]
            self.assertEqual(fetch(GENERIC),"<p>example</p>")


if __name__=="__main__":
    unittest.main()
