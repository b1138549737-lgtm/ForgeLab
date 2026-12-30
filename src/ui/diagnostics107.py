"""进程内诊断，仅保存固定事件的统计量。"""

from collections import Counter, deque
from dataclasses import dataclass, field
from pathlib import Path
import re
from threading import Lock


_EVENTS = {
    "desktop_page": "打开桌面页面",
    "workspace_open": "打开工作区",
    "workspace_save": "保存工作区",
    "frontend_load": "加载前端",
    "first_frame": "首页首次绘制估算",
    "previous_copy": "恢复上一版",
    "backup": "备份",
    "restore": "恢复",
}
_FAILURES = {
    "timeout": "超时",
    "concurrent": "并发冲突",
    "large": "超出大小限制",
    "stale": "数据已变化",
    "invalid": "输入无效",
    "io": "读写错误",
    "interrupted": "异常中断",
    "other": "其他失败",
}
_WINDOW = 128
_LOCK = Lock()


def _version(name: str, pattern: str) -> str:
    try:
        with (Path(__file__).resolve().parents[2] / name).open("rb") as stream:
            value = stream.read(32).strip().decode("ascii")
    except (OSError, UnicodeError):
        return "未知"
    return value if re.fullmatch(pattern, value) else "未知"


_VERSION = _version("VERSION", r"[0-9]{1,5}(?:\.[0-9]{1,5}){2}")
_PREVIEW = _version("PREVIEW", r"[0-9]{1,6}")


@dataclass
class _Stats:
    count: int = 0
    times: deque = field(default_factory=lambda: deque(maxlen=_WINDOW))
    failures: Counter = field(default_factory=Counter)


_stats = {event: _Stats() for event in _EVENTS}


def record(event: str, elapsed_ms: float = 0, failed: bool | str = False) -> bool:
    """记录耗时和失败分类。未知事件或无效耗时不会计入统计。"""
    if type(event) is not str or event not in _EVENTS:
        return False
    if type(elapsed_ms) not in (int, float) or not 0 <= elapsed_ms <= 86_400_000:
        return False
    category = None
    if type(failed) is str:
        if failed:
            category = failed if failed in _FAILURES else "other"
    elif failed is not False:
        category = "other"
    with _LOCK:
        stats = _stats[event]
        stats.count += 1
        stats.times.append(elapsed_ms)
        if category:
            stats.failures[category] += 1
    return True


def report(interrupted=None) -> str:
    """生成当前会话自上次清空以来的本地摘要。"""
    lines = [
        f"ForgeLab {_VERSION}（预览版 {_PREVIEW}）· 本地诊断",
        f"当前会话自上次清空起累计次数和失败类别，耗时取各项最近 {_WINDOW} 次。",
        "统计仅在内存中。加载前端计资源读取。首页从页面导航计至首次渲染后的两帧回调，不含程序启动耗时。",
        "仅保留本机窗口开关标记，不记录项目、路径或内容。",
        ("发现先前窗口未正常关闭。请核对最近进度，需要时在备份与恢复中另存上一版。"
         if interrupted is True else "未发现先前窗口异常中断的标记。"
         if interrupted is False else "异常中断检测不可用，本次不判断此前是否正常关闭。"),
    ]
    with _LOCK:
        for event, label in _EVENTS.items():
            stats = _stats[event]
            if not stats.count:
                lines.append(f"{label}：暂无记录")
                continue
            details = "、".join(
                f"{title} {stats.failures[key]} 次"
                for key, title in _FAILURES.items() if stats.failures[key]
            )
            lines.append(
                f"{label}：共 {stats.count} 次，失败 {sum(stats.failures.values())} 次"
                + (f"（{details}）" if details else "")
                + f"，平均 {sum(stats.times) / len(stats.times):.1f} 毫秒，"
                f"最长 {max(stats.times):.1f} 毫秒"
            )
    return "\n".join(lines)


def clear() -> None:
    """清空所有事件的计数、耗时和失败类别。"""
    with _LOCK:
        for event in _EVENTS:
            _stats[event] = _Stats()
