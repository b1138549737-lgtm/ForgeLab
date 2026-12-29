"""Import only the geometry and BOM of an explicitly selected ForgeLab board snapshot."""
import hashlib
import json
import math
import re
from pathlib import Path


def ensure(ok):
    if not ok:
        raise ValueError('板图快照缺少有效几何、位号或独立板名')


def scalar(n):
    ensure(type(n) in (int, float) and math.isfinite(n) and abs(n) <= 1_000_000)
    return n


def plain(s, length=100):
    ensure(isinstance(s, str) and len(s) <= length and not re.search(r'[<>\x00-\x1f]', s))
    return s.strip()


def geometry(s):
    ensure(isinstance(s, str) and 0 < len(s) <= 1_500_000)
    ensure(re.fullmatch(r'[Mm][MmCcQqSsTtVvHhLlAaZz0-9eE+., \t\n-]+', s))
    ensure(not re.search(r'\d{14}|[eE][-+]?\d{2}', s))
    return s


def pad(item):
    ensure(isinstance(item, list) and len(item) in (8, 9))
    pin, layer, x, y, kind, w, h, angle = item[:8]
    ensure(layer in (1, 2, 12) and type(layer) is int and kind in ('RECT', 'ELLIPSE', 'OVAL', 'ROUND'))
    ensure(0 < scalar(w) <= 5000 and 0 < scalar(h) <= 5000)
    hole = item[8] if len(item) == 9 else None
    if hole is not None:
        ensure(isinstance(hole, list) and 2 <= len(hole) <= 4 and hole[0] in ('ROUND', 'SLOT'))
        ensure(all(0 <= scalar(n) <= 5000 for n in hole[1:]))
    return [plain(str(pin), 40), layer, scalar(x), scalar(y), kind, w, h, scalar(angle), hole]


def snapshot66(board):
    from .parts101 import identity, mount_note
    name = plain(board['name'], 70)
    ensure(name and len(board['layers']) <= 5 and 0 < len(board['points']) <= 800)
    layers = {}
    for key, paths in board['layers'].items():
        ensure(key in ('1', '2', '3', '4', '12') and len(paths) <= 16000)
        layers[key] = [[scalar(w), geometry(d)] for w, d in paths]
    pads, links, groups, lines = {}, [], [], []
    for p in board['points']:
        ref = plain(p['ref'], 40).upper()
        ensure(re.fullmatch(r'[A-Z0-9][A-Z0-9_.+-]*', ref) and ref not in pads and p['side'] in ('T', 'B'))
        ensure(len(p['pads']) <= 800)
        pads[ref] = [pad(item) for item in p['pads']]
        links.append(dict(ref=ref, side='顶面' if p['side'] == 'T' else '底面',
                          label=plain(p.get('bom', ''), 300), xy=[scalar(p['x']), scalar(p['y'])],
                          matched=0, linked=False, issue='快照不含原理图核对'))
    ensure(sum(map(len, pads.values())) <= 5000 and len(board['lines']) <= 800)
    seen, issues = set(), []
    for index, line in enumerate(board['lines'], 1):
        refs = [plain(r, 40).upper() for r in line['refs']]
        ensure(0 < len(refs) <= 800 and len(set(refs)) == len(refs))
        ensure(all(r in pads and r not in seen for r in refs))
        seen.update(refs)
        label = ' '.join(plain(line.get(k, '')) for k in ('model', 'spec', 'pkg', 'code')).strip()
        qty = line['qty']
        ensure(type(qty) is int and 0 < qty <= 10000)
        info = identity(plain(line.get('model', '')), label=label,
                        note=mount_note(line), status=plain(line.get('status', '')))
        valid = qty == len(refs) and bool(label) and not info['hold101']
        status = info['reason101'] or ('快照表列，待核选配' if valid else '型号或数量待核')
        if not valid:
            issues.append(f'第{index}组型号或数量待核')
        groups.append(dict(group=index, label=label, refs=refs, qty=qty, status=status, valid=valid, **info))
        lines.append(f'BOM 第{index}组 · {label} · 表列 {qty} · {status} · {",".join(refs)}')
    if set(pads) - seen:
        issues.append('不在快照 BOM 的位号 ' + '、'.join(sorted(set(pads) - seen)))
    head = f'板图快照 · PCB 识别 {len(links)} 个位号 · BOM {len(lines)} 组 · {name}'
    view = dict(border=geometry(board['border']), layers=layers, pads=pads,
                warning='来自本机板图快照，未重新读取原理图。')
    digest = hashlib.sha256(json.dumps([name, view, groups, links], sort_keys=True).encode()).hexdigest()
    return dict(board66=name, origin66='snapshot', head=head, links57=links, groups61=groups,
                view59=view, lines=lines, issues=issues, checks=[], units=None, fingerprint57=digest,
                text='\n'.join([head, '原理图及实际装配方向待核。', *lines, *issues])[:18000])


def load_boards(path):
    with Path(path).open('rb') as stream:
        body = stream.read(3_000_001)
    ensure(len(body) <= 3_000_000)
    rows = json.loads(body.decode('utf-8-sig'))
    ensure(isinstance(rows, list) and 1 <= len(rows) <= 10)
    boards = [snapshot66(row) for row in rows]
    ensure(len({b['board66'].casefold() for b in boards}) == len(boards))
    ensure(len(json.dumps(boards, ensure_ascii=False).encode()) <= 2_800_000)
    return boards


def exported87(batch):
    """Normalize the in-memory editor export exactly like a re-opened snapshot."""
    boards, gaps = [], []
    for tag, row in batch.items():
        model = row[3]
        if not model:
            gaps.append(tag)
            continue
        try:
            normalized = dict(model, layers={str(k): v for k, v in model['layers'].items()})
            ev = snapshot66(normalized)
            ev.update(origin66='live', tag87=tag)
            ev['head'] = ev['head'].replace('板图快照', 'EDA 工程', 1)
            ev['text'] = ev['text'].replace('板图快照', 'EDA 工程', 1)
            ev['view59']['warning'] = '已读取 PCB 与 BOM，原理图连接须另行核对。'
            for link in ev['links57']:
                link['issue'] = '原理图未核对'
            boards.append(ev)
        except (ValueError, KeyError, TypeError, IndexError):
            gaps.append(tag)
    return dict(items=boards, gaps=gaps)
