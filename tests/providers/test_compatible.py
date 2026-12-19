import json
import socket
import threading
import unittest
from unittest.mock import patch
from src.providers.compatible import complete, endpoint, prepare, _resolve, _global_address, PRESETS, ProviderError, MAX_RESPONSE, _request


def good(msg="模型建议", model="release-1.2"):
    return 200,json.dumps({"model":model,"choices":[{"message":{"content":msg}}]}).encode()


class TestProvider(unittest.TestCase):
    def setUp(self):
        self.key="mockcredential_nonsecret123"
        self.args=(PRESETS["DeepSeek"],"explicit-model","只检查现象",self.key)
        self.no_network=patch("socket.getaddrinfo",side_effect=AssertionError("no live DNS"))
        self.no_network.start()
        self.addCleanup(self.no_network.stop)

    def test_confirmation_content_and_returns(self):
        seen=[]
        def stub(url,key,body,timeout,cancel):
            seen.append(json.loads(body))
            self.assertEqual(key,self.key)
            self.assertEqual(timeout,15)
            self.assertTrue(url.endswith("/chat/completions"))
            return good()
        with self.assertRaises(ProviderError):
            complete(*self.args,transport=stub)
        self.assertFalse(seen)
        out=complete(*self.args,confirmed=True,transport=stub)
        self.assertEqual(out,{"text":"模型建议","model":"release-1.2"})
        self.assertEqual(seen[0]["messages"][1]["content"],self.args[2])
        self.assertNotIn("tools",seen[0])
        self.assertNotIn(self.key,repr(seen))

    def test_reject_unsafe_before_transport(self):
        for url in ("http://host.com","https://localhost","https://1.1.1.1","https://[::1]","https://x.local","https://foo.localhost",
                    "https://user:pw@a.b.com","https://host.com/v1?a=1","https://host.com/#a","https://host.com:80",
                    "https://host.com/../v1","https://host.com//b"):
            with self.subTest(url=url),self.assertRaises(ProviderError):
                endpoint(url)
        for v in ("","bad\nkey","x"*513):
            with self.assertRaises(ProviderError):
                prepare(*self.args[:3],v)
        for text in ("","C:\\Users\\private.txt",self.key,"api_key=abc"):
            with self.assertRaises(ProviderError):
                prepare(*self.args[:2],text,self.key)
        self.assertEqual(endpoint(endpoint(self.args[0])),endpoint(self.args[0]))
        for url in PRESETS.values():
            self.assertTrue(endpoint(url).endswith("/chat/completions"))

    def test_mixed_private_public_dns_block(self):
        rr=[(socket.AF_INET,socket.SOCK_STREAM,6,"",(x,443)) for x in ("8.8.8.8","127.0.0.1")]
        with patch("socket.getaddrinfo",return_value=rr),self.assertRaises(ProviderError):
            _resolve("api.vendor.com")
        for addr in ("127.0.0.1","::1","224.0.0.1","fe80::1","::ffff:127.0.0.1","2002:7f00:0001::","64:ff9b::7f00:1"):
            self.assertFalse(_global_address(addr))
        self.assertTrue(_global_address("8.8.8.8"))

    def test_http_errors_dont_echo_or_retry(self):
        for n in (301,302,400,401,402,403,404,422,429,500):
            seen=[]
            def bad(*a):
                seen.append(1)
                return n,("server reflected "+self.key).encode()
            with self.subTest(code=n),self.assertRaises(ProviderError) as ctx:
                complete(*self.args,confirmed=True,transport=bad)
            self.assertIn(str(n),str(ctx.exception))
            self.assertNotIn(self.key,str(ctx.exception))
            self.assertEqual(seen,[1])

    def test_cancellation_timeouts_and_invalid_reply(self):
        ev=threading.Event()
        ev.set()
        with self.assertRaisesRegex(ProviderError,"取消"):
            complete(*self.args,confirmed=True,cancel=ev,transport=lambda *x:self.fail())
        ev.clear()
        def late(*x):
            ev.set()
            return good()
        with self.assertRaisesRegex(ProviderError,"取消"):
            complete(*self.args,confirmed=True,cancel=ev,transport=late)
        for exc in (TimeoutError(),OSError(self.key)):
            def fail(*a):
                raise exc
            with self.assertRaises(ProviderError) as e:
                complete(*self.args,confirmed=True,transport=fail)
            self.assertNotIn(self.key,str(e.exception))
        for body in (b"x"*(MAX_RESPONSE+1),b"[]",b"{}",b"<html>",b'{"choices":[{}]}'):
            with self.assertRaises(ProviderError):
                complete(*self.args,confirmed=True,transport=lambda *a:(200,body))

    def test_never_slice_secret_before_redaction(self):
        large="A"*7495+self.key
        out=complete(*self.args,confirmed=True,transport=lambda *x:good(large))
        self.assertNotIn(self.key[:5],out["text"])
        self.assertIn("隐藏",out["text"])
        with self.assertRaises(ProviderError):
            complete(*self.args,confirmed=True,transport=lambda *x:good("x"*32001))

    def test_redirect_does_not_read_body_or_open_other_connections(self):
        with patch("src.providers.compatible._DirectTLS") as factory:
            conn=factory.return_value
            conn.getresponse.return_value.status=302
            self.assertEqual(_request(endpoint(self.args[0]),self.key,b"{}",15,threading.Event()),(302,b""))
            self.assertEqual(factory.call_count,1)
            self.assertEqual(conn.request.call_count,1)
            conn.getresponse.return_value.read.assert_not_called()
            conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
