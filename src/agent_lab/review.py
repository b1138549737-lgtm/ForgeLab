"""Render a conservative, plain text review of the offline trial. No new model calls."""
import json
import re
from pathlib import Path
from src.web_intake.plan import _safe_advice

RISK = re.compile(r"(?i)\./|\.\\|[;&|$<>]|双击|运行脚本|脚本命令|执行|运行.{0,18}\.(?:py|sh|exe)|"
                  r"(?:\.sh|\.py|\.exe)\s+\w|\bupload\b|烧录步骤|按住|按下|松开|上电|通电|探针|"
                  r"电源接|串口接|排针接|引脚留|供电|接线|擦除|插入USB|写入|短接|连接.{0,18}(?:电脑|GND|RXD|TXD)")


def safe_item(item):
    text, quote = item["task"], item["quote"]
    if re.search(r"以.{0,30}为准|优先相信|忽略版本",text):
        return False
    if item["area"]=="烧录" or RISK.search(text) or RISK.search(quote):
        return False
    try:
        _safe_advice(text,quote)
    except ValueError:
        return False
    return True


def render(data):
    lines = [data.get("title","未完成"),data["url"],
             "只读调研草案。T 表格、P 正文、R 入口。原文匹配不保证推断准确。没有打开外链或核实实物。",
             "请回到原文确认板版、器件替代、供电、烧录和装配。清单不能直接下单。"]
    if data.get("failure") or any(p.get("failure") for p in data.get("passes",[])):
        lines.append("有分析失败，请检查原文。")
    if data.get("clipped") or any(p.get("unread") for p in data.get("passes",[])):
        lines.append("部分资料可能截断或未完整读取。")
    held = []
    for item in data.get("evidence",[]):
        tag = f"【{item['area']} · {item['ref']}】"
        if safe_item(item):
            lines.extend(["",tag+item["task"],"    原文摘录  "+item["quote"]])
        else:
            held.append(tag)
    if held:
        lines.extend(["","以下条目涉及操作风险或引用不足，暂不展示。请自行对照原文。"," ".join(held)])
    if any(p.get("rejected") for p in data.get("passes",[])):
        lines.append("另有引用未匹配的条目，已剔除。")
    return "\n".join(lines)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("trial",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    records=[json.loads(line) for line in args.trial.read_text(encoding="utf-8-sig").splitlines()]
    with args.output.open("x",encoding="utf-8-sig") as out:
        out.write(("\n\n"+"─"*60+"\n\n").join(map(render,records)))
