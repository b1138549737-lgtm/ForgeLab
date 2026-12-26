"""Read-only 8 x 8 placement index derived from an existing local board export.

The CAD top view is +X right, +Y up, matching pcb_view.html. No board selection
or programming is performed here. Component numbers are never a sort key.
"""
import math
import re
from collections import Counter
from hashlib import sha256
from itertools import chain
from statistics import median
from urllib.parse import urlsplit


class Unavailable(ValueError):
    pass


def _number(n):
    return type(n) in (int, float) and abs(n) < 1_000_000 and math.isfinite(n)


def _levels(coords):
    """Eight strips of eight lamps. Reject outliers, collisions or uneven pitch."""
    seq = sorted(coords)
    groups = [seq[i:i + 8] for i in range(0, 64, 8)]
    centers = [median(g) for g in groups]
    gaps = [b - a for a, b in zip(centers, centers[1:])]
    pitch = median(gaps)
    if (pitch <= 0.1 or any(abs(g - pitch) > 0.08 * pitch for g in gaps)
            or any(max(g) - min(g) > 0.06 * pitch for g in groups)):
        raise Unavailable("灯珠间距或行列分布不规则，无法按 8×8 对应。请核对灯板版本。")
    return centers, pitch


def _nets(point, model):
    ref = point["ref"]
    board_nets = model.get("netEvidence")
    per_pad = point.get("netNames")
    if not isinstance(board_nets, dict) or not isinstance(per_pad, dict):
        return {}
    record = board_nets.get(ref)
    if not isinstance(record, dict):
        return {}
    return {str(pin): name.strip() for pin, name in per_pad.items()
            if isinstance(name, str) and 0 < len(name.strip()) <= 80
            and not re.search(r"[\r\n\x00-\x1f]", name) and name == record.get(pin)
            and name.strip().lower() not in ("nc", "n/c", "none", "null", "no net", "no_net")}


def build_index(model, tag):
    points = model.get("points") if isinstance(model, dict) else None
    if not isinstance(points, list) or len(points) > 4096:
        raise Unavailable("缺少可读取的灯板坐标，请在第 2 步补同版灯板 PCB。")
    lamps = [q for q in points if isinstance(q,dict) and isinstance(q.get("ref"),str)
             and re.fullmatch(r"LED[0-9]{1,5}", q["ref"], re.I)]
    if len(lamps) != 64 or len({x["ref"].upper() for x in lamps}) != 64:
        raise Unavailable("没有读到 64 个唯一灯珠位号，请核对当前板是否为共用灯板。")
    raw = []
    for item in lamps:
        pads = item.get("pads")
        if (item.get("side") != "T" or not isinstance(pads, list) or len(pads) != 4
                or item.get("missingBom") or not all(_number(item.get(k)) for k in ("x", "y"))):
            raise Unavailable("灯珠板面、坐标、四个焊盘或用料信息缺失，先核对原板图。")
        nets = _nets(item, model)
        parsed = []
        for pad in pads:
            if (not isinstance(pad, (list,tuple)) or len(pad)<8 or pad[1]!=1
                    or not re.fullmatch(r"[1-4]",str(pad[0])) or pad[4]!="RECT"
                    or not all(_number(pad[i]) for i in (2,3,5,6,7))
                    or min(pad[5],pad[6])<=0):
                raise Unavailable("灯珠焊盘与支持的四脚顶面封装不一致，暂不对应实物。")
            pin = str(pad[0])
            parsed.append([pin, *pad[2:4], *pad[5:8], nets.get(pin,"")])
        if len({p[0] for p in parsed}) != 4 or len({(p[1],p[2]) for p in parsed}) != 4:
            raise Unavailable("灯珠焊盘编号或位置重复。")
        cx,cy = (sum(p[i] for p in parsed)/4 for i in (1,2))
        raw.append(dict(ref=item["ref"],x=cx,y=cy,pads=parsed))
    xs,px = _levels(x['x'] for x in raw)
    ys,py = _levels(x['y'] for x in raw)
    grid = [None]*64
    # Check the independent placement order against the pad centers as well.
    fact_x, _ = _levels(x["x"] for x in lamps)
    fact_y, _ = _levels(x["y"] for x in lamps)
    def nearest(axis, value):
        return min(range(8),key=lambda i:abs(axis[i]-value))
    for point, led in zip(lamps,raw):
        col = nearest(xs,led["x"])
        row = 7-nearest(ys,led["y"])
        idx = row*8+col
        if (grid[idx] is not None or col!=nearest(fact_x,point["x"]) or row!=7-nearest(fact_y,point["y"])
                or any(abs(p[1]-led["x"])+p[3]/2>px*.51 or abs(p[2]-led["y"])+p[4]/2>py*.51 for p in led["pads"])):
            raise Unavailable("坐标与焊盘排列冲突，无法唯一核对每个位置。")
        grid[idx]=led
    counts=Counter(p[6] for p in chain.from_iterable(x['pads'] for x in grid) if p[6])
    # A net used by more than two LED pins cannot prove a distinctive pairwise link.
    for led in grid:
        for p in led['pads']:
            p.append(counts.get(p[6],0))
    identity=sha256(str((tag,grid)).encode("utf-8")).hexdigest()[:24]
    return dict(tag=tag,layout=identity,leds=grid,dx=px,dy=py)


def lookup(bridge, number, tag):
    from src.providers.companion44 import MATRIX_PATH
    state=bridge.state
    export=getattr(bridge,"_active_export",None)
    unavailable={"error":"本步需要同一条记录里的灯板工程。先去第 2 步核对 PCB。"}
    if (type(number) is not int or not export or not isinstance(tag,str)
            or not re.fullmatch(r"B\d{2,3}",tag) or state.get("id")!=number or state.get("busy")
            or urlsplit(state.get("url","")).path.rstrip("/")!=MATRIX_PATH
            or not isinstance(state.get("kit40"),dict)
            or not any(isinstance(b,dict) and b.get("tag")==tag for b in state["kit40"].get("boards",[]))
            or tag not in export[1]):
        return unavailable
    try:
        row=export[1][tag]
        result=build_index(row[3],tag)
    except Unavailable as e:
        return {"error":str(e)}
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        return unavailable
    if bridge.state is not state or bridge.state.get("id")!=number or state.get("busy") or bridge._active_export is not export:
        return unavailable
    return result
