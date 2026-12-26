"""Local topology only. Never infer direction or electrical ratings from a net name."""
import re


def circuits(lib, tag):
    rows = getattr(lib, 'board_rows', {}) or {}
    if not tag and len(rows) == 1:
        tag = next(iter(rows))
    sch = (getattr(lib, 'schematic_nets', {}) or {}).get(tag, {})
    pcb = (getattr(lib, 'purchase_nets', {}) or {}).get(tag, {})
    endpoints = {}
    for peer,pins in sch.items():
        for pad,n in pins.items():
            if n and pcb.get(peer,{}).get(pad)==n:
                endpoints.setdefault(n,[]).append((peer,str(pad)))
    items = []
    for row in rows.get(tag, []):
        if len(row) < 7:
            continue
        for ref in str(row[6]).split(','):
            ref = ref.strip()
            if not re.fullmatch('[A-Za-z]{1,10}[0-9]+', ref):
                continue
            model = str(row[1] or row[0] or '')[:55]
            a, b = sch.get(ref, {}), pcb.get(ref, {})
            common = {p: n for p,n in a.items() if n and b.get(p)==n}
            conflicts = [p for p,n in a.items() if n and b.get(p) and b[p]!=n]
            paths = []
            for pin,net in common.items():
                if re.search(r'^(?:GND\d*|VCC|VDD|VSS|\+?[\d.]+V\d*|\$.*)$', net, re.I):
                    continue
                for peer,pad in endpoints[net][:32]:
                    if peer!=ref:
                        paths.append((net,peer,str(pin),pad))
            nets = {n.upper() for n,*_ in paths}
            bus = any(n.endswith('SDA') and n[:-3]+'SCL' in nets for n in nets)
            role = '成对数据与时钟线，可能使用 I²C 通信。' if bus else '同网只说明电路关联，具体用途需查器件手册和作者说明。'
            if conflicts:
                role = '两份资料的网络名称不一致，请先核对版次和引脚。'
            elif not paths:
                role = '缺少可交叉核对的信号路径，请补同版原理图网表与 PCB。'
            paths.sort(key=lambda x:(not x[0].upper().endswith(('SDA','SCL')),not x[1].startswith('U')))
            lines = [f'{ref}.{p} — {net} — {peer}.{pad}' for net,peer,p,pad in paths[:5]]
            rank = (bool(paths),ref.startswith('U'),bus, bool(re.search('SHT|BME|AHT|BMP|DHT',model,re.I)), -len(nets) if bus else len(nets))
            items.append((rank,dict(ref=ref,model=model,tag=tag,lines=lines,role=role,conflicts=conflicts)))
    return [x for _,x in sorted(items,key=lambda i:i[0],reverse=True)]
