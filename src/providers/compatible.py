"""Optional local BYOK client. No auto-retries, redirects, tools, proxies, streaming or persistent state."""
import http.client
import ipaddress
import json
import re
import socket
from uuid import uuid4, uuid5
import ssl
from threading import Event
from urllib.parse import urlsplit

from src.help.summary import redact

GO_NAME = "OpenCode Go"
GO_BASE = "https://opencode.ai/inference/go/openai/v1"
GO_MODEL = "deepseek-v4.1-flash"
GO_SESSION = uuid4()
PRESETS = {GO_NAME:GO_BASE, "DeepSeek":"https://api.deepseek.com", "阿里云百炼（北京）":"https://dashscope.aliyuncs.com/compatible-mode/v1"}
MAX_RESPONSE = 96 * 1024
TIMEOUT = 15
SYSTEM = "你是 ForgeLab 求助助手。只解释用户预览的文字，明确区分证据和推测；不要执行操作。"


class ProviderError(Exception):
    """Only static, display-safe messages may leave the transport boundary."""


def endpoint(base):
    if not isinstance(base,str) or not base or len(base)>250 or not re.fullmatch(r"[A-Za-z0-9:/._-]+",base):
        raise ProviderError("地址应为不含账号、参数或片段的 HTTPS API 根地址。")
    try:
        p=urlsplit(base)
        host=p.hostname or ""
        port=p.port
    except ValueError:
        raise ProviderError("API 地址无效。") from None
    if (p.scheme!="https" or port not in (None,443) or p.username or p.password or p.netloc.endswith(":")
            or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+",host)
            or host.endswith((".localhost",".local",".internal",".test",".invalid",".example",".lan",".home.arpa"))
            or not re.fullmatch(r"[a-z]{2,63}",host.split(".")[-1])
            or any(x in (".","..") for x in p.path.split("/")) or "//" in p.path):
        raise ProviderError("只支持公网域名的 HTTPS API（443），不接受本机、IP 或跳转地址。")
    path=p.path.rstrip("/")
    return "https://"+host+(path if path.endswith("/chat/completions") else path+"/chat/completions")


def _resolve(host):
    records=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    addresses=[r[4][0] for r in records]
    if not addresses or any(not _global_address(a) for a in addresses):
        raise ProviderError("目标不是可用的公网服务地址。")
    return addresses[0]


def _global_address(address):
    ip=ipaddress.ip_address(address)
    if ip.version==6:
        if ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip in ipaddress.ip_network("64:ff9b::/96") or ip in ipaddress.ip_network("64:ff9b:1::/48"):
            return False
    return ip.is_global and not ip.is_multicast


class _DirectTLS(http.client.HTTPSConnection):
    def connect(self):
        # Connect once to the already checked IP. TLS certificate verification uses the original DNS name.
        addr=_resolve(self.host)
        raw=socket.create_connection((addr,443),self.timeout)
        try:
            self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


def _request(url,key,body,timeout,cancel):
    p=urlsplit(url)
    conn=_DirectTLS(p.hostname,443,timeout=timeout,context=ssl.create_default_context())
    try:
        conn.connect()
        if cancel.is_set():
            raise ProviderError("已取消。")
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","Accept":"application/json"}
        if url==GO_BASE+"/chat/completions":
            message=json.loads(body)["messages"][-1]["content"]
            if isinstance(message,list): message=""
            project=re.search(r'"id"\s*:\s*"([a-f0-9]{12})"',message)
            session=uuid5(GO_SESSION,project[1]) if project else GO_SESSION
            headers.update({"User-Agent":"ForgeLab/0.2.2","x-opencode-session":str(session)})
        conn.request("POST",p.path,body=body,headers=headers)
        response=conn.getresponse()
        if response.status!=200:
            return response.status,b""  # never display a provider error echo/redirect URL
        return response.status,response.read(MAX_RESPONSE+1)
    finally:
        conn.close()


def prepare(base,model,text,key):
    url=endpoint(base)
    if not isinstance(key,str) or not re.fullmatch(r"[\x21-\x7e]{1,512}",key):
        raise ProviderError("请在本次会话中输入有效密钥（无空格）。")
    if key.lower().startswith("oc_sk_") and url!=GO_BASE+"/chat/completions":
        raise ProviderError("请只在 OpenCode Go 官方预设中使用此密钥。")
    if not isinstance(model,str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./:-]{0,119}",model):
        raise ProviderError("请输入服务商控制台显示的模型 ID 或版本。")
    if url==GO_BASE+"/chat/completions" and "/" in model:
        raise ProviderError("Go 接口只填模型 ID，例如 deepseek-v4.1-flash。")
    if not isinstance(text,str) or not text.strip():
        raise ProviderError("请先生成或填写待发送正文。")
    try:
        clean=redact(text,key)
    except ValueError as exc:
        raise ProviderError(str(exc)) from None
    if clean!=text:
        raise ProviderError("预览文字仍含敏感内容或首尾空白；请先更新脱敏预览后再次确认。")
    return url


def complete(base,model,text,key,*,confirmed=False,cancel=None,transport=None,guide=False):
    if confirmed is not True:
        raise ProviderError("未确认，本次未发送。")
    url=prepare(base,model,text,key)
    stop=cancel if cancel is not None else Event()
    if stop.is_set():
        raise ProviderError("已取消。")
    data={"model":model,"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":text}],
          "stream":False,"max_tokens":1050 if guide else 512}
    if url==PRESETS["DeepSeek"]+"/chat/completions" and model=="deepseek-flash":
        data.update(thinking={"type":"disabled"})
    if url==GO_BASE+"/chat/completions" and model==GO_MODEL:
        data.update(thinking={"type":"disabled"},max_tokens=1800 if guide else 850)
    try:
        status,raw=(transport or _request)(url,key,json.dumps(data,ensure_ascii=False).encode("utf-8"),40 if guide else TIMEOUT,stop)
        if stop.is_set():
            raise ProviderError("已取消。")
        if status!=200:
            problem=("密钥无效或无权限" if status in (401,403) else
                     "余额或额度不足" if status==402 else "请求频率或额度受限" if status==429 else
                     "模型、版本或接口不受支持" if status in (400,404,422) else
                     "不跟随重定向，请核实原地址" if 300<=status<400 else "服务商未成功返回")
            raise ProviderError(f"HTTP {status}：{problem}；不会自动重试。")
        if not isinstance(raw,bytes) or len(raw)>MAX_RESPONSE:
            raise ProviderError("回复超出限制或格式不符。")
        payload=json.loads(raw)
        obj=payload["choices"][0]["message"]["content"]
        if not isinstance(obj,str) or not obj.strip():
            raise ValueError
        try:
            result=redact(obj,key)[:7500]
        except ValueError:
            raise ProviderError("回复过长或格式不符。") from None
        version=payload.get("model")
        if not isinstance(version,str) or not re.fullmatch(r"[\w.:/-]{1,120}",version) or key in version:
            version="服务商未提供可显示的版本"
        return {"text":result,"model":version}
    except ProviderError:
        raise
    except TimeoutError:
        raise ProviderError("连接或读取超时；不会自动重试。") from None
    except (OSError,http.client.HTTPException):
        raise ProviderError("网络或 TLS 连接失败；请核实地址和网络。") from None
    except (IndexError,KeyError,TypeError,ValueError,RecursionError):
        raise ProviderError("回复不是支持的 Chat Completions 文本格式。") from None
