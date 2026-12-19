"""Read-only preview models. No cross-domain comparison or external execution."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from src.eda.diagram import analyze
from src.package.manifest import inspect, safe_file

MAX_METADATA = 262_144
MAX_BIN = 16_777_216


@dataclass(frozen=True)
class PackagePreview:
    snapshot: tuple
    result: dict


def _stamp(path, limit):
    if path.stat().st_size > limit:
        raise ValueError(f"预览不读取过大的文件：{path.name}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"文件读取超过预览上限：{path.name}")
    return hashlib.sha256(data).hexdigest(), data


def package_stamp(root):
    """Use bytes instead of name, time or size to detect in-place replacement."""
    root = Path(root).resolve()
    manifest = safe_file(root, "BuildManifest.json")
    m_stamp, m_bytes = _stamp(manifest, MAX_METADATA)
    try:
        m = json.loads(m_bytes)
        relative = m["artifact"]["relative_path"]
        binary = safe_file(root, relative)
    except (KeyError, ValueError, TypeError, OSError):
        binary = None
    # Missing/unresolvable evidence is handled by the independent package inspector.
    try:
        portable = safe_file(root, "portable-evidence.json")
    except (ValueError, OSError):
        portable = None
    return (
        m_stamp,
        _stamp(portable, MAX_METADATA)[0] if portable else None,
        _stamp(binary, MAX_BIN)[0] if binary else None,
    )


def package_preview(root):
    root = Path(root).resolve()
    try:
        before = package_stamp(root)
        result = inspect(root)
        after = package_stamp(root)
        if before != after:
            return PackagePreview((), {"error": "文件正在变化；请等待写入完成后重新检查。"})
        return PackagePreview(after, result)
    except (KeyError, ValueError, OSError, TypeError, RecursionError) as exc:
        return PackagePreview((), {"error": str(exc)})


def demo_packages(repo):
    directory = Path(repo) / "examples" / "firmware" / "releases"
    if not directory.is_dir():
        return []
    return sorted(
        p for p in directory.iterdir()
        if p.name.startswith(("A-", "B-")) and p.is_dir() and not p.is_symlink()
        and (p / "BuildManifest.json").is_file()
    )


def diagram_preview(repo, rev):
    if rev not in ("A", "B"):
        raise ValueError("只能选择内置 A/B 模拟样本。")
    directory = Path(repo) / "examples" / "eda"
    fixture = directory / "simulated"
    cap = json.loads((fixture / f"{rev}.capture.json").read_text(encoding="utf-8-sig"))
    mapping = json.loads((directory / "interface.json").read_text(encoding="utf-8-sig"))
    if cap.get("evidence_kind") != "simulated" or cap.get("netlist_path") != f"{rev}.net":
        raise ValueError("内置样本标记不正确。")
    return analyze((fixture / f"{rev}.net").read_bytes(), cap, mapping)
