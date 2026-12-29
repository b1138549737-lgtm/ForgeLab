"""Offline facilitator worksheet. No device, desktop, network, or user profile access."""
import argparse
import json
from pathlib import Path
from statistics import median


TASKS = {"package": "程序核对", "board": "切板重开", "missing": "缺少程序", "issue": "异常复查"}
COUNTERS = ("seconds", "misclicks", "backs", "requests", "hints")
MODES = {"human": "真人首次体验", "simulation": "模拟走查"}


def template(mode, build):
    return {
        "schema": 1, "mode": mode, "build": build,
        "tasks": {
            key: {"outcome": "pending", **dict.fromkeys(COUNTERS)}
            for key in TASKS
        },
    }


def validate(sheet):
    if (type(sheet) is not dict or sheet.keys() != {"schema", "mode", "build", "tasks"}
            or type(sheet["schema"]) is not int or sheet["schema"] != 1
            or type(sheet["mode"]) is not str or sheet["mode"] not in MODES
            or type(sheet["build"]) is not int or not 1 <= sheet["build"] <= 999999
            or type(sheet["tasks"]) is not dict or sheet["tasks"].keys() != TASKS.keys()):
        raise ValueError("请使用未增删字段的工作表和数字预览号")
    for key, row in sheet["tasks"].items():
        if type(row) is not dict or row.keys() != {"outcome", *COUNTERS}:
            raise ValueError(TASKS[key] + "字段不完整或含额外字段")
        result = row["outcome"]
        if result == "pending":
            if any(row[k] is not None for k in COUNTERS):
                raise ValueError(TASKS[key] + "未测项的计数必须留空")
            continue
        if result not in ("pass", "fail") or any(
                type(row[k]) is not int or row[k] < 0 for k in COUNTERS) or not row["seconds"]:
            raise ValueError(TASKS[key] + "需要 pass 或 fail、正整数秒数和非负整数计数")


def summarize(sheets):
    groups = {}
    for sheet in sheets:
        validate(sheet)
        groups.setdefault((sheet["mode"], sheet["build"]), []).append(sheet["tasks"])
    lines = ["仅统计观察者填报的桌面任务。不能证明硬件可用或真实写入成功。"]
    for (mode, build), sessions in sorted(groups.items()):
        lines.append(f"Preview {build} · {MODES[mode]} · {len(sessions)} 份记录")
        for key, title in TASKS.items():
            rows = [s[key] for s in sessions if s[key]["outcome"] != "pending"]
            n = len(rows)
            pending = len(sessions) - n
            if not n:
                lines.append(f"{title}　未测 {pending}")
                continue
            passed = [r for r in rows if r["outcome"] == "pass"]
            independent = sum(r["hints"] == r["requests"] == 0 for r in passed)
            seconds, misses, backs, requests, hints = (sum(r[k] for r in rows) for k in COUNTERS)
            middle = median(r["seconds"] for r in rows)
            lines.append(
                f"{title}　独立成功 {independent}/{n}（{independent/n:.0%}）"
                f"　有求助或提示后成功 {len(passed)-independent}　失败 {n-len(passed)}　未测 {pending}"
                f"　总耗时 {seconds} 秒　中位 {middle:g} 秒　误点 {misses}　返回 {backs}"
                f"　求助 {requests}　提示 {hints}"
            )
    return "\n".join(lines)


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("字段重复")
    return result


def read_all(paths):
    seen = set()
    for index, path in enumerate(paths, 1):
        try:
            stat = path.stat()
            identity = stat.st_dev, stat.st_ino
            if identity in seen:
                raise ValueError("文件重复")
            seen.add(identity)
            if not path.is_file() or stat.st_size > 16384:
                raise ValueError("仅支持小型工作表")
            sheet = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
            validate(sheet)
        except (ValueError, OSError, RecursionError) as exc:
            # Do not echo malformed content, paths or participant notes.
            raise ValueError(f"第 {index} 份工作表重复、不可读或格式错误，请对照空表检查") from exc
        yield sheet


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成空表或汇总本地桌面体验，绝不联网")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="新建一份匿名工作表")
    new.add_argument("mode", choices=MODES)
    new.add_argument("output", type=Path)
    new.add_argument("--build", type=int, required=True, help="实际受测预览号")
    commands.add_parser("report", help="分开统计真人与模拟").add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            sheet = template(args.mode, args.build)
            validate(sheet)
            if args.output.suffix.lower() != ".json":
                raise ValueError("新建文件请用 .json 后缀")
            with args.output.open("x", encoding="utf-8") as out:
                json.dump(sheet, out, indent=2)
                out.write("\n")
            print("已生成未填写的" + MODES[args.mode] + "工作表")
        else:
            print(summarize(read_all(args.paths)))
    except OSError:
        parser.error("无法新建工作表，请确认目录可写并使用未占用的文件名")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
