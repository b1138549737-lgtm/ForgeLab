"""Go API contract. Only synthetic data and a mock HTTPS transport."""
import json
import threading
import unittest
from unittest.mock import patch

from src.help.summary import redact
from src.providers.compatible import (
    GO_BASE, GO_MODEL, GO_NAME, PRESETS, ProviderError, complete, endpoint, prepare, _request,
)


class GoContract(unittest.TestCase):
    key="oc_"+"sk_"+"test-only-non-credential"

    def test_defaults_and_isolation(self):
        self.assertEqual(next(iter(PRESETS)),GO_NAME)
        self.assertEqual(endpoint(GO_BASE),"https://opencode.ai/inference/go/openai/v1/chat/completions")
        self.assertNotIn(self.key,redact("正文 "+self.key+" 不可分享"))
        with self.assertRaises(ProviderError):
            prepare(PRESETS["DeepSeek"],GO_MODEL,"问题",self.key)
        with self.assertRaises(ProviderError):
            prepare(GO_BASE,"opencode-go/"+GO_MODEL,"问题",self.key)

    def test_exactly_one_request_with_no_downgrade(self):
        requests=[]
        def send(url,key,body,timeout,cancel):
            requests.append((url,json.loads(body)))
            return 429,b""
        with self.assertRaises(ProviderError):
            complete(GO_BASE,GO_MODEL,"脱敏问题",self.key,confirmed=True,guide=True,transport=send)
        self.assertEqual(len(requests),1)
        url,body=requests[0]
        self.assertEqual(url,endpoint(GO_BASE))
        self.assertEqual(body["model"],"deepseek-v4.1-flash")
        self.assertNotIn(self.key,repr(body))

    @patch("src.providers.compatible._DirectTLS")
    def test_conversation_headers(self,client):
        c=client.return_value
        c.getresponse.return_value.status=200
        c.getresponse.return_value.read.return_value=b"{}"
        def send(base,ident):
            data=json.dumps({"messages":[{"content":json.dumps({"id":ident})}]}).encode()
            _request(endpoint(base),"test",data,10,threading.Event())
            return c.request.call_args.kwargs["headers"]
        h=send(GO_BASE,"0123456789ab")
        self.assertIn("ForgeLab/",h["User-Agent"])
        self.assertEqual(h,send(GO_BASE,"0123456789ab"))
        self.assertNotEqual(h,send(GO_BASE,"0123456789ac"))
        self.assertNotIn("x-opencode-session",send(PRESETS["DeepSeek"],"0123456789ab"))
