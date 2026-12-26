"""Opt-in Go lab. Only our pinned HTTP transport ever receives the real credential."""
import asyncio
import json
import re
import secrets
import threading
from contextlib import asynccontextmanager

import httpx2 as httpx
from openai import AsyncOpenAI
from pydantic import BaseModel
from pydantic_ai import Agent, ToolOutput
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.usage import UsageLimits
from src.providers.compatible import GO_BASE, GO_MODEL, _request


class KeyUnavailable(Exception):
    pass


def clipboard_key():
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    try:
        key = root.clipboard_get().strip()
    finally:
        root.destroy()
    if not re.fullmatch(r"oc_sk_[a-zA-Z0-9_-]{20,180}", key):
        raise KeyUnavailable()
    return key


@asynccontextmanager
async def session(key, stats):
    endpoint = GO_BASE + "/chat/completions"

    async def send(request):
        if request.method != "POST" or str(request.url) != endpoint:
            raise ValueError("Unexpected endpoint")
        body = json.loads(request.content)
        if body["model"] != GO_MODEL:
            raise ValueError("Unexpected model")
        body["thinking"] = {"type": "disabled"}
        if "max_completion_tokens" in body:
            body["max_tokens"] = body.pop("max_completion_tokens")
        raw = json.dumps(body, ensure_ascii=False).encode()
        status, payload = await asyncio.to_thread(_request, endpoint, key, raw, 70, threading.Event())
        entry = {"status":status}
        stats.append(entry)
        if status == 200:
            obj = json.loads(payload)
            msg = obj["choices"][0]["message"]
            entry.update(model=obj.get("model"), calls=[c["function"]["name"] for c in msg.get("tool_calls") or []],
                         tokens=obj.get("usage",{}).get("total_tokens"))
        return httpx.Response(status, content=payload, headers={"content-type":"application/json"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(send), trust_env=False) as http:
        client = AsyncOpenAI(api_key="unused", base_url=GO_BASE, http_client=http, max_retries=0)
        yield OpenAIChatModel(GO_MODEL, provider=OpenAIProvider(openai_client=client))


class Check(BaseModel):
    nonce: str
    count: int


async def verify(key, stats):
    nonce = secrets.token_hex(6)
    seen = []

    def read_fixture() -> dict:
        """读取临时测试记录。"""
        seen.append(True)
        return {"nonce":nonce, "count":7}

    async with session(key,stats) as model:
        agent = Agent(model, tools=[read_fixture], output_type=ToolOutput(Check, name="finish"),
                      model_settings={"max_tokens":500})
        result = await agent.run("先调用 read_fixture，收到工具返回后用 finish 提交其中的 nonce 和 count。",
                                 usage_limits=UsageLimits(request_limit=4, tool_calls_limit=3))
    return bool(seen and result.output == Check(nonce=nonce,count=7) and len(stats)>=2)


if __name__ == "__main__":
    trace=[]
    try:
        print("verified",asyncio.run(verify(clipboard_key(),trace)))
    except Exception as exc:
        import traceback
        print("error",type(exc).__name__,[(f.name,f.lineno) for f in traceback.extract_tb(exc.__traceback__)[-6:]])
    print(trace)
