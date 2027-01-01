"""旧库只读，新项目和偏好独立保存。"""
import base64
import csv
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
from concurrent.futures import Future
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from src.api.copilot import Copilot, _encode_image, IMAGE_ERROR, IMAGE_LIMIT
from src.web_intake import public_page
from src.api import diagnostics, flash_tools, project_meta
from src.agent_lab import esp_station
from src.eda import coach66, interactive, live, multiple
from src.ui.project_space import (
    Projects, decode, hydrate, local_path, validate, validate_pair110, validate_record110,
)

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])).resolve()
_DEFAULTS = dict(theme="light", dev_prompt_preview=False, ai_privacy_mode="summary_only", onboarding_done=False)
_LOCK = threading.RLock()
_EDA_LOCK = threading.Lock()
_PART = re.compile(r"C[1-9][0-9]{0,9}")
_SCAN_ERROR = "未检测到已打开的嘉立创 EDA 专业版，请先打开工程并确保 lceda-pro CLI 在 PATH 中。"


def _obj(value):
    return value if isinstance(value, dict) else {}


def _rows(value):
    return value if isinstance(value, (list, tuple)) else []


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _number(value):
    if type(value) is int and 0 <= value < 2**53:
        return value
    return int(value) if re.fullmatch(r"[0-9]{1,12}", _text(value)) else 0


def _url(value, cover=False):
    value = _text(value)
    if cover and re.fullmatch(r"data:image/[a-z0-9.+-]+(?:;[^,\s]*)?,.+", value, re.I):
        return value
    try:
        parsed = urlsplit(value)
        if (parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username
                and not re.search(r"[\s\\\x00-\x1f]", value)):
            _ = parsed.port
            return value
    except ValueError:
        pass
    return ""


def _summary(row):
    broken = bool(row.get("unreadable"))
    evidence = bool(row.get("hasEvidence"))
    board = bool(row.get("hasBoard"))
    if broken:
        badge, tone = "存档异常", "error"
    elif evidence:
        badge, tone = "已对齐 EDA", "ok"
    elif board:
        badge, tone = "含板图数据", "info"
    else:
        badge, tone = "待补充资料", "warn"
    return dict(key=_text(row.get("key")), title=_text(row.get("title")),
                url=_text(row.get("url")), cover=_url(row.get("cover"), True),
                date=_text(row.get("date")), star=bool(row.get("star")),
                has_board=board, has_evidence=evidence, unreadable=broken,
                pos=_number(row.get("pos")), verified=_number(row.get("verified")),
                status_badge=badge, status_tone=tone)


def _table(db, name):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                           (name,)).fetchone())


class _ProjectView(Projects):
    """让旧 listing 的建表语句只作用于内存，原库通过只读 URI 挂载。"""

    def __init__(self, path, stars):
        super().__init__(path)
        self.stars = stars

    def connect(self):
        db = sqlite3.connect(":memory:", uri=True)
        try:
            db.execute("ATTACH DATABASE ? AS archive", (self.path.as_uri() + "?mode=ro",))
            db.execute("CREATE TEMP VIEW projects AS SELECT * FROM archive.projects")
            db.execute("CREATE TABLE preferences(name TEXT PRIMARY KEY, value INTEGER)")
            if self.stars is not None:
                db.executemany("INSERT OR IGNORE INTO preferences VALUES (?,1)",
                               (("star:" + k,) for k in self.stars if isinstance(k, str)))
            else:
                db.execute("INSERT INTO preferences SELECT name,value FROM archive.preferences")
            if not db.execute("SELECT 1 FROM archive.sqlite_master WHERE name='previous110'").fetchone():
                db.execute("CREATE TABLE previous110(id TEXT, successor INTEGER)")
            return db
        except Exception:
            db.close()
            raise


def _bom(row, tag, name, index):
    if isinstance(row, (tuple, list)):
        comment, model, spec, package, code, qty, refs, note = (list(row[:8]) + [""] * 8)[:8]
        row = dict(name=_text(model) or _text(comment) or _text(spec), footprint=package,
                   lcsc=code, qty=qty, refs=refs, note=note)
    refs = row.get("refs")
    if isinstance(refs, str):
        refs = re.split(r"[,，、;；\s]+", refs)
    refs = [_text(ref) for ref in _rows(refs) if _text(ref)]
    qty = _number(row.get("qty"))
    note = _text(row.get("note")) or _text(row.get("reason101")) or _text(row.get("status"))
    status = "review"
    if row.get("optional") is True or re.search(r"\b(?:DNP|DNI|optional)\b|不贴|不焊|选装", note, re.I):
        status = "optional"
    elif (row.get("valid") is True or row.get("status") == "aligned") and refs and (
            qty == len(set(refs)) == len(refs) and not row.get("hold101")
            and not re.search("待核|冲突|缺失", note)):
        status = "aligned"
    return dict(id=f"{tag}:{index}", board=name, refs=refs, qty=qty, status=status,
                name=_text(row.get("name")) or _text(row.get("model101")) or _text(row.get("label")),
                footprint=_text(row.get("footprint")) or _text(row.get("pkg")),
                lcsc=_text(row.get("lcsc")) or _text(row.get("code")), note=note)


def _geometry(ev, materials=()):
    view = _obj(ev.get("view59"))
    if not view:
        return None
    try:
        border = coach66.geometry(view["border"])
        layers = {str(k): [[coach66.scalar(w), coach66.geometry(d)] for w, d in paths]
                  for k, paths in _obj(view.get("layers")).items()
                  if str(k) in ("1", "2", "3", "4", "12")}
        fields = ("pin", "layer", "x", "y", "kind", "w", "h", "angle", "hole")
        pads = {ref: [dict(zip(fields, coach66.pad(list(p)))) for p in items]
                for ref, items in _obj(view.get("pads")).items() if isinstance(ref, str)}
        components = []
        for link in _rows(ev.get("links57")):
            side = {"顶面": "T", "底面": "B", "T": "T", "B": "B"}.get(link.get("side"))
            if side and _text(link.get("ref")):
                x, y = link["xy"]
                components.append(dict(ref=link["ref"], side=side, x=coach66.scalar(x),
                                       y=coach66.scalar(y), label=_text(link.get("label"))))
        models = {ref: _text(line.get("model")) for line in materials if isinstance(line, dict)
                  for ref in _rows(line.get("refs")) if isinstance(ref, str)}
        return dict(border=border, layers=layers, pads=pads, components=components,
                    warning=_text(view.get("warning")),
                    **diagnostics.topology(view.get("routes72") or ev.get("routes72"), models))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        # 旧存档的残缺几何不应影响 BOM 和其余板件。
        return None


def _boards(state, ui, assets, exports, risks, full):
    index = {_text(b.get("tag")): b for b in _rows(assets.get("board_index"))
             if isinstance(b, dict) and _text(b.get("tag"))}
    raw = _obj(assets.get("board_rows"))
    partial = _obj(state.get("partialMaterials"))
    for tag in (*exports, *raw, *partial):
        index.setdefault(tag, {})
    cart = _obj(ui.get("cart"))
    active = _obj(cart.get("material46")).get("evidence")
    evidence = {}
    for item in [active, *_rows(cart.get("bank66"))]:
        if not isinstance(item, dict) or not item:
            continue
        name = _text(item.get("board66"))
        tag = _text(item.get("tag87")) or next(
            (k for k, b in index.items() if name and b.get("name") == name), name)
        if tag:
            index.setdefault(tag, {})
            evidence[tag] = item

    boards, preview, geometries = [], [], {}
    pad_count = group_count = 0
    for tag, info in index.items():
        ev = evidence.get(tag, {})
        geometry = _geometry(ev, _rows(raw.get(tag)))
        if geometry:
            geometries[tag] = geometry
        files, points, model, summary, _, gap = exports.get(tag, ({}, [], {}, {}, "", ""))
        model = _obj(model)
        name = (_text(info.get("name")) or _text(ev.get("board66")) or
                _text(model.get("name")) or _text(_obj(_obj(summary).get("target")).get("board")) or tag)
        risks.extend([info.get("gap"), gap, *_rows(ev.get("issues"))])
        points = _rows(model.get("points")) or _rows(points) or _rows(ev.get("links57"))
        refs = {_text(p.get("ref")) for p in points if isinstance(p, dict)}
        pads = _obj(_obj(ev.get("view59")).get("pads"))
        count = sum(len(_rows(v)) for v in pads.values()) or sum(
            len(_rows(_obj(p).get("pads"))) for p in points)
        if not count:
            count = sum(len(_obj(v)) for v in _obj(_obj(assets.get("relay_pads")).get(tag)).values())
        pad_count += count
        groups = _rows(ev.get("groups61"))
        materials = _rows(raw.get(tag)) or _rows(partial.get(tag)) or _rows(model.get("lines"))
        rows = groups or materials
        # 同一板的证据分组通常只有合并标签，按完整位号匹配原 BOM 补齐封装和料号。
        by_refs = {}
        if groups and materials:
            for material in materials:
                if not isinstance(material, (dict, list, tuple)):
                    continue
                part = _bom(material, tag, name, 0)
                key = tuple(sorted(part["refs"]))
                if key:
                    by_refs[key] = None if key in by_refs else part
        total = 0
        for row in rows:
            if not row or not isinstance(row, (dict, list, tuple)):
                continue
            total += 1
            item = _bom(row, tag, name, total)
            refs.update(item["refs"])
            if full or len(preview) < 120:
                match = by_refs.get(tuple(sorted(item["refs"])))
                if match:
                    for field in ("footprint", "lcsc", "name"):
                        item[field] = item[field] or match[field]
                preview.append(item)
        group_count += total
        formats = set(_obj(files)) | {v for v in _rows(info.get("files")) if isinstance(v, str)}
        boards.append(dict(id=tag, name=name, ref_count=len(refs - {""}) or _number(info.get("positions")),
                           bom_count=total, has_pads=count > 0,
                           has_3d=bool(formats & {"step", "obj", "3d", "stp"} or info.get("has_3d"))))
    stats = dict(board_count=len(boards), bom_group_count=group_count, pad_count=pad_count)
    return boards, preview, stats, geometries


def _detail(key, state, ui, record, date, star, warning, full=False):
    assets = record["assets"]
    author = state.get("author101")
    intro = _text(author) or _text(_obj(author).get("intro"))
    summary = intro or _text(state.get("summary"))
    risks = list(_rows(state.get("risks"))) + list(_rows(ui.get("incidentLog")))
    for group in state["groups"]:
        for row in group:
            text = _text(row) or _text(_obj(row).get("text")) or _text(_obj(row).get("name"))
            summary = summary or text
            if _obj(row).get("hold") or re.search("冲突|缺失|待核|缺少|不一致|待补", text):
                risks.append(text)
    boards, preview, stats, geometries = _boards(state, ui, assets, record["boards"], risks, full)
    highlights = []
    for risk in risks:
        line = (_text(risk) or _text(_obj(risk).get("text"))).split("\n")[0][:120]
        if line and line not in highlights:
            highlights.append(line)
        if len(highlights) == 5:
            break

    sources = []

    def add(kind, title, snippet="", url=""):
        sources.append(dict(id=f"{kind}:{len(sources)}", kind=kind, title=title,
                            snippet=snippet[:240], url=url))

    if intro:
        add("author_note", "作者说明", intro)
    if _url(state["url"]):
        add("link", "项目主页", url=_url(state["url"]))
    for entry in _rows(assets.get("downloads84")):
        if len(_rows(entry)) == 2 and _text(entry[0]):
            add("attachment", _text(entry[0]), url=_url(entry[1]))
    for board in boards:
        add("eda", board["name"], f"位号 {board['ref_count']} 个，BOM {board['bom_count']} 组")
    stats["source_count"] = len(sources)
    return dict(key=key, title=state["title"], url=state["url"], cover=_url(state.get("cover"), True),
                date=date, star=star, overview_summary=summary[:320] or "暂无项目简介，可先查看已有资料。",
                risk_highlights=highlights, boards=boards, bom_preview=preview, sources=sources,
                board_geometries=geometries, stats=stats, read_only_warning=warning)


def _board_data(ev, model):
    # 交互式 BOM 可提供引脚网络，但没有铜线坐标。只保留可定位的端点。
    if not ev.get("routes72") and not ev["view59"].get("routes72"):
        endpoints = {}
        for point in model["points"]:
            names = _obj(point.get("netNames"))
            ref = point["ref"].strip().upper()
            for pin, layer, x, y, *_ in ev["view59"]["pads"].get(ref, []):
                net = _text(names.get(str(pin)))
                if net and len(net) <= 64:
                    endpoints.setdefault(net, []).append([ref, str(pin), layer, x, y])
        nets = {n: dict(ends=ends) for n, ends in endpoints.items() if 1 < len(ends) <= 150}
        if nets:
            ev["view59"]["routes72"] = dict(nets=diagnostics.topology(dict(nets=nets))["nets"])
    lines = [dict(refs=[r.strip().upper() for r in line["refs"]],
                  **{k: _text(line.get(k)) for k in ("model", "spec", "pkg", "code")})
             for line in model["lines"]]
    if _text(model.get("outlineWarning")):
        ev["view59"]["warning"] += " " + model["outlineWarning"]
    return dict(evidence=ev, lines=lines)


def _next_detail(data):
    rows, bank, seen, conflicts = {}, [], {}, set()
    for name, board in data["boards"].items():
        ev = board["evidence"]
        if not name or ev["board66"] != name:
            raise ValueError
        bank.append(ev)
        rows[name] = board["lines"]
        for line in rows[name]:
            signature = tuple(line[k].casefold() for k in ("model", "spec", "pkg", "code"))
            for ref in line["refs"]:
                if seen.setdefault(ref, signature) != signature:
                    conflicts.add(ref)
    risks = [f"跨板同名位号 {ref} 在多块板中型号或规格不同，采购请分板核对"
             for ref in sorted(conflicts)]
    risks.extend(_rows(data.get("risks")))
    state = dict(title=data["title"], url=_url(data.get("url")), groups=[], risks=risks,
                 summary=data.get("summary", "已保存板图和 BOM，原理图连接和装配方向待核。"))
    record = dict(assets=dict(board_rows=rows), boards={})
    date = time.strftime("%m-%d %H:%M", time.localtime(data["updated_ts"]))
    detail = _detail(data["key"], state, dict(cart=dict(bank66=bank)), record,
                     date, data["star"], "", full=True)
    detail["risk_highlights"] = risks + [r for r in detail["risk_highlights"] if r not in risks]
    if state["url"]:
        detail["sources"].extend(data["sources"])
        detail["stats"]["source_count"] = len(detail["sources"])
        detail["bom_items"] = data["bom_items"]
        if not bank:
            detail.update(status_badge="公开资料 · 待连 EDA", status_tone="warn")
            detail["bom_preview"] = data["bom_items"]
            detail["stats"]["bom_group_count"] = len(data["bom_items"])
    return detail


def _public_data(page):
    sources = []
    for item in page["items"]:
        link = _url(item.get("url"))
        sources.append(dict(id=f"public:{len(sources)}", kind="link" if link else "attachment",
                            title=_text(item.get("title")) or _text(item.get("filename")) or "公开资料线索",
                            snippet=_text(item.get("note"))[:240], url=link))
    risks = list(page.get("revision_clues", []))
    for field in ("note", "source_detail"):
        if _text(page.get(field)):
            risks.append(page[field])
    items = []
    for group in page.get("bom_sources", []):
        for row in group["rows"]:
            entry = _bom(dict(name=row.get("model") or row.get("name"), refs=row.get("ref"),
                              pkg=row.get("package"), code=row.get("code"), qty=row.get("qty"),
                              note=" · ".join(filter(None, (group["title"], row.get("status"), row.get("note"))))),
                         "public", "公开资料", len(items))
            if not entry["qty"]:
                entry["qty"] = None  # 未知数量不等于零
            items.append(entry)
    return dict(key="next:" + uuid.uuid4().hex[:16], title=page["title"], url=page["source_url"],
                summary=page["public_excerpt"], sources=sources, risks=risks, bom_items=items,
                boards={}, star=False, updated_ts=time.time())


def _capture_geometry(sid, target, files, points):
    native = interactive.native(sid, target)
    pads = interactive.capture_pads(sid, target)
    return interactive.convert(native["files"], pads, files["positions"], points,
                               live.table(files["bom"]), target["board"])


def _capture_active(sid, target):
    summary, files = live.capture(sid, target)
    points = live.lookup(summary["bom"], live.placement(summary["positions"]))
    model = _capture_geometry(sid, target, files, points)
    if live.identify(sid) != target:
        raise ValueError
    return model


def _local_boards(path):
    if not path.is_file():
        raise FileNotFoundError
    if path.stat().st_size > 3_000_000:
        raise OverflowError
    try:
        evidence = coach66.load_boards(path)
    except ValueError:
        evidence = None
    with path.open("rb") as stream:
        body = stream.read(3_000_001)
    if len(body) > 3_000_000:
        raise OverflowError
    data = json.loads(body.decode("utf-8-sig"))
    if isinstance(data, dict) and evidence is None:
        evidence, data = [coach66.snapshot66(data)], [data]
    elif isinstance(data, list) and evidence:
        # 二次读取原始 BOM 时，防止同路径文件被替换后混入另一块板。
        for ev, model in zip(evidence, data, strict=True):
            if coach66.snapshot66(model)["fingerprint57"] != ev["fingerprint57"]:
                raise ValueError
    else:
        raise ValueError
    return [_board_data(ev, model) for ev, model in zip(evidence, data, strict=True)]


def _valid(name, value):
    if name in ("dev_prompt_preview", "onboarding_done"):
        return type(value) is bool
    return value in {"theme": ("light", "dark"),
                     "ai_privacy_mode": ("summary_only", "full_context")}.get(name, ())


def _settings(data):
    return {k: data[k] if _valid(k, data.get(k)) else default for k, default in _DEFAULTS.items()}


_PHOTO_SLOTS = threading.BoundedSemaphore(6)
_PHOTO_PENDING = {}
_PHOTO_LOCK = threading.Lock()
_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _catalog_bytes(url, limit, accept):
    request = Request(url, headers={"User-Agent": _AGENT, "Accept": accept})
    with build_opener(_NoRedirect()).open(request, timeout=12) as response:
        blob = response.read(limit + 1)
        if len(blob) > limit:
            raise ValueError
        return blob


def _shop(code):
    return f"https://so.szlcsc.com/global.html?k={code}"


def _pdf(url):
    return url if project_meta.web_url(url) and url.startswith("https://") else ""


def _catalog_item(code):
    from src.agent_lab.catalog93 import miniature
    url = f"https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}"
    data = json.loads(_catalog_bytes(url, 2 * 1024**2, "application/json"))["result"]
    model = _text(data.get("productModel"))
    images = [u for u in _rows(data.get("productImages"))
              if project_meta.web_url(u) and u.startswith("https://assets.lcsc.com/")]
    if not model or not images:
        raise ValueError
    image = min(images, key=lambda u: "_front" not in urlsplit(u).path.lower())
    return dict(code=code, model=model, brand=_text(data.get("brandNameEn")) or _text(data.get("brandNameCn")),
                package=_text(data.get("encapStandard")), datasheet_url=_pdf(data.get("pdfUrl")),
                photo=miniature(_catalog_bytes(image, 5 * 1024**2, "image/*")))


def _cached_item(path, code):
    try:
        stat = path.stat()
        if stat.st_size > 500000 or path.is_symlink():
            return None, False
        item = json.loads(path.read_text("utf8"))
        if (item.get("code", code) != code or not _text(item.get("model"))
                or not base64.b64decode(item["photo"], validate=True).startswith(b"\xff\xd8\xff")):
            return None, False
        fresh = (0 <= time.time() - stat.st_mtime < 14 * 86400
                 and isinstance(item.get("brand"), str)
                 and item.get("datasheet_url") == _pdf(item.get("datasheet_url")))
        return item, fresh
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RecursionError):
        return None, False


class ForgeLabApi:
    def __init__(self, db_path: Path | None = None, config_path: Path | None = None):
        # pywebview 会递归公开非私有对象的方法，Path 必须保持私有。
        self._db_path = Path(db_path or os.getenv("FORGELAB_NEXT_DB") or local_path()).absolute()
        self._config_path = Path(config_path or self._db_path.with_name("next_ui_config.json"))
        self._star_key = "_stars:" + self._db_path.name
        self._meta_dir = self._db_path.parent / "next_meta"
        self._folder = self._db_path.parent / "next_projects"
        self._set_window(None)
        self._station = esp_station.Station()
        self._monitor_lock = threading.Lock()
        self._closing = False
        self._copilot = Copilot(self, _LOCK)

    def run_firmware_check(self, case_id: str = "T2") -> dict:
        import judge
        from src.mcp_server.server import CASES, firmware
        if case_id not in CASES:
            return dict(ok=False, error="请选择有效的离线核对用例。")
        descriptions = ("图纸与整包均为 A 版。", "B 版图纸误配 A 版整包。",
                        "换回 B 版整包并重新核对。", "同名应用文件字节发生变化。", "缺少判定引脚所需的证据。")
        cases = [dict(id=k, label=judge.LABELS[k], desc=d) for k, d in zip(CASES, descriptions)]
        try:
            r = firmware(case_id)
            file, build = r["file_check"], r["build_evidence_check"]
            report = dict(case_id=case_id, case_label=judge.LABELS[case_id], overall=r["overall"],
                          evidence_kind=r["evidence_kind"], file_status=file["status"], file_reason=file["reason"],
                          expected_sha256=file.get("expected_sha256"), actual_sha256=file.get("actual_sha256"),
                          build_status=build["status"], build_reason=build["reason"], signal_checks=r["signal_checks"],
                          missing=r["missing"], next_action_label=r["next_action"], summary=r["headline"])
            return dict(ok=True, cases=cases, report=report)
        except Exception:
            return dict(ok=False, error="离线样例核对失败，请检查工程文件和临时目录权限。")

    def list_serial_ports(self) -> dict:
        try:
            from src.agent_lab.flash_coach import ports
            return dict(ok=True, items=[dict(port=p, label=label, bluetooth=label == "蓝牙")
                                        for p, label in ports().items() if re.fullmatch("COM[1-9][0-9]{0,4}", p)])
        except Exception:
            return dict(ok=True, items=[], notice="无法枚举串口，请检查系统和设备连接。")

    def _flash_pick(self, action):
        import webview
        if action == "backup":
            paths = self._window.create_file_dialog(webview.FileDialog.SAVE, save_filename="backup.flapp",
                                                    file_types=("应用备份 (*.flapp)",))
        else:
            filters = {"static": "固件 (*.bin;*.uf2;*.elf;*.hex;*.json)",
                       "inspect": "工程清单或镜像 (*.json;*.bin)",
                       "restore": "应用备份 (*.flapp)", "update": "工程清单 (*.json)"}
            paths = self._window.create_file_dialog(webview.FileDialog.OPEN, file_types=(filters[action],))
        return paths[0] if paths else ""

    def _flash_bom(self, data):
        key = data.get("project_key") or ""
        if key.startswith("next:") or re.fullmatch("[a-fA-F0-9]{32}", key):
            project = self._open(key, full=True)["project"]
        else:
            project = _obj(data.get("demo_project"))
        names = {b["id"]: b["name"] for b in project.get("boards", [])}
        bid = data.get("board_id") or next(iter(names), "")
        if names and bid not in names:
            raise ValueError
        rows = []
        for row in project.get("bom_preview", project.get("bom", [])):
            prefix = row.get("id", "").rsplit(":", 1)[0]
            tag = row.get("board_id") or (prefix if prefix in names else "")
            if tag:
                if tag != bid:
                    continue
            elif row.get("board"):
                if row["board"] not in (bid, names.get(bid)) or list(names.values()).count(row["board"]) > 1:
                    continue
            elif len(names) > 1:
                continue
            rows.append(row)
        return rows

    def inspect_firmware_file(self, payload: dict) -> dict:
        try:
            path = payload.get("file_path") or self._flash_pick("static")
            if not path:
                return dict(ok=True, cancelled=True)
            return dict(ok=True, report=flash_tools.inspect_firmware_file(path, self._flash_bom(payload)))
        except Exception:
            return dict(ok=False, error="请核对项目、板件及固件文件，文件上限 32 MB。")

    def detect_flash_environment(self) -> dict:
        try:
            return dict(ok=True, toolchains=flash_tools.detect_flash_toolchains(),
                        uf2_drives=flash_tools.detect_uf2_drives(), status="仅检测工具和 UF2 卷，未验证串口。")
        except OSError:
            return dict(ok=False, error="无法读取本机工具或卷信息。")

    def esp_station_action(self, payload: dict) -> dict:
        data = _obj(payload)
        action, port = data.get("action"), _text(data.get("port"))
        if action not in ("probe", "inspect", "backup", "restore", "update", "write") or not re.fullmatch(
                "COM[1-9][0-9]{0,4}", port):
            return dict(ok=False, error="请选择有效操作和串口。")
        ticket = data.get("ticket", "")
        if action == "write" and not _text(ticket):
            return dict(ok=False, error="写入前请重新核对工程并取得票据。")
        # 只有 Station 能调用选择器、绑定票据和确认写入。RPC 不接收写入路径。
        result = self._station.run(action, port=port, ticket=ticket, pick=lambda: self._flash_pick(action))
        if result.get("error") == "已取消。" or result.get("message", "").startswith("已取消"):
            return dict(ok=True, cancelled=True, message=result.get("message", "已取消。"))
        return dict(result, ok=not result.get("error"))

    def _monitor(self, action, *args):
        with self._monitor_lock:
            monitor = self._station.monitor
            try:
                if action == "start" and self._closing:
                    return dict(monitor.poll(), ok=False, error="窗口正在关闭。")
                result = getattr(monitor, action)(*args)
                if result.get("error"):
                    return dict(monitor.poll(), ok=False, error=result["error"])
                return dict(result, ok=True)
            except Exception:
                return dict(ok=False, lines=[], running=None, status="状态未知", error="串口监视操作失败。")

    def serial_monitor_start(self, port: str, baud: int = 115200) -> dict:
        if type(baud) is not int or not re.fullmatch("COM[1-9][0-9]{0,4}", _text(port)):
            return dict(self.serial_monitor_poll(), ok=False, error="串口或波特率无效。")
        return self._monitor("start", port, baud)

    def serial_monitor_poll(self) -> dict:
        return self._monitor("poll")

    def serial_monitor_stop(self) -> dict:
        return self._monitor("stop")

    def serial_monitor_clear(self) -> dict:
        return self._monitor("clear")

    def probe_esp_chip(self, port: str) -> dict:
        if not isinstance(port, str) or not re.fullmatch("COM[1-9][0-9]{0,4}", port):
            return dict(ok=False, error="串口名称无效。")
        try:
            exe = esp_station.executable()
        except Exception:
            return dict(ok=False, error="未找到用户安装的官方 esptool 5.x。")
        try:
            device, _ = esp_station.detect(exe, port)
            return dict(ok=True, device={k: device[k] for k in ("port", "chip", "revision", "mb", "psram", "version")})
        except Exception:
            return dict(ok=False, error="未能识别芯片，请检查连接、串口占用和设备型号。")

    def get_mcp_snippet(self) -> dict:
        from src.mcp_server.server import _tools
        # 客户端可能从任意目录启动，显式指定模块查找根目录。
        code = f"import sys,runpy;sys.path.insert(0,{str(ROOT)!r});runpy.run_module('src.mcp_server',run_name='__main__')"
        config = dict(command=sys.executable, args=["-I", "-B", "-X", "utf8", "-c", code])
        if getattr(sys, "frozen", False):
            mcp_exe = Path(sys.executable).resolve().parent / "ForgeLab-MCP.exe"
            if mcp_exe.is_file():
                config = dict(command=str(mcp_exe), args=[])
        tools = [dict(name=t["name"], title=t["annotations"]["title"], description=t["description"],
                      read_only=t["annotations"]["readOnlyHint"]) for t in _tools()]
        return dict(ok=True, **config, tools=tools,
                    config_json=json.dumps({"mcpServers": {"forgelab": config}}, ensure_ascii=False, indent=2))


    def evaluate_multimeter(self, payload: dict) -> dict:
        return diagnostics.diagnose(self, payload, multimeter=True)

    def run_board_audit(self, payload: dict) -> dict:
        return diagnostics.diagnose(self, payload, multimeter=False)

    def get_ai_status(self) -> dict:
        return self._copilot.status()

    def save_ai_config(self, payload: dict) -> dict:
        return self._copilot.save(payload)

    def copilot_preview(self, payload: dict) -> dict:
        return self._copilot.run(payload, preview=True)

    def copilot_chat(self, payload: dict) -> dict:
        return self._copilot.run(payload, preview=False)

    def _set_window(self, win, frameless=False):
        self._window = win
        self._frameless = frameless
        self._maximized = False
        self._restore_rect = None

    def window_info(self) -> dict:
        return dict(ok=True, frameless=self._frameless, maximized=self._maximized)

    def _control(self, method):
        if self._window is None:
            return dict(ok=False, error="未绑定桌面窗口。")
        try:
            getattr(self._window, method)()
            return dict(ok=True)
        except Exception:
            return dict(ok=False, error="窗口操作失败。")

    def window_minimize(self) -> dict:
        return self._control("minimize")

    def _work_area(self):
        import ctypes as c
        from ctypes import wintypes as w

        class Monitor(c.Structure):
            _fields_ = [("size", w.DWORD), ("screen", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]

        handle = self._window.native.Handle.ToInt64()
        if type(handle) is not int or not handle:
            return False
        hwnd = w.HWND(handle)
        user = c.windll.user32
        if self._maximized:
            if not self._restore_rect:
                return False
            target = self._restore_rect
            restore = None
        else:
            rect = w.RECT()
            if not user.GetWindowRect(hwnd, c.byref(rect)):
                return False
            restore = (rect.left, rect.top, rect.right-rect.left, rect.bottom-rect.top)
            user.MonitorFromWindow.restype = w.HANDLE
            monitor = user.MonitorFromWindow(hwnd, 2)
            info = Monitor(c.sizeof(Monitor))
            if not monitor or not user.GetMonitorInfoW(w.HANDLE(monitor), c.byref(info)):
                return False
            r = info.work
            target = (r.left, r.top, r.right-r.left, r.bottom-r.top)
        if not user.SetWindowPos(hwnd, 0, *target, 0x0004 | 0x0010):
            return False
        self._restore_rect = restore
        return True

    def window_toggle_maximize(self) -> dict:
        try:
            positioned = os.name == "nt" and self._frameless and self._work_area()
        except Exception:
            positioned = False
        result = dict(ok=True) if positioned else self._control("restore" if self._maximized else "maximize")
        if result["ok"]:
            self._maximized = not self._maximized
            result["maximized"] = self._maximized
        return result

    def window_close(self) -> dict:
        with self._monitor_lock:
            self._closing = True
            try:
                self._station.monitor.stop()
            except Exception:
                self._closing = False
                return dict(ok=False, error="串口监视器尚未停止，请重试。")
        result = self._control("destroy")
        if not result["ok"]:
            self._closing = False
        return result

    def _read(self):
        return sqlite3.connect(self._db_path.as_uri() + "?mode=ro", uri=True)

    def _config(self):
        try:
            return _obj(json.loads(self._config_path.read_text(encoding="utf-8")))
        except (FileNotFoundError, ValueError, RecursionError):
            return {}

    def _write(self, data, path=None):
        path = path or self._config_path
        if path.resolve() == self._db_path.resolve():
            raise ValueError("配置与项目库路径相同")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False)
        try:
            with tmp:
                json.dump(data, tmp, ensure_ascii=False, allow_nan=False)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)

    def _project_path(self, key):
        if not isinstance(key, str) or not re.fullmatch(r"next:[a-f0-9]{16}", key):
            raise ValueError
        path = self._folder / (key[5:] + ".json")
        if path.is_symlink() or path.resolve().parent != self._folder.parent.resolve() / self._folder.name:
            raise ValueError
        return path

    def _load_next(self, key):
        data = json.loads(self._project_path(key).read_text(encoding="utf8"))
        if (data["key"] != key or not _text(data["title"]) or not isinstance(data["boards"], dict)
                or (not data["boards"] and not _url(data.get("url")))
                or type(data["star"]) is not bool):
            raise ValueError
        return data

    def _next_items(self):
        items = []
        for path in self._folder.glob("*.json"):
            try:
                data = self._load_next("next:" + path.stem)
                detail = _next_detail(data)
                row = _summary(dict(detail, hasBoard=bool(data["boards"]), hasEvidence=bool(detail["board_geometries"])))
                if not data["boards"]:
                    row["status_badge"] = detail["status_badge"]
                items.append(dict(row, deletable=True, updated_ts=data["updated_ts"]))
            except Exception:
                continue
        return sorted(items, key=lambda item: item["updated_ts"], reverse=True)

    def import_public_url(self, url: str) -> dict:
        try:
            page = public_page.analyze_public_url(url)
        except ValueError as exc:
            return dict(ok=False, error=str(exc) or "公开网址无效。")
        except Exception:
            return dict(ok=False, error="无法读取公开静态正文，请检查网络和页面访问权限。")
        if page.get("source_status") != "live":
            return dict(ok=False, error="未读取到实时公开页。" + _text(page.get("source_detail")))
        try:
            data = _public_data(page)
            detail = _next_detail(data)
            with _LOCK:
                path = self._project_path(data["key"])
                if path.exists():
                    raise FileExistsError
                self._write(data, path)
            return dict(ok=True, project=detail, saved=True)
        except Exception:
            return dict(ok=False, error="公开资料整理或保存失败，请检查页面内容和项目目录权限。")

    def pick_copilot_image(self) -> dict:
        try:
            import webview
            paths = self._window.create_file_dialog(
                webview.FileDialog.OPEN, file_types=("图片 (*.png;*.jpg;*.jpeg;*.webp)",))
            if not paths:
                return dict(ok=True, cancelled=True)
            path = Path(paths[0])
            if not path.is_file() or path.stat().st_size > IMAGE_LIMIT:
                raise ValueError
            with path.open("rb") as stream:
                image = _encode_image(stream.read(IMAGE_LIMIT + 1))
            return dict(ok=True, image=dict(image, name=path.name))
        except Exception:
            return dict(ok=False, error=IMAGE_ERROR)

    def _save_boards(self, title, boards, target, skipped):
        try:
            with _LOCK:
                if target != "":
                    data = self._load_next(target)
                    _next_detail(data)
                else:
                    key = "next:" + uuid.uuid4().hex[:16]
                    if self._project_path(key).exists():
                        raise FileExistsError
                    data = dict(key=key, title=title, star=False, boards={})
                for board in boards:
                    name = board["evidence"]["board66"]
                    data["boards"][name] = board
                data["updated_ts"] = time.time()
                detail = _next_detail(data)
                self._write(data, self._project_path(data["key"]))
                return dict(ok=True, project=detail, imported_boards=len(boards),
                            skipped_boards=skipped, saved=True)
        except Exception:
            return dict(ok=False, error="项目保存失败，请检查目标项目、目录权限和磁盘空间。")

    def delete_project(self, key: str) -> dict:
        try:
            with _LOCK:
                self._load_next(key)
                self._project_path(key).unlink()
            return dict(ok=True)
        except Exception:
            return dict(ok=False, error="仅能删除有效的新版项目，请检查项目标识和文件权限。")

    def health(self) -> dict:
        try:
            count = 0
            if self._db_path.is_file():
                with closing(self._read()) as db:
                    if _table(db, "projects"):
                        count = db.execute("SELECT count(*) FROM projects").fetchone()[0]
            return dict(ok=True, version=(ROOT / "VERSION").read_text().strip(),
                        preview=(ROOT / "PREVIEW").read_text().strip(),
                        db_path=str(self._db_path), project_count=count + len(self._next_items()))
        except (OSError, sqlite3.Error):
            return dict(ok=False, error="无法读取版本信息或本地项目库。")

    def list_projects(self) -> dict:
        try:
            items = self._next_items()
            if self._db_path.is_file():
                with closing(self._read()) as db:
                    if _table(db, "projects"):
                        stars = None if _table(db, "preferences") else _rows(self._config().get(self._star_key))
                        overrides = _obj(self._config().get(self._star_key + ":overrides"))
                        for row in _ProjectView(self._db_path, stars).listing():
                            item = _summary(row)
                            item["star"] = overrides.get(item["key"], item["star"])
                            items.append(dict(item, deletable=False))
            return dict(ok=True, db_path=str(self._db_path), items=items)
        except (OSError, sqlite3.Error, ValueError):
            return dict(ok=False, error="无法读取项目列表，请检查本地项目库。")

    def open_project(self, key: str) -> dict:
        return self._open(key, full=False)

    def _open(self, key, full):
        if isinstance(key, str) and key.startswith("next:"):
            try:
                return dict(ok=True, project=_next_detail(self._load_next(key)))
            except Exception:
                return dict(ok=False, error="新版项目不存在或存档损坏。")
        if not _text(key):
            return dict(ok=False, error="项目标识不能为空。")
        try:
            if not self._db_path.is_file():
                return dict(ok=False, error="未找到项目库。")
            with closing(self._read()) as db:
                db.execute("BEGIN")
                row = _table(db, "projects") and db.execute(
                    "SELECT seq, summary, ui, assets FROM projects WHERE id=?", (key,)).fetchone()
                if not row:
                    return dict(ok=False, error="未找到该项目。")
                stamp = db.execute("SELECT stamp FROM projects WHERE id=?", (key,)).fetchone()[0]
                if _table(db, "preferences"):
                    star = bool(db.execute("SELECT 1 FROM preferences WHERE name=? AND value=1",
                                           ("star:" + key,)).fetchone())
                else:
                    star = key in _rows(self._config().get(self._star_key))
            star = _obj(self._config().get(self._star_key + ":overrides")).get(key, star)
            try:
                date = time.strftime("%m-%d %H:%M", time.localtime(stamp / 1e9))
            except (TypeError, OverflowError, ValueError, OSError):
                date = ""
            seq, meta, small, blob = row
            ui = decode(small)
            validate(ui)
            if ui["seq"] != seq:
                return dict(ok=False, error="项目进度序号不一致，无法打开。")
            record = decode(blob)
            validate_record110(record)
            warning = ""
            try:
                validate_pair110(decode(meta), ui, record)
            except Exception:
                warning = "项目摘要无法校验或与存档不一致，仅供只读查看。"
            host = SimpleNamespace(state={"id": 0, "busy": False})
            hydrate(host, record, ui)
            return dict(ok=True, project=_detail(key, host.state, ui, record, date, star, warning, full))
        except sqlite3.Error:
            return dict(ok=False, error="无法读取本地项目库。")
        except Exception:
            return dict(ok=False, error="项目存档损坏或当前 Windows 账户无法解密。")

    def eda_highlight_ref(self, ref: str, board_name: str = "") -> dict:
        if not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,39}", ref):
            return dict(ok=False, error="位号格式无效。")
        if not isinstance(board_name, str) or (board_name and not board_name.strip()):
            return dict(ok=False, error="板名无效。")
        if not _EDA_LOCK.acquire(blocking=False):
            return dict(ok=False, error="EDA 正在读取工程，请稍后再定位。")
        try:
            try:
                sessions = live.sessions()
            except Exception:
                sessions = []
            if not sessions:
                return dict(ok=False, error="未检测到已打开的嘉立创 EDA 专业版，请先在桌面专业版打开对应 PCB。")
            opened = []
            for session in sessions:
                try:
                    sid = session["id"]
                    target = live.identify(sid)
                    board = target["board"]
                except Exception:
                    continue
                opened.append(board)
                if board_name and board != board_name:
                    continue
                expected = {k: target.get(k) for k in ("project", "tab", "uuid", "board")}
                script = live.INFO + "const [expected,ref]=" + json.dumps([expected, ref]) + ";" + """
                const verify = async () => {
                    const current = await info();
                    if (!current || Object.keys(expected).some(k => current[k] !== expected[k]))
                        throw Error("PCB_CHANGED");
                };
                await verify();
                const comps = await eda.pcb_PrimitiveComponent.getAll();
                const ids = comps.filter(c => c.getState_Designator()?.trim().toUpperCase() === ref.toUpperCase())
                    .map(c => c.getState_PrimitiveId()).filter(Boolean);
                await verify();
                if (!ids.length) return {found:false};
                if (!eda.pcb_SelectControl?.doSelectPrimitives) throw Error("SELECT_UNSUPPORTED");
                const selected = await eda.pcb_SelectControl?.doSelectPrimitives?.(ids);
                if (selected === false) throw Error("SELECT_FAILED");
                await verify();
                if (eda.pcb_Document?.zoomToSelectedPrimitives)
                    await eda.pcb_Document?.zoomToSelectedPrimitives?.();
                else
                    await eda.dmt_EditorControl?.zoomToSelectedPrimitives?.(expected.tab);
                return {found:true, matched:ids.length};
                """
                result = live.invoke(sid, script)
                if result.get("found") is False:
                    return dict(ok=False, error=f"当前 PCB「{board}」中未找到位号 {ref}。")
                matched = _number(result.get("matched"))
                if not result.get("found") or not matched:
                    raise ValueError
                return dict(ok=True, ref=ref, board=board, matched=matched,
                            message=f"已在嘉立创 EDA「{board}」中定位 {ref}")
            if not opened:
                return dict(ok=False, error="请先在嘉立创 EDA 专业版打开对应 PCB 标签页。")
            return dict(ok=False, error=f"当前嘉立创 EDA 打开的是「{'、'.join(opened)}」，请切到「{board_name}」标签页后再定位。")
        except Exception:
            return dict(ok=False, error="定位未完成，请检查 PCB 标签页是否变化及专业版接口支持情况。")
        finally:
            _EDA_LOCK.release()

    def eda_scan(self) -> dict:
        try:
            items = [{field: str(row[field]).strip() if row.get(field) is not None else ""
                      for field in ("id", "title", "project", "board")}
                     for row in live.sessions() if isinstance(row, dict)]
            items = [item for item in items if item["id"]]
            if items:
                return dict(ok=True, items=items)
        except Exception:
            return dict(ok=False, items=[], error=_SCAN_ERROR)
        return dict(ok=False, items=[], error=_SCAN_ERROR)

    def _session_error(self, sid):
        if not _text(sid):
            return dict(ok=False, error="请先选择 EDA 会话。")
        scan = self.eda_scan()
        if not scan["ok"]:
            return dict(ok=False, error=scan["error"])
        if not any(item["id"] == sid for item in scan["items"]):
            return dict(ok=False, error="EDA 会话已失效，请重新扫描。")
        return None

    def eda_list_project_boards(self, sid: str) -> dict:
        error = self._session_error(sid)
        if error:
            return error
        try:
            tree = live.invoke(sid, multiple.TREE)
            project = _text(tree["project"])
            items = [dict(uuid=_text(i["uuid"]), name=_text(i["name"])) for i in tree["items"]]
            if not project or any(not i["uuid"] or not i["name"] for i in items):
                raise ValueError
        except Exception:
            return dict(ok=False, error="无法读取工程板件列表，请先打开工程。")
        active = ""
        try:
            target = live.identify(sid)
            if target.get("project", project) == project:
                active = _text(target.get("uuid"))
        except Exception:
            pass
        return dict(ok=True, project=project, title=_text(tree.get("title")) or project,
                    active_uuid=active, items=items)

    def eda_import_active(self, sid: str, mode: str = "all", target_project_key: str = "") -> dict:
        # pywebview 可能并行调用接口，两个导入不能交替切换 PCB 标签页。
        if not _EDA_LOCK.acquire(blocking=False):
            return dict(ok=False, error="正在读取 EDA 工程，请等待本次导入结束。")
        try:
            return self._import_eda(sid, mode, target_project_key)
        finally:
            _EDA_LOCK.release()

    def _import_eda(self, sid, mode, target_project_key):
        if mode not in ("active", "all"):
            return dict(ok=False, error="请选择全部板件或当前 PCB。")
        if target_project_key != "":
            try:
                self._load_next(target_project_key)
            except Exception:
                return dict(ok=False, error="请选择已有的新版项目。")
        if mode == "all":
            tree = self.eda_list_project_boards(sid)
            if not tree["ok"]:
                return tree
            title, items = tree["title"], tree["items"]
            if not 1 <= len(items) <= 10:
                return dict(ok=False, error="整工程导入需要 1 至 10 块 PCB，请检查工程或选择当前板。")
            if len({i["name"].casefold() for i in items}) != len(items):
                return dict(ok=False, error="工程存在重名板件，请区分板名后再导入。")
            quick = len(items) == 1 and tree["active_uuid"] == items[0]["uuid"]
        else:
            error = self._session_error(sid)
            if error:
                return error
            try:
                target = live.identify(sid)
                items = [dict(name=target["board"])]
                title = _text(target.get("title")) or target["board"]
            except Exception:
                try:
                    choice = live.single_board(sid)
                except Exception:
                    choice = None
                name = _text(_obj(choice).get("board"))
                return dict(ok=False, error=f"请在嘉立创 EDA 专业版中选中 PCB 标签页{name}后重试。")
            quick = True

        boards, skipped = [], []
        for item in items:
            try:
                if quick:
                    if mode == "all":
                        target = live.identify(sid)
                        if target["project"] != tree["project"] or target["uuid"] != item["uuid"]:
                            raise ValueError
                    model = _capture_active(sid, target)
                else:
                    _, _, _, model = multiple.capture_one(sid, tree["project"], item, _capture_geometry)
                if not model or model["name"] != item["name"]:
                    raise ValueError
                model = dict(model, layers={str(k): v for k, v in model["layers"].items()})
                ev = coach66.snapshot66(model)
                ev["view59"]["warning"] = "已读取 PCB 与 BOM，原理图连接须另行核对。"
                boards.append(_board_data(ev, model))
            except Exception:
                skipped.append(item["name"])
        if not boards:
            return dict(ok=False, error="未取得有效 PCB，请检查 BOM、贴片坐标和板图。", skipped_boards=skipped)
        return self._save_boards(title, boards, target_project_key, skipped)

    def import_local_board(self, file_path: str = "", target_project_key: str = "") -> dict:
        if file_path == "":
            if self._window is None:
                return dict(ok=False, error="请提供板图快照路径或在桌面窗口中选择文件。")
            try:
                import webview
                selected = self._window.create_file_dialog(
                    webview.FileDialog.OPEN, file_types=("ForgeLab 板图快照 (*.json)", "所有文件 (*.*)"))
                if not selected:
                    return dict(ok=True, cancelled=True)
                file_path = selected[0] if isinstance(selected, (tuple, list)) else selected
            except Exception:
                return dict(ok=False, error="无法打开文件选择窗口。")
        try:
            path = Path(file_path)
            return self._save_boards(path.stem, _local_boards(path), target_project_key, [])
        except OverflowError:
            return dict(ok=False, error="板图快照过大，文件不能超过 3 MB。")
        except OSError:
            return dict(ok=False, error="无法读取板图快照，请检查文件路径和权限。")
        except (json.JSONDecodeError, UnicodeDecodeError):
            return dict(ok=False, error="请选择 UTF-8 编码的有效 JSON 文件。")
        except Exception:
            return dict(ok=False, error="板图快照格式不符，请检查板名、几何、位号和 BOM。")

    def get_part_photo(self, lcsc_code: str, label: str = "") -> dict:
        if not isinstance(lcsc_code, str) or not _PART.fullmatch(lcsc_code):
            return dict(ok=False, status="invalid", error="无效的立创料号")
        code = lcsc_code
        path = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ForgeLab" / "catalog93" / (code + ".json")
        with _PHOTO_LOCK:
            pending = _PHOTO_PENDING.get(path)
            if pending is None:
                future = _PHOTO_PENDING[path] = Future()
        if pending is not None:
            return pending.result()
        try:
            item, fresh = _cached_item(path, code)
            if not fresh:
                try:
                    with _PHOTO_SLOTS:
                        item = _catalog_item(code)
                    self._write(item, path)
                except Exception:
                    if not item:
                        raise
            result = dict(ok=True, status="ok", code=code, model=item["model"],
                          brand=_text(item.get("brand")), package=_text(item.get("package")),
                          datasheet_url=_pdf(item.get("datasheet_url")),
                          photo="data:image/jpeg;base64," + item["photo"], url=_shop(code))
        except Exception:
            result = dict(ok=False, status="unavailable", code=code, url=_shop(code),
                          error="暂未获取到商品实物图")
        future.set_result(result)
        with _PHOTO_LOCK:
            del _PHOTO_PENDING[path]
        return result

    def open_part_link(self, lcsc_code: str) -> dict:
        if not isinstance(lcsc_code, str) or not _PART.fullmatch(lcsc_code):
            return dict(ok=False, status="invalid", error="无效的立创料号")
        link = _shop(lcsc_code)
        try:
            if webbrowser.open(link):
                return dict(ok=True, url=link)
        except Exception:
            pass
        return dict(ok=False, error="无法打开立创商城商品页。", url=link)

    def open_external_url(self, url: str) -> dict:
        from src.web_intake.public_page import _public_ip, _resolve
        try:
            if not project_meta.web_url(url):
                raise ValueError
            host = urlsplit(url).hostname.encode("idna").decode("ascii").lower().rstrip(".")
            if (host == "localhost" or host.endswith((".localhost", ".local", ".lan", ".internal"))
                    or not re.fullmatch(r"[a-z0-9.:-]+", host) or ("." not in host and ":" not in host)):
                raise ValueError
            if ":" in host or re.fullmatch(r"[0-9.]+", host):
                if not _public_ip(host):
                    raise ValueError
            else:
                _resolve(host, time.monotonic() + 5)
            if webbrowser.open(url):
                return dict(ok=True, url=url)
        except Exception:
            pass
        return dict(ok=False, error="请检查公网 HTTP 或 HTTPS 链接及默认浏览器。")

    def _meta_load(self, key):
        return project_meta.load(self._meta_dir, key)

    def _meta_result(self, operation, *args):
        try:
            return dict(ok=True, meta=operation(self._meta_dir, *args))
        except (ValueError, TypeError, OSError, RuntimeError):
            return dict(ok=False, error="请检查项目标识、资料格式、长度和本地文件权限。")

    def get_project_meta(self, project_key: str) -> dict:
        return self._meta_result(project_meta.load, project_key)

    def add_project_source(self, payload: dict) -> dict:
        data = _obj(payload)
        kind, title, content = data.get("kind"), data.get("title", ""), data.get("content", "")
        try:
            if kind == "file" and not content:
                import webview
                paths = self._window.create_file_dialog(
                    webview.FileDialog.OPEN, file_types=("文本与文档 (*.md;*.txt)", "所有文件 (*.*)"))
                if not paths:
                    return dict(ok=True, cancelled=True)
                path = Path(paths[0])
                if not path.is_file():
                    raise ValueError
                with path.open("rb") as stream:
                    blob = stream.read(200 * 1024 + 1)
                if len(blob) > 200 * 1024 or b"\x00" in blob:
                    raise ValueError
                content = blob.decode("utf-8-sig")[:8000]
                title = title or path.name[:120]
            source, meta = project_meta.add_source(self._meta_dir, data.get("project_key"), kind,
                                                   title, content, data.get("url", ""))
            return dict(ok=True, source=source, meta=meta)
        except Exception:
            return dict(ok=False, error="请检查资料格式、条数和文件权限，文件限 200 KB UTF-8 文本。")

    def delete_project_source(self, project_key: str, source_id: str) -> dict:
        return self._meta_result(project_meta.delete_source, project_key, source_id)

    def set_audit_override(self, payload: dict) -> dict:
        data = _obj(payload)
        return self._meta_result(project_meta.set_override, data.get("project_key"), data.get("finding_key"),
                                 data.get("active"), data.get("board", ""), data.get("reason", ""),
                                 data.get("source_title", ""))

    def set_part_note(self, payload: dict) -> dict:
        data = _obj(payload)
        return self._meta_result(project_meta.set_part_note, data.get("project_key"), data.get("board_id"),
                                 data.get("refs"), data.get("note"), data.get("source_title", ""))

    def toggle_star(self, key: str) -> dict:
        try:
            with _LOCK:
                if isinstance(key, str) and key.startswith("next:"):
                    data = self._load_next(key)
                    data.update(star=not data["star"], updated_ts=time.time())
                    self._write(data, self._project_path(key))
                    return dict(ok=True, star=data["star"])
                if not isinstance(key, str) or not re.fullmatch("[a-fA-F0-9]{32}", key):
                    return dict(ok=False, error="项目标识无效。")
                key = key.lower()
                current = self.open_project(key)
                if not current["ok"]:
                    return current
                star = not current["project"]["star"]
                data = self._config()
                data.setdefault(self._star_key + ":overrides", {})[key] = star
                self._write(data)
                return dict(ok=True, star=star)
        except Exception:
            return dict(ok=False, error="收藏保存失败，请检查项目和配置目录。")

    def export_bom_csv(self, project_key: str, board_id: str = "", dest_path: str = "",
                       multiplier: int = 1) -> dict:
        if type(multiplier) is not int or not 1 <= multiplier <= 1000:
            return dict(ok=False, error="套数必须为 1 到 1000 的整数。")
        result = self._open(project_key, full=True)
        if not result["ok"]:
            return result
        detail = result["project"]
        ids = {b["id"] for b in detail["boards"]}
        if board_id and board_id not in ids:
            return dict(ok=False, error="未找到该板件。")
        rows = [r for r in detail["bom_preview"] if not board_id or r["id"].rsplit(":", 1)[0] == board_id]
        if not rows:
            return dict(ok=False, error="没有可导出的 BOM。")
        try:
            if not dest_path:
                if self._window is None:
                    return dict(ok=False, error="请提供 CSV 保存路径。")
                import webview
                selected = self._window.create_file_dialog(
                    webview.FileDialog.SAVE, save_filename="BOM.csv", file_types=("CSV (*.csv)",))
                if not selected:
                    return dict(ok=True, cancelled=True)
                dest_path = selected[0] if isinstance(selected, (tuple, list)) else selected
            path = Path(dest_path)
            if not path.suffix:
                path = path.with_suffix(".csv")
            if path.suffix.lower() != ".csv" or path.resolve() == self._db_path.resolve():
                return dict(ok=False, error="请选择 CSV 文件。")
            with path.open("x", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                header = ["板件", "位号", "器件型号", "封装", "数量", "立创编号", "状态", "备注"]
                if multiplier > 1:
                    header.insert(5, f"总采购量(×{multiplier}套)")
                writer.writerow(header)
                for row in rows:
                    values = [row["board"], ",".join(row["refs"]), row["name"], row["footprint"],
                              row["qty"], row["lcsc"], row["status"], row["note"]]
                    if multiplier > 1:
                        values.insert(5, row["qty"] * multiplier if type(row["qty"]) is int else "")
                    writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(
                        ("=", "+", "-", "@")) else v for v in values])
            return dict(ok=True, path=str(path))
        except FileExistsError:
            return dict(ok=False, error="文件已存在，请选择新文件名。")
        except Exception:
            return dict(ok=False, error="无法导出 CSV，请检查路径和权限。")

    def get_app_config(self) -> dict:
        try:
            data = self._config()
            return dict(ok=True, config=_settings(data))
        except OSError:
            return dict(ok=False, error="无法读取应用设置。")

    def save_app_config(self, patch: dict) -> dict:
        if not isinstance(patch, dict) or not all(_valid(k, v) for k, v in patch.items()):
            return dict(ok=False, error="应用设置包含未知字段或无效值。")
        try:
            with _LOCK:
                data = self._config()
                config = _settings(data)
                config.update(patch)
                data.update(config)
                self._write(data)
                return dict(ok=True, config=config)
        except (OSError, ValueError):
            return dict(ok=False, error="无法保存应用设置，请检查配置路径及权限。")
