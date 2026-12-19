"""Turn an explicitly chosen public OSHWHub project URL into a local material checklist.

This is not a downloader, authenticated browser, or firmware compatibility judgment.
"""
import re

from .fetch import FetchError, fetch
from .links import canonicalize, parse_html, parse_paste
from .materials import analyze_sources, prepare_ai_materials, sanitize_ai_materials

__all__=["analyze","analyze_sources","prepare_ai_materials","sanitize_ai_materials"]

PET="https://oshwhub.com/sngelswyh/stm32-smart-desktop-pet"
PET_PACK="https://pan.quark.cn/s/c42a0e2e4523"
_VERSION=re.compile(r"(?i)(?<![A-Za-z0-9])v?[0-9]+\.[0-9]+\.[0-9]+(?![0-9.])")


def _result(source,status,title,items,detail,next_action):
    return dict(title=title or "公开工程："+source.rsplit("/",1)[-1],source_url=source,
                source_status=status,source_detail=detail,items=items,next_action=next_action)


def _snapshot(reason):
    def _row(title,priority,url,note):
        return dict(title=title,priority=priority,url=url,note=note)
    return _result(PET,"snapshot","STM32 智能桌宠",
        [_row("V1.2.1 资料包（作者夸克网盘）","required",PET_PACK,
              "2026-12-19 作者原页列出的链接；没有访问网盘，未核验下载权限、内容或当前有效性。"),
         _row("V1.2.1 原理图 / PCB（另取）","required",PET,
              "在作者原页选择 V1.2.1 的电路图与 PCB，不假定它们已在网盘包内；这里只指向项目页。"),
         _row("语音模块：按板上标签选择对应资料","conditional",None,
              "先按实物或作者说明确认 CI-03T / SU-03T1，再选对应资料；不是两种都下，也不要把 OTA 包当普通固件。"),
         _row("V1.2.1 教程","optional","https://www.bilibili.com/video/BV1XRhyzGE2E/",
              "作者原页列出的同版教程；不是工程或可烧录文件。")],
        f"{reason} 以下来自 2026-12-19 作者公开页面的人工核查快照，不是当前网页或下载结果。",
        "先在原页核对版本与模块。手动取得同一版本的资料包和工程图，再到「本地资料」页清点。")


def analyze(url,*,pasted_text=None):
    """Synchronous; call on a worker from GUI. A supplied paste is always offline."""
    source=canonicalize(url)
    if pasted_text is not None:
        title,items=parse_paste(pasted_text,source)
        return _result(source,"pasted","",items,
                  "仅提取你粘贴的未核验描述，不保证文字来自该页面；没有联网。",
                  "回作者原页检查候选链接和版本后再手动下载。" if items else
                  "没有找到明确的资料链接。请粘贴带公开链接和用途的原页资料段落。")
    try:
        title,items=parse_html(fetch(source),source)
        if source==PET and items:
            # Never elevate older bundles or a mixed-version anchor to the required V1.2.1 list.
            items=[x for x in items if {v.lower().lstrip("v") for v in _VERSION.findall(x["note"])}=={"1.2.1"}]
            if not any(x["url"]==PET_PACK for x in items) or not any(x["title"]=="图纸 / 工程" for x in items):
                return _snapshot("原页未能独立识别所需的 V1.2.1 资料包与图纸两项。")
        if items:
            return _result(source,"live",title,items,
                       "候选链接来自本次读取的公开 HTML；未访问网盘、仓库或附件。可能不完整。",
                       "到作者原页确认板版和材料，手动下载后用「本地资料」清点。")
        reason="原页静态 HTML 未提供可识别的资料链接。"
    except FetchError as exc:
        reason=str(exc)
    if source==PET:
        return _snapshot(reason)
    return _result(source,"unavailable","",[],reason,
                   "在浏览器打开原页并粘贴作者公开的资料说明和链接；页面打不开时请向作者索取。")
