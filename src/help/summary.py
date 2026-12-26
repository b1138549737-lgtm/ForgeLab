"""Generate local help from a strict allowlist. No IO, clipboard, providers or files."""
import re
from collections import Counter

LIMIT = 8000
MARK = "[已隐藏]"
STATUSES = {
    "MATCH":"一致", "MISMATCH":"不一致", "UNKNOWN":"未知", "PORTABLE_CONSISTENT":"可移植记录自洽",
    "NOT_EVALUATED":"未判定", "SCOPED_MATCH":"限本次范围一致", "SIGNAL_CONFLICT":"引脚冲突",
    "FILE_MISMATCH":"文件不匹配", "real":"真实", "mixed":"混合或不完整", "simulated":"模拟",
    "found":"发现", "candidate":"候选", "attention":"待确认", "missing":"未发现",
    "READY":"已识别", "FOUND_UNVERIFIED":"发现但未验证", "NOT_FOUND":"未发现",
    "TIMEOUT":"超时", "INVALID_PATH":"路径无效", "ERROR":"检测异常",
}
TOOLS = {"esp-idf":"ESP-IDF", "python":"Python", "cmake":"CMake", "ninja":"Ninja", "keil":"Keil"}
ITEMS = frozenset(("工程选择", "固件候选", "源码入口", "物料清单", "说明材料", "随包程序 / 驱动", "发布与构建记录",
                   "原理图 / PCB 原工程", "升级 / OTA 候选", "外壳或 3D 模型", "主控固件 · Project.hex",
                   "主控源码 · Keil 工程", "语音固件 · CI-03T", "语音固件 · CI-03T OTA", "语音固件 · SU-03T1",
                   "语音固件 · SU-03T1 update", "结构外壳", "本地原理图 / PCB 原工程", "随包工具和驱动"))
PATTERNS = [
    # Discard pasted code/private key blocks including unterminated ones, not just the first line.
    r"(?is)~~~.*?(?:~~~|\Z)", r"(?is)\x60{3}.*?(?:\x60{3}|\Z)",
    r"(?is)-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)",
    r"(?im)\b(?:authorization\s*:\s*)?bearer\s+[^\s,;]+",
    r"""(?im)(?:api[_ -]?key|password|passwd|secret|token|authorization|cookie|密钥|密码|令牌)["']?\s*[:=：]\s*[^\r\n]+""",
    r"(?i)oc_sk_[a-z0-9_-]{8,}",
    r"(?i)\b(?:sk[-_]|gh[pousr]_|github_pat_|AKIA)[A-Za-z0-9._-]{8,}",
    r"""(?im)(?:[a-z]:[\\/]|\\\\[^\\\s]+\\|/(?:home|Users|private|mnt|tmp|var|root|etc|opt)/|~/)[^\r\n]*""",
    r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    r"(?i)https?://[^\s]+", r"(?<!\d)1[3-9]\d{9}(?!\d)",
]
FILTERS = tuple(re.compile(p) for p in PATTERNS)


def redact(value, secret=""):
    text = value if isinstance(value, str) else ""
    # The full content is filtered before length truncation; do not split a key at a boundary.
    if len(text) > 32000:
        raise ValueError("文字太长，请先删减到 8000 字以内。")
    if secret:
        text = text.replace(secret, MARK)
    for rule in FILTERS:
        text = rule.sub(MARK, text)
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text.replace("\r\n","\n").replace("\r","\n"))
    if len(text) > LIMIT:
        raise ValueError("文字太长，请先删减到 8000 字以内。")
    return text.strip()


def _map(v):
    return v if isinstance(v, dict) else {}


def _items(v):
    return v[:32] if isinstance(v, (list,tuple)) else ()


def _status(v):
    return STATUSES.get(v, "未知") if isinstance(v,str) else "未知"


def _gpio(v):
    return "GPIO"+str(v) if type(v) is int and 0 <= v <= 48 else "未确认"


def build_draft(context=None, target="author", symptom=""):
    c = _map(context)
    r, intake, env = map(_map, (c.get("report"), c.get("intake"), c.get("environment")))
    if target not in ("author", "ai"):
        raise ValueError("未知求助对象。")
    lines = ["【求助对象】"+("开源项目作者" if target == "author" else "网页 / API 助手"),
             "【我观察到的现象】"+(redact(symptom) or "（请补充，例如：屏幕上电后无显示；不要粘贴源代码或账号信息。）"),
             "【ForgeLab 本地证据】"]
    if r:
        lines.extend(["证据性质："+_status(r.get("evidence_kind"))+"；结论："+_status(r.get("overall")),
                      "文件指纹："+_status(_map(r.get("file_check")).get("status"))+"；构建记录："+_status(_map(r.get("build_evidence_check")).get("status"))])
        action = {
            "FILE_MISMATCH": "先重新获取作者同次发布的完整包，再核对文件。不要据原清单判断当前文件的引脚。",
            "SIGNAL_CONFLICT": "先向作者确认与图纸版号配套的完整发布包，换包后复查。",
        }.get(r.get("overall")) if isinstance(r.get("overall"), str) else None
        if r.get("overall") == "UNKNOWN":
            action = ("请作者补充同次构建的可移植记录，再检查引脚。" if
                      _map(r.get("file_check")).get("status") == "MATCH" and
                      _map(r.get("build_evidence_check")).get("status") == "UNKNOWN"
                      else "先按本地报告补齐缺失证据，不推断兼容性。")
        if action:
            lines.append("优先执行的本地建议（请保留顺序）"+action)
        for row in map(_map,_items(r.get("signal_checks"))):
            if row.get("signal") in ("SDA","SCL"):
                lines.append("{}：{}；图纸 {} / 清单 {}。".format(row["signal"],_status(row.get("status")),_gpio(row.get("diagram_gpio")),_gpio(row.get("firmware_gpio"))))
        lines.append("范围仅为已选应用文件及 SDA/SCL；不证明整板兼容或可烧录。")
    elif intake:
        counts=Counter(_status(_map(x).get("status")) for x in _items(intake.get("items")))
        lines.append("资料清点（按文件名分类，未证明配套）："+("、".join(f"{k} {v} 项" for k,v in counts.items()) or "尚无条目"))
        for x in map(_map,_items(intake.get("items"))):
            name=x.get("title")
            if isinstance(name,str) and name in ITEMS:
                lines.append(name+"："+_status(x.get("status")))
        if intake.get("requires_selection") is True:
            lines.append("多个工程待选择，尚未将资料归属到某一块板。")
    if env:
        for x in map(_map,_items(env.get("tools"))):
            name=x.get("id")
            if isinstance(name,str) and name in TOOLS:
                lines.append("本机 "+TOOLS[name]+"："+_status(x.get("status")))
    if not any((r,intake,env)):
        lines.append("未载入清点或核对报告。")
    lines.extend(["【仍需确认】实际板版、对应发布版本和运行现象需由人核实；缺少记录不是不兼容的证明。",
                  "【我想请教】"+("请指出配套的板版、固件发布包和可核实的依据。" if target=="author" else "请区分已知事实和推测，先给一个无需烧录的复核步骤；不要把猜测当结论。")])
    return "\n".join(lines)
