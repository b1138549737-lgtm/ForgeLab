"""用户明确保存的本机补充资料，与项目证据分开存放。"""
import hashlib
import ipaddress
import json
import os
import re
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

_LOCK = threading.RLock()


def _text(value, limit, required=False):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError("字段为空或超长")
    return value


def _now():
    return datetime.now(timezone.utc).isoformat()


def _path(meta_dir, project_key):
    key = _text(project_key, 512, True)
    if re.search(r"[/\\\x00-\x1f]|\.\.", key):
        raise ValueError("项目标识无效")
    root = Path(meta_dir).absolute()
    path = root / (hashlib.sha256(key.encode()).hexdigest()[:16] + ".json")
    if root.is_symlink() or path.is_symlink() or path.resolve() != root.parent.resolve() / root.name / path.name:
        raise ValueError("无效的元数据路径")
    return path


def _empty():
    return dict(custom_sources=[], audit_overrides={}, part_notes={})


def _read(path):
    try:
        data = json.loads(path.read_text("utf8"))
    except FileNotFoundError:
        return _empty()
    if not isinstance(data, dict):
        raise ValueError
    for key, default in _empty().items():
        group = data.setdefault(key, default)
        if not isinstance(group, type(default)):
            raise ValueError
        fields = {"custom_sources": ("id", "kind", "title", "content", "url", "created_at"),
                  "audit_overrides": ("finding_key", "board", "reason", "source_title", "dismissed_at"),
                  "part_notes": ("note", "source_title", "updated_at")}[key]
        for row in group if isinstance(group, list) else group.values():
            if not isinstance(row, dict) or not all(isinstance(row.get(f), str) for f in fields):
                raise ValueError
    for key, row in data["audit_overrides"].items():
        if row["finding_key"] != key or not row["reason"].strip() or not row["dismissed_at"]:
            raise ValueError
    return data


def load(meta_dir, project_key):
    with _LOCK:
        path = _path(meta_dir, project_key)
        try:
            return _read(path)
        except (ValueError, OSError, RecursionError):
            return _empty()


def _update(meta_dir, key, change):
    with _LOCK:
        path = _path(meta_dir, key)
        data = _read(path)  # 损坏时禁止用空数据覆盖原文件。
        change(data)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf8", delete=False)
        try:
            with tmp:
                json.dump(data, tmp, ensure_ascii=False, allow_nan=False)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
        return data


def web_url(url):
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f\x7f]", url):
        return False
    try:
        u = urlsplit(url)
        if (u.scheme not in ("http", "https") or not u.hostname or u.username is not None
                or "%" in u.hostname or u.port == 0 or u.netloc.endswith(":")):
            return False
        if ":" in u.hostname:
            return ipaddress.ip_address(u.hostname).version == 6
        host = u.hostname.encode("idna").decode("ascii").removesuffix(".")
        return len(host) <= 253 and all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
                                        for label in host.split("."))
    except ValueError:
        return False


def add_source(meta_dir, project_key, kind, title="", content="", url=""):
    if kind not in ("note", "file", "link") or (url != "" and not web_url(url)):
        raise ValueError
    source = dict(id="note:" + uuid.uuid4().hex[:12], kind=kind, title=_text(title, 120),
                  content=_text(content, 8000), url=url, created_at=_now())

    def change(data):
        if len(data["custom_sources"]) >= 50:
            raise ValueError
        data["custom_sources"].append(source)

    return source, _update(meta_dir, project_key, change)


def delete_source(meta_dir, project_key, source_id):
    if not re.fullmatch("note:[0-9a-f]{12}", source_id):
        raise ValueError

    def change(data):
        data["custom_sources"] = [s for s in data["custom_sources"] if s["id"] != source_id]

    return _update(meta_dir, project_key, change)


def set_override(meta_dir, project_key, finding_key, active, board="", reason="", source_title=""):
    _text(finding_key, 2048, True)
    if type(active) is not bool:
        raise ValueError

    def change(data):
        overrides = data["audit_overrides"]
        if active:
            overrides[finding_key] = dict(finding_key=finding_key, board=_text(board, 256),
                                          reason=_text(reason, 300, True),
                                          source_title=_text(source_title, 120).strip() or "用户手动核实",
                                          dismissed_at=_now())
        else:
            overrides.pop(finding_key, None)

    return _update(meta_dir, project_key, change)


def set_part_note(meta_dir, project_key, board_id, refs, note, source_title=""):
    _text(board_id, 256, True)
    _text(note, 300)
    title = _text(source_title, 120).strip() or "用户手动备注"
    if not isinstance(refs, list) or not refs:
        raise ValueError
    keys = [board_id + ":" + _text(r, 120, True).strip().upper() for r in refs]
    if any(":" in r for r in refs):
        raise ValueError

    def change(data):
        notes = data["part_notes"]
        stamp = _now()
        for key in keys:
            if note.strip():
                notes[key] = dict(note=note, source_title=title, updated_at=stamp)
            else:
                notes.pop(key, None)

    return _update(meta_dir, project_key, change)
