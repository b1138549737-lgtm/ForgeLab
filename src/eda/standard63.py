"""Read a standard-edition PCB and its separate BOM. Geometry stays local."""
import hashlib
import json
import math
import re
from pathlib import Path

from .standard_local import parse


def _part_key(value):
    # Do not erase significant suffixes or infer a part from a display label.
    value = re.sub(r"\s+", "", value.upper())
    return re.sub(r"^ESP32[-_]?([CSH])(?=\d)", r"ESP32\1", value)


def combine(files, *, allow_single=False):
    from .bridge57 import link

    def number(value):
        value = float(value)
        if not math.isfinite(value) or abs(value) > 1_000_000:
            raise ValueError("PCB 坐标超出范围")
        return value

    try:
        single = allow_single and len(files)==1
        if not single and len(files) != 2:
            raise ValueError
        inputs = {Path(name).suffix.lower(): (name, raw) for name, raw in files}
        name, raw = inputs[".json"]
        table = None if single else next(inputs[x] for x in (".csv", ".xlsx", ".tsv") if x in inputs)
        groups = parse(name, raw)["lines"]
        rows = groups if single else parse(*table)["lines"]
        if sum(x["qty"] for x in groups) > 300:
            raise ValueError
        indexed = {ref: g for g in groups for ref in g["refs"].split(",")}
        parts, pads, layers, manufacturer = {}, {}, {}, {}
        count = 0
        for shape in json.loads(raw.decode("utf-8-sig"))["shape"]:
            if shape.startswith("TRACK~"):
                fields = shape.split("~")
                if fields[2] in ("1", "2", "3", "4"):
                    coords = [number(x) for x in fields[4].split()]
                    if len(coords) % 2 or len(coords) < 4:
                        raise ValueError
                    count += len(coords)
                    if count > 80000:
                        raise ValueError
                    path = "M" + " ".join(str(x if not i % 2 else -x) for i, x in enumerate(coords))
                    layers.setdefault(fields[2], []).append([abs(number(fields[1])), path])
            if not shape.startswith("LIB~"):
                continue
            header, *items = shape.split("#@$")
            fields = header.split("~")[3].split(chr(96))
            attrs = dict(zip(fields[::2], fields[1::2]))
            ref = next(v.split("~")[10].strip().upper() for v in items if v.startswith("TEXT~P~"))
            if ref not in indexed or ref in parts:
                raise ValueError
            manufacturer[ref] = (attrs.get("Manufacturer Part") or attrs.get("Manufacturer Part Number") or "").strip()
            points,pins = [],{}
            for s in items:
                if not s.startswith("PAD~"):
                    continue
                f = s.split("~")
                layer = int(f[6])
                if layer not in (1, 2, 11):
                    continue
                if f[8] in pins and pins[f[8]]!=f[7]:raise ValueError
                pins[f[8]]=f[7]
                points.append([f[8][:24], 12 if layer == 11 else layer, number(f[2]), -number(f[3]),
                               f[1], abs(number(f[4])), abs(number(f[5])), -number(f[11] or 0)])
                count += 10
                if count > 80000:
                    raise ValueError
            sides = {p[1] for p in points if p[1] != 12}
            parts[ref] = dict(pins=pins,layer=next(iter(sides)) if len(sides) == 1 else 0,
                              xy=points[0][2:4] if points else [])
            if points:
                pads[ref] = points
        if not parts.keys() & {r for row in rows for r in row["refs"].split(",")}:
            raise ValueError
        result = link(dict(pcb="标准版 PCB · 仅焊盘层", parts=parts),
                      [dict(name=r["name"], model=r["model"], package=r["detail"], status=r["status"],
                            ref=r["refs"], qty=r["qty"]) for r in rows])
        if not single:
            from .parts101 import identity
            for group in result["groups61"]:
                bom = group["model101"]
                conflicts, missing = [], []
                for ref in group["refs"]:
                    pcb = identity(manufacturer.get(ref))["model101"]
                    if not pcb or not bom:
                        missing.append(ref)
                    elif _part_key(pcb) != _part_key(bom):
                        conflicts.append(f"{ref} 板图 {pcb[:64]} / BOM {bom[:64]}")
                if missing:
                    result["issues"].append("缺少一方型号，未交叉核实 · " + ",".join(missing))
                if conflicts:
                    reason = "型号不一致，请换回同版资料 · " + "；".join(conflicts)
                    group.update(valid=False, hold101=True, conflict102=reason, reason101=reason)
                    result["issues"].insert(0, reason)
            result["text"] = "\n".join([result["head"], *result["issues"], *result["lines"]])
            if len(result["text"]) > 50000:
                raise ValueError
        flat = [p for group in pads.values() for p in group]
        x, y = [p[2] for p in flat], [p[3] for p in flat]
        border = f"M{min(x)-10} {min(y)-10}H{max(x)+10}V{max(y)+10}H{min(x)-10}Z"
    except (ValueError, StopIteration, TypeError, IndexError, KeyError, AttributeError) as exc:
        raise ValueError("请同时选择同版标准版 PCB JSON 与独立 BOM，核对位号、数量和文件格式。") from exc
    result["view59"] = dict(border=border, layers=layers, pads=pads, outlineWarning="焊盘范围示意，缺少真实板框",
                            warning="虚拟范围框，仅显示部分走线及焊盘。焊盘层不代表发光方向，无原理图，不能用于制板。")
    result["fingerprint57"] = hashlib.sha256(raw + (b'' if single else table[1])).hexdigest()
    from .rails74 import classify
    nets={}
    for ref,d in parts.items():
        for n,side,u,v,*_ in pads.get(ref,[]):
            name=d['pins'].get(n)
            if name:nets.setdefault(name,dict(ends=[]))['ends'].append([ref,n,side,u,v])
    models={r:dict(d,sch={'model':indexed[r]['name']}) for r,d in parts.items()}
    rails=classify(models,nets)
    if rails:result['view59']['routes72']=dict(nets={},boost=[],rails74=rails)
    if single:
        result['inferred103'] = True
        for group in result["groups61"]:
            group.update(valid=False, hold101=True, reason101="仅板图推算，缺独立 BOM，先核对装配要求")
        result['head']=f'标准版 PCB · {len(parts)} 个位号，物料取自板图，缺独立 BOM 与原理图'
        result['text']=result['head']+'\n'+result['text'].partition('\n')[2]
        result['issues'].insert(0,'仅 PCB 提取，不证明实际装配或采购数量。')
    return result
