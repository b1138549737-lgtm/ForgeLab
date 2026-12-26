"""Bounded, read-only source index. No secondary URLs are fetched."""
import re
from urllib.parse import urlsplit
from src.web_intake.public_page import _Article, _fetch_public, analyze_public_url, canonicalize_public_url
from src.web_intake.materials import _lines, sanitize_ai_materials


def cleaned(text):
    text = re.sub(r"https?://\S+", " [外链] ", str(text), flags=re.I)
    return sanitize_ai_materials(" ".join(_lines(text))) if len(text)<7400 else ""


class Library:
    def __init__(self):
        self.blocks = {}
        self.read = set()
        self.partial = False

    def add(self, prefix, lines):
        page = []
        size = 0
        for line in lines:
            if not line:
                continue
            if size + len(line)>2200 and page:
                self.blocks[prefix+str(len(self.blocks)+1)] = "\n".join(page)
                page, size = [], 0
            page.append(line[:2200])
            size += len(line)+1
            self.partial |= len(line)>2200
        if page:
            self.blocks[prefix+str(len(self.blocks)+1)] = "\n".join(page)

    def catalog(self):
        return {k:v[:55] for k,v in self.blocks.items()}

    def read_sections(self, ids:list[str]) -> dict:
        """按目录编号读取资料原文。一次最多 5 段，可再次调用。T 表格，R 资源入口，P 正文。"""
        out = {}
        for i in ids[:5]:
            if i in self.blocks:
                out[i] = self.blocks[i]
                self.read.add(i)
            else:
                out[i] = "无此编号"
        return out


def project(url, fetch=_fetch_public):
    url = canonicalize_public_url(url)
    if urlsplit(url).hostname != "oshwhub.com":
        raise ValueError("仅支持立创公开项目")
    html, media = fetch(url)
    data = analyze_public_url(url,fetcher=lambda _: (html,media))
    if data.get("source_status")!="live" or media=="text/plain":
        raise ValueError("未取得公开正文")
    page = _Article(oshw=True)
    page.feed(html)
    page.close()
    lib = Library()
    thumb = __import__('re').search(r'<img[^>]*?src="(?:https:)?(//image\.lceda\.cn/[^"]+)"[^>]*class="detail_thumb',html)
    lib.cover64='https:'+thumb[1] if thumb else ''
    lib.data=data
    scope = next((i for i in (3,2,1) if page.text[i] or page.anchors[i]),0)
    if not scope:
        raise ValueError("正文不可用")
    lib.links=[a[0] for a in page.anchors[scope]] + re.findall(r'https://(?:github\.com|raw\.githubusercontent\.com)/[\w./-]+',"".join(page.text[scope]))
    lib.add("R",(cleaned(" ".join(str(r.get(k) or "") for k in
                    ("provider","access_kind","filename","title","note"))) for r in data["items"]))
    for n,table in enumerate(page.tables[scope],1):
        lib.add("T",(f"表{n}行{idx} "+" | ".join(cleaned(c)[:200] for c in row)
                     for idx,row in enumerate(table,1)))
    lib.add("P",(cleaned(t) for t in _lines("".join(page.text[scope]))))
    lib.partial |= page.counts[scope]>=26000
    if not lib.blocks:
        raise ValueError("无可用资料")
    return cleaned(data["title"]), lib
