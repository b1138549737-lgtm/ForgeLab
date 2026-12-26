"""Explicit, evidence-labelled default browser handoffs. Never fetch a link here."""
from dataclasses import dataclass
import ipaddress
import re
from tkinter import messagebox
from urllib.parse import urlsplit
import webbrowser


LABEL = {
    "direct_artifact": "公开附件地址", "author_page": "作者资料页",
    "netdisk": "浏览器领取入口", "tutorial": "外链教程", "unavailable": "暂无入口",
}
TRUST = {
    "linked_by_source": "公开来源列出的链接；不保证可访问、最新或可烧录。",
    "source_page": "原项目说明页，不是已经找到的固件。",
    "pasted_unverified": "来自粘贴内容，未核验归属、访问权限或文件。",
    "unknown": "出处或访问仍需核验。",
}
_OPENABLE = frozenset(LABEL) - {"unavailable"}
_DOMAIN = re.compile(r"(?i)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}\Z")
_PRIVATE = (".local", ".localhost", ".internal", ".lan", ".home.arpa", ".example", ".invalid", ".test", ".onion")


@dataclass(frozen=True)
class EvidenceLink:
    label: str
    kind: str
    href: str
    detail: str
    source_url: str = ""
    title: str = ""
    authorship: str = "unknown"


def evidence_link(row, source_url=""):
    if not isinstance(row, dict) or row.get("access_kind") not in _OPENABLE:
        return None
    url = row.get("action_url")
    if not isinstance(url, str) or not url or len(url) > 1800:
        return None
    if any(ord(ch) < 33 or ord(ch) == 127 or ch == "\\" for ch in url):
        return None
    try:
        target = urlsplit(url)
        host = target.hostname or ""
        youtube_query = (row["access_kind"] == "tutorial" and host == "www.youtube.com"
                         and target.path == "/watch" and re.fullmatch(r"v=[A-Za-z0-9_-]{11}",target.query))
        if (target.scheme != "https" or target.port not in (None,443)
                or target.username is not None or target.password is not None
                or (target.query and not youtube_query) or target.fragment or not _DOMAIN.fullmatch(host)
                or host.lower().endswith(_PRIVATE) or host.lower().startswith("localhost.")):
            return None
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            return None
    except ValueError:
        return None
    kind = row["access_kind"]
    try:
        from src.web_intake.references import classify_reference
        candidate = classify_reference(url, source_url or "", row.get("title", ""), authorship=row.get("authorship", "unknown"))
    except (ImportError, TypeError, ValueError):
        return None
    if not candidate or candidate.get("access_kind") != kind or candidate.get("action_url") != url:
        return None
    authority = row.get("authorship")
    authority = authority if isinstance(authority,str) and authority in TRUST else "unknown"
    return EvidenceLink(LABEL[kind], kind, url, TRUST[authority], source_url or "", row.get("title", ""), authority)


def open_evidence(parent, link):
    """Ask once about the selected observed link; the default browser owns subsequent behavior."""
    if not isinstance(link, EvidenceLink):
        return None
    link = evidence_link({"access_kind":link.kind, "action_url":link.href, "title":link.title,
                          "authorship":link.authorship}, link.source_url)
    if link is None:
        return None
    caution = ("浏览器可能按设置开始下载；ForgeLab 不下载、不解压、不运行文件。"
               if link.kind == "direct_artifact" else
               "浏览器可能提示登录或领取；ForgeLab 不代登录、购买或下载。")
    if not messagebox.askyesno("在系统浏览器打开", f"{link.label}\n{link.href}\n\n{link.detail}\n{caution}",
                               parent=parent.winfo_toplevel()):
        return False
    try:
        return bool(webbrowser.open_new_tab(link.href))
    except (OSError, webbrowser.Error):
        return False
