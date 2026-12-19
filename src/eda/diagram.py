"""ForgeLab F02: interpret a strict single-sheet subset of Protel2 (no firmware input)."""
import argparse
import hashlib
import json
from pathlib import Path
import re

SIGNALS = ("SDA", "SCL")


def digest(b):
    return hashlib.sha256(b).hexdigest()


def parse_nets(text):
    """Skip component blocks; reject unrecognized structure, duplicates and truncation."""
    nets = {}
    mode = None
    rows = []
    for n, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        if mode is None:
            if s not in ("[", "("):
                raise ValueError(f"UNSUPPORTED_PROTEL2_LINE:{n}")
            mode, rows = s, []
        elif s == ("]" if mode == "[" else ")"):
            if mode == "(":
                if len(rows) < 2 or rows[0] in nets:
                    raise ValueError("INVALID_OR_DUPLICATE_NET")
                ports = []
                for refpin in rows[1:]:
                    m = re.fullmatch(r"([A-Za-z][A-Za-z0-9_.]*)-([A-Za-z0-9_.]+)", refpin)
                    if not m or m.groups() in ports:
                        raise ValueError("INVALID_OR_DUPLICATE_ENDPOINT")
                    ports.append(m.groups())
                nets[rows[0]] = ports
            mode = None
        elif s in ("[", "]", "(", ")"):
            raise ValueError("INVALID_NESTING")
        else:
            rows.append(s)
    if mode is not None or not nets:
        raise ValueError("EMPTY_OR_TRUNCATED_NETLIST")
    return nets


def component_values(text):
    """First row is reference; require exact part identity from its own component block."""
    parts = {}
    group = None
    for line in text.splitlines():
        s = line.strip()
        if s == "[":
            group = []
        elif group is not None and s == "]":
            if not group or group[0] in parts:
                raise ValueError("INVALID_OR_DUPLICATE_COMPONENT")
            parts[group[0]] = group[1:]
            group = None
        elif group is not None:
            group.append(s)
    return parts


def analyze(raw, cap, mapping):
    """Offline analysis never promotes an unverified capture to real evidence."""
    return _analyze(raw, cap, mapping, verified_capture=False)


def _analyze(raw, cap, mapping, *, verified_capture):
    # File/source identity, never just a pathname; no filesystem I/O in this function.
    identity = digest(raw + b"\0" + json.dumps([cap, mapping], sort_keys=True,
                                                ensure_ascii=False).encode())
    origin = cap.get("evidence_kind")
    kind = "simulated" if origin == "simulated" else "mixed"
    if origin == "real" and verified_capture:
        kind = "real"
    lines = []
    err = None
    if cap.get("schema_version") != 1 or cap.get("format") != "Protel2":
        err = "UNSUPPORTED_CAPTURE"
    elif not cap.get("sheet_id") or cap.get("sheet_id") != cap.get("expected_sheet_id"):
        err = "WRONG_OR_UNKNOWN_SHEET"
    elif cap.get("sync_ok") is not True:
        err = "SCHEMATIC_NOT_READY"
    elif origin != "simulated" and not verified_capture:
        err = "UNVERIFIED_CAPTURE"
    else:
        try:
            decoded = raw.decode("utf-8-sig")
            nets = parse_nets(decoded)
            parts = component_values(decoded)
        except (ValueError, UnicodeError) as exc:
            err = str(exc)
    for sig in SIGNALS:
        screen = (mapping.get("screen_ref"), (mapping.get("screen_pins") or {}).get(sig))
        mcu = mapping.get("mcu_ref")
        row = dict(signal=sig, screen=dict(ref=screen[0],pin=screen[1]), net_name=None,
                   mcu=dict(ref=mcu,part_number=mapping.get("part"),pad=None),
                   gpio=None,state="missing",reason=err,refs=[],candidates=[])
        lines.append(row)
        if err:
            continue
        if not all(screen) or not mcu or not mapping.get("part") or not mapping.get("screen_source"):
            row["reason"] = "MISSING_INTERFACE_SOURCE"
            continue
        if mapping["part"] not in parts.get(mcu, []):
            row["reason"] = "MODULE_IDENTITY_NOT_CONFIRMED"
            continue
        hits = [(n,ends) for n,ends in nets.items() if screen in ends]
        if len(hits) != 1:
            row.update(reason="SCREEN_NET_NOT_UNIQUE",state="ambiguous" if hits else "missing",
                       candidates=[n for n,_ in hits])
            continue
        name, ends = hits[0]
        row["net_name"] = name
        pads = [p for r,p in ends if r == mcu]
        row["refs"] = [mapping["screen_source"], f"{cap.get('netlist_path')}#{name}"]
        if len(pads) != 1 or sum(screenpin in ends for screenpin in
                [(screen[0],p) for p in mapping["screen_pins"].values()]) != 1:
            row.update(state="ambiguous" if pads else "missing",reason="NON_UNIQUE_ROUTE",candidates=pads)
            continue
        pad = pads[0]
        row["mcu"]["pad"] = pad
        if sum((mcu,pad) in net for net in nets.values()) != 1:
            row.update(state="ambiguous",reason="MCU_ENDPOINT_ON_MULTIPLE_NETS")
            continue
        gpio = (mapping.get("pads") or {}).get(pad)
        if type(gpio) is not int or gpio < 0 or not mapping.get("source") or not mapping.get("url"):
            row["reason"] = "MISSING_PIN_TABLE"
            continue
        row.update(gpio=gpio,state="known",reason=None)
        row["refs"].extend([mapping["source"], mapping["url"]])
    return dict(schema_version=1,record_id=identity,evidence_kind=kind,board_rev=cap.get("board_rev"),
                project_relpath=cap.get("project_relpath"),snapshot_ref=cap.get("project_snapshot_ref"),
                sheet_id=cap.get("sheet_id"),eda_version=cap.get("eda_version"),signals=lines,
                netlist=dict(format=cap.get("format"),artifact_ref=cap.get("netlist_path"),
                             sha256=digest(raw),export_status=err or ("simulation" if kind=="simulated" else "captured")))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    p.add_argument("interface", type=Path)
    a = p.parse_args()
    cap = json.loads(a.capture.read_text(encoding="utf-8-sig"))
    name = cap.get("netlist_path")
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*\.net", name):
        p.error("Expected a sibling .net file name")
    net = a.capture.parent / name
    if net.resolve().parent != a.capture.parent.resolve():
        p.error("netlist resolves outside capture directory")
    print(json.dumps(analyze(net.read_bytes(),cap,json.loads(a.interface.read_text(encoding="utf-8-sig"))),
                     ensure_ascii=True,indent=2))


if __name__ == "__main__":
    main()
