"""离线板图检查。网络是设计连接，测点读数由用户录入，不代表设备采集。"""
import hashlib
import json
import math
import re
from collections import Counter, defaultdict


def _voltage(net):
    if net.upper() in ("VUSB", "VBUS", "+5V_VBUS", "5V_VBUS"):
        return 5.0
    match = re.fullmatch(r"\+?(\d{1,2}(?:\.\d+)?)V(\d*)", net, re.I)
    if match:
        value = float(match[1] + ("." + match[2] if match[2] else ""))
        if 0 < value <= 60:
            return value


def _pair(nets, name):
    options = []
    ends = nets[name]["ends"]
    for red in ends:
        ref, pin, side, x, y = red
        if not re.fullmatch(r"(C|P|J|TP|CN|U|D)\d+", ref) or side not in (1, 2, 12):
            continue
        for ground in ("GND", "PGND", "AGND", "0"):
            for black in nets.get(ground, {}).get("ends", []):
                if black[0] != ref or black[2] != side or black[1] == pin:
                    continue
                gap = math.dist((x, y), black[3:]) * .254
                if .65 <= gap < 30:
                    options.append(dict(red=red, black=black, gap=round(gap, 3), face=2 if side == 2 else 1))
    return max(options, key=lambda p: (bool(re.fullmatch(r"C\d+", p["red"][0])), p["gap"]), default=None)


def _bounds(v):
    return (3.0, 3.6) if v == 3.3 else (round(v*.9, 8), round(v*1.1, 8))


def _automatic(nets, models):
    candidates = {}
    for name in nets:
        label = name.upper()
        v = _voltage(label)
        if label == "VCC" and any(_voltage(n) == 10 for n in nets):
            v = 3.3
        if not v or not (pair := _pair(nets, name)):
            continue
        low, high = _bounds(v)
        candidates[name] = dict(net=name, nominal=v, expected_min=low, expected_max=high,
                                red=pair["red"], black=pair["black"], gap_mm=pair["gap"], face=pair["face"],
                                hint="网名推断的参考范围，先核对额定电压和地参考。")
    def refs(name):
        return {end[0] for end in nets[name]["ends"]}

    plans = []
    def append(names, kind, ic):
        points = [dict(candidates[n], id="out" if i else "in", label=f"测点 {i+1} · {n}")
                  for i, n in enumerate(names)]
        label = " → ".join(names)
        plans.append(dict(id=f"rail-{len(plans)}", title=f"{models.get(ic, ic)} {label}".strip(),
                          kind=kind, ic=ic, points=points,
                          related_refs=sorted({p["red"][0] for p in points} | ({ic} if ic else set())),
                          output_refs=sorted(r for r in refs(names[-1]) if r != ic and
                                             re.match(r"(FPC|J|CN|CON|P|U)\d", r))))
    for vin, vout in ((5, 3.3), (3.3, 10)):
        first = next((n for n in sorted(candidates, key=lambda n: (n not in ("+5V", "5V", "VCC"), n))
                      if candidates[n]["nominal"] == vin), None)
        last = next((n for n in candidates if _voltage(n) == vout), None)
        if first and last:
            common = sorted(refs(first) & refs(last))
            regulator = next((r for r in common if "1117" in models.get(r, "")), "")
            ic = regulator or next((r for r in common if re.fullmatch(r"U\d+", r)), "")
            append([first, last], "boost" if vin < vout else "ldo", ic)
    if not plans:
        for n in candidates:
            append([n], "generic", "")
    return plans


def _plan(row, nets, index):
    kinds = {"升压": "boost", "降压": "buck", "线性稳压": "ldo"}
    kind = kinds.get(row.get("kind"), row.get("kind", "generic"))
    if kind not in kinds.values():
        kind = "generic"
    pairs = row.get("points", [])
    if len(pairs) != 2 or not all(pairs):
        return
    points = []
    for i, pair in enumerate(pairs):
        red, black = pair["red"], pair["black"]
        names = [k for k, n in nets.items() if red in n["ends"]]
        if len(names) != 1 or not any(black in nets.get(g, {}).get("ends", []) for g in ("GND", "0", "PGND", "AGND")):
            return
        net = names[0]
        nominal = _voltage(net) or (row.get("target") if i else None)
        if not i and net == "VCC" and kind == "boost" and row.get("target") == 10:
            nominal = 3.3  # meter73 的离线练习条件，并非从 VCC 推断的实板额定值
        if not nominal or not 0 < nominal <= 60:
            return
        low, high = (3, 3.6) if nominal == 3.3 else (round(nominal*.9, 5), round(nominal*1.1, 5))
        label = "输出电压" if i else "输入供电"
        points.append(dict(id="out" if i else "in", label=f"测点 {i+1} · {label} {net}", net=net,
                           expected_min=low, expected_max=high, nominal=nominal, red=red, black=black,
                           gap_mm=pair["gap"], face=pair["face"], hint="离线练习参考，黑表笔为地参考，红表笔为目标端，直流电压档。"))
    out = points[1]["net"]
    outputs = list(dict.fromkeys(e[0] for e in nets[out]["ends"] if re.fullmatch(r"(FPC|J|P|CN|CON)\d+", e[0])))
    refs = list(dict.fromkeys([row["ic"], *row["refs"], points[1]["red"][0]]))
    title = {"boost": "升压", "buck": "降压", "ldo": "线性稳压"}.get(kind, "供电")
    return dict(id=f"rail-{index}", title=f"{title}电路 · {row['ic']} ({out})", kind=kind,
                ic=row["ic"], related_refs=refs, output_refs=outputs, points=points)


def topology(routes, models=None):
    if not isinstance(routes, dict) or not routes.get("nets"):
        return {}
    try:
        nets = {}
        for name, raw in routes["nets"].items():
            if not isinstance(name, str) or not 0 < len(name) <= 64:
                continue
            net = dict(name=name)
            for key, size in (("ends", 5), ("lines", 5), ("vias", 2)):
                net[key] = [list(v) for v in raw.get(key, []) if len(v) == size and
                            all(type(x) in (float, int) and math.isfinite(x)
                                for x in (v[2:] if key == "ends" else v))]
            nets[name] = net
        rows = list(routes.get("rails74", []))
        stages = routes.get("boost", [])
        if not rows and not stages and models:
            # 旧快照只保存端点。用原识别器复核型号、开关节点、整流和反馈网络。
            from src.eda.routes72 import boost
            parts = {}
            for name, net in nets.items():
                for ref, pin, *_ in net["ends"]:
                    part = parts.setdefault(ref, dict(pins={}, sch=dict(model=models.get(ref, ""))))
                    if part["pins"].setdefault(str(pin), name) != name:
                        part["conflicts"] = True
            stages = boost(parts, nets)
        for stage in stages:
            if stage["vin"] == "VCC" and stage["out"] == "+10V":
                rows.append(dict(ic=stage["ic"], kind="boost", target=10, refs=[stage["ind"], stage["diode"]],
                                 points=[_pair(nets, n) for n in ("VCC", "+10V")]))
        rails = []
        for row in rows:
            plan = _plan(row, nets, len(rails))
            if plan:
                rails.append(plan)
        if not rails:
            rails = _automatic(nets, models or {})
        priority = {p["net"] for r in rails for p in r["points"]}
        def rank(name):
            if name in priority or name in ("GND", "PGND", "AGND", "0"):
                return 0
            if name.upper() in ("VCC", "VIN", "VDD", "VSYS", "VUSB", "VBUS"):
                return 0
            return 1 if re.search(r"MOSI|MISO|SDA|SCL|SCK|CLK|RST|TX|RX|\dV", name, re.I) else 2
        return dict(nets={n: nets[n] for n in sorted(nets, key=rank)[:80]}, rails=rails)
    except (KeyError, ValueError, TypeError, IndexError, AttributeError, OverflowError):
        return {}


def _reading(value):
    if value is None or isinstance(value, str) and not value.strip():
        return None
    if type(value) in (int, float) and math.isfinite(value):
        return float(value)
    if isinstance(value, str):
        match = re.fullmatch(r"([+-]?(?:[0-9]{1,6}(?:\.[0-9]{1,8})?|\.[0-9]{1,8}))\s*(mV|V|伏|毫伏)?",
                             value.strip(), re.I)
        if match:
            return float(match[1]) / (1000 if (match[2] or "").lower() in ("mv", "毫伏") else 1)
    raise ValueError


def meter(geometry, payload, demo):
    manual = payload.get("manual")
    if manual is not None:
        expected = _reading(manual["expected_v"])
        if not expected or not 0 < expected <= 60:
            return dict(ok=False, error="预期电压必须大于 0 且不超过 60 V。")
        ref, label = manual["ref"].strip(), manual["net_label"].strip()
        if not ref or not label:
            raise ValueError
        low, high = _bounds(expected)
        point = dict(id="manual", label=label, net=label, nominal=expected, expected_min=low,
                     expected_max=high, hint="手动测点，请自行确认地参考。")
        return _single(point, ref, _reading(manual.get("reading")), demo)
    rails = geometry.get("rails", [])
    rail = next((r for r in rails if not payload.get("rail_id") or r["id"] == payload["rail_id"]), None)
    if not rail or len(rail["points"]) not in (1, 2):
        return dict(ok=False, error="未找到可用测点，请使用手动模式。")
    points = rail["points"]
    raw = payload.get("readings", [])
    if not isinstance(raw, list) or len(raw) > len(points):
        raise ValueError
    if len(points) == 1:
        return _single(points[0], points[0]["red"][0], _reading(raw[0] if raw else None), demo)
    values = [_reading(v) for v in raw] + [None] * (2-len(raw))
    source = "离线模拟" if demo else "用户录入，未连接仪表，范围仅为离线参考"
    def result(status, title, detail, refs, index):
        summary = f"{source}。{detail}"
        readings = "、".join("未填" if v is None else f"{v:g} V" for v in values)
        prompt = f"{summary} {rail['ic']} 输入、输出分别为 {readings}，{title}。请结合 {'、'.join(refs)} 给出下一步排查建议。"
        return dict(ok=True, verdict=dict(status=status, title=title, summary=summary, suspect_refs=refs,
                    next_step_index=index, active_point=points[index], readings_v=values, ai_prompt=prompt))

    for i, value in enumerate(values):
        if value is not None and not 0 <= value <= 60:
            return result("out_of_range", "读数超出范围", "停止判定，请检查极性、档位、单位与地参考。", [], i)
    for i, (p, value) in enumerate(zip(points, values)):
        low, high = p["expected_min"], p["expected_max"]
        if not 0 <= low <= high or not math.isfinite(high):
            raise ValueError
        if value is None:
            return result("need_input", "输入供电正常，请测量输出级" if i else "请先输入第一级供电电压",
                          f"请核对 {p['net']} 的参考范围 {low}～{high} V，录入读数。", [p["red"][0]], i)
        if not i and (value < .2 or not low <= value <= high):
            return result("fault_input", "输入供电异常", "先检查上游电源、开关和地参考，暂不判断后级。",
                          list(filter(None, [p["red"][0], rail["ic"]])), 0)
        if i and not low <= value <= high:
            if value < low and value < (p.get("nominal") or 5)*.5:
                return result("fault_stage", "输入正常，但输出未明显升高" if rail["kind"] == "boost" else "输出明显偏低",
                              "断电后复查使能脚、电感、二极管装配与负载短路，不能据此判定芯片损坏。", rail["related_refs"], 1)
            return result("fault_stage", "输出电压偏离预期范围", "断电后复核反馈分压、负载和测点。", rail["related_refs"], 1)
    return result("ok", "两级供电测点接近预期", "两处供电大概率正常，下一步检查排线接触、复位与固件初始化。",
                  rail["output_refs"], 1)


def _single(point, ref, reading, demo):
    low, high = point["expected_min"], point["expected_max"]
    if reading is None:
        status, title = "need_input", "请输入测点电压"
    elif not 0 <= reading <= 60:
        status, title = "out_of_range", "检查极性、档位和单位"
    elif low <= reading <= high:
        status, title = "ok", "该测点接近预期，其他电源轨仍需独立核对"
    else:
        status, title = "fault_stage", "测点电压偏离预期，复核供电、地参考及负载"
    source = "离线模拟" if demo else "用户录入，未连接仪表"
    value = "未填" if reading is None else f"{reading:g} V"
    summary = f"{source}。{ref} {point['net']} 参考 {low:g}～{high:g} V，读数 {value}。"
    return dict(ok=True, verdict=dict(status=status, title=title, summary=summary, suspect_refs=[ref],
                next_step_index=0, active_point=point, readings_v=[reading],
                ai_prompt=summary + title + "。请给出下一步排查建议。"))


def _fine(pads, scale):
    if len({p.get("pin", i) for i, p in enumerate(pads)}) < 8:
        return False
    for i, pad in enumerate(pads):
        for other in pads[:i]:
            if pad.get("layer") != other.get("layer"):
                continue
            gap = math.hypot(pad["x"]-other["x"], pad["y"]-other["y"]) * scale
            if 0 < gap < .55:
                return True
    return False


def audit(project, bid, name, geometry, demo, overrides=None):
    findings, optional = [], []
    seen = Counter()
    variants = defaultdict(dict)

    occurrences = Counter()
    overrides = overrides or {}

    def add(level, category, title, detail, refs=()):
        refs = sorted(set(refs))
        # 证据内容变化时重新提醒，同一板上的重复条目可独立核销。
        identity = json.dumps([bid, level, category, title, detail, refs], ensure_ascii=False)
        digest = hashlib.sha256(identity.encode()).hexdigest()[:24]
        occurrences[digest] += 1
        key = f"{category}:{digest}:{occurrences[digest]}"
        finding = dict(id=f"finding-{len(findings)}", severity=level, category=category,
                       title=title, detail=detail, refs=refs, board=name,
                       finding_key=key, dismissed=False)
        ov = overrides.get(key)
        if ov:
            finding.update(dismissed=True, dismiss_reason=ov["reason"],
                           dismiss_source=ov["source_title"], dismissed_at=ov["dismissed_at"])
        findings.append(finding)

    names = {b["id"]: b["name"] for b in project.get("boards", [])}
    for row in project.get("bom_preview", project.get("bom", [])):
        tag = row.get("board_id") or row.get("id", "").rsplit(":", 1)[0]
        board = names.get(tag, row.get("board") or name)
        board = names.get(board, board)
        refs = [ref.strip().upper() for ref in row["refs"] if ref.strip()]
        signature = tuple((row.get(k) or "").strip().casefold() for k in ("name", "footprint", "lcsc"))
        for ref in refs:
            variants[ref].setdefault(board, set()).add(signature)
        if board != name:
            continue
        seen.update(refs)
        if row.get("qty") != len(set(refs)):
            add("error", "bom", "数量与唯一位号数不一致", f"表列 {row.get('qty')}，唯一位号 {len(set(refs))}。", refs)
        if row.get("optional") or row.get("status") in ("optional", "DNP") or re.search(r"\bDNP\b|选装|不贴", row.get("note") or "", re.I):
            optional.append(refs)
        elif not all(signature[1:]):
            buy = [r for r in refs if not re.match(r"^(TP|H|MH|FID|HOLE|PAD|JP|SJ)", r)]
            if buy or not refs:
                add("warn", "bom", "必装项缺少立创料号或封装", "采购前核对型号、封装和料号。", buy)
    for ref, count in seen.items():
        if count > 1:
            add("error", "bom", "同板重复位号", f"{ref} 出现 {count} 次。", [ref])
    basic = []
    for ref, groups in variants.items():
        if len(groups) > 1 and len(set.union(*groups.values())) > 1:
            if re.match(r"^(R|C|L|FB|D|LED|RN)\d", ref):
                basic.append(ref)
            else:
                add("warn", "cross_board", "跨板核心件同名异料", f"{ref} 在 {'、'.join(groups)} 用料不同，请核对引脚和封装。", [ref])
    if basic:
        add("info", "cross_board", "多板独立编号提醒", "以下阻容/基础器件在多块子板各自独立编号且参数不同，属正常现象，备料与焊接时按板分袋即可。", basic)
    if optional:
        add("info", "bom", "选装 / DNP 项", f"{len(optional)} 组，采购前核对装配版本。", [r for group in optional for r in group])
    pads = geometry.get("pads", {})
    mounted = {r.upper() for r, group in pads.items() if group}
    pcb = mounted | {p["ref"].upper() for p in geometry.get("components", [])}
    if not pcb and not seen:
        return dict(ok=False, error="当前板缺少 BOM 位号及板图器件，无法评分。")
    if pcb - seen.keys():
        add("warn", "geometry", "PCB 孤立位号", "板图有器件，BOM 未列出。", pcb - seen.keys())
    if seen.keys() - mounted:
        add("warn", "geometry", "BOM 位号未找到焊盘", "请补充板图或核对位号，缺少数据不能证明板上缺件。", seen.keys() - mounted)
    for ref, group in pads.items():
        if _fine(group, .254):
            add("info", "dfm", "细间距焊盘", "中心距小于 0.55 mm，注意对位并检查连锡。", [ref])
    if (geometry.get("warning") or "").strip() not in ("", "已读取 PCB 与 BOM，原理图连接须另行核对。"):
        add("warn", "geometry", "板图或板框提示", geometry["warning"])
    if geometry.get("rails"):
        add("info", "power", "可打开虚拟万用表", "已有电源轨测点，可分级录入读数排查。")
    counts = {k: sum(f["severity"] == k and not f["dismissed"] for f in findings)
              for k in ("error", "warn", "info")}
    counts["dismissed"] = sum(f["dismissed"] for f in findings)
    score = max(10, 100-15*counts["error"]-5*counts["warn"])
    summary = f"{name} 离线检查发现 {counts['error']} 项错误、{counts['warn']} 项提醒，未验证实板。"
    if counts["dismissed"]:
        summary += f"已按资料核实 {counts['dismissed']} 项。"
    return dict(ok=True, audit=dict(score=score, summary=summary, counts=counts, findings=findings))


def diagnose(api, payload, *, multimeter):
    try:
        key = payload.get("project_key") or ""
        demo = not (key.startswith("next:") or re.fullmatch("[0-9a-fA-F]{32}", key))
        if multimeter and payload.get("manual") is not None:
            return meter({}, payload, demo)
        project = payload["demo_project"] if demo else api._open(key, full=True)["project"]
        names = {b["id"]: b["name"] for b in project.get("boards", [])}
        geometries = project.get("board_geometries", {})
        bid = payload.get("board_id") or next(iter(names or geometries))
        if bid not in (names or geometries):
            raise ValueError
        geo = geometries.get(bid, {})
        if multimeter:
            return meter(geo, payload, demo)
        overrides = api._meta_load(key)["audit_overrides"] if key else {}
        return audit(project, bid, names.get(bid, bid), geo, demo, overrides)
    except (AttributeError, KeyError, IndexError, OverflowError, StopIteration, TypeError, ValueError):
        return dict(ok=False, error="请检查项目、板件和测点数据，读数仅支持 V 或 mV。")
