"""One local Standard PCB or BOM, processed offline only."""
from collections import defaultdict
import csv
import io
import hashlib
import json
from pathlib import Path
import re
from src.intake.bom_file import decode_file, read_local_bytes


def pcb(data):
    obj=json.loads(data.decode('utf-8-sig'))
    if str(obj['head']['docType'])!='3' or not isinstance(obj['shape'],list):
        raise ValueError('PCB')
    groups=defaultdict(list)
    for shape in obj['shape']:
        if not shape.startswith('LIB~'):continue
        header,*items=shape.split('#@$')
        fields=header.split('~')[3].split(chr(96))
        attrs=dict(zip(fields[::2],fields[1::2]))
        def text(kind):
            hits=[p.split('~')[10] for p in items if p.startswith('TEXT~'+kind+'~')]
            return hits[0].strip() if len(hits)==1 else ''
        ref=text('P')
        if not ref:raise ValueError('reference')
        model=attrs.get('Manufacturer Part') or attrs.get('Manufacturer Part Number') or text('N')
        groups[(model,attrs.get('package',''),attrs.get('Supplier Part',''),attrs.get('value',''))].append(ref)
    return [dict(model=m,package=p,code=c,spec=s,ref=','.join(refs),qty=len(refs)) for (m,p,c,s),refs in groups.items()]


def standard_rows(data):
    from .parts101 import mount_note
    if not data.startswith((b'\xff\xfe',b'\xfe\xff')):return None
    reader=csv.DictReader(io.StringIO(data.decode('utf16')),delimiter='\t')
    fields=reader.fieldnames or []
    if not {'Name','Quantity','Designator','Footprint','Manufacturer Part','Supplier Part'}<=set(fields):return None
    if len(fields)!=len(set(fields)):raise ValueError('duplicate column')
    result=[]
    for row in reader:
        if len(result)>=300 or None in row or any(x is None or len(x)>2000 for x in row.values()):raise ValueError('row')
        result.append(dict(model=row['Manufacturer Part'].strip(),name=row['Name'].strip(),
                           qty=row['Quantity'].strip(),ref=row['Designator'],package=row['Footprint'].strip(),
                           code=row['Supplier Part'].strip(),note=row.get('Remark',''),status=mount_note(row),standard=True))
    return result


def parse(name,data):
    ispcb=name.lower().endswith('.json')
    items=pcb(data) if ispcb else standard_rows(data) if name.lower().endswith(('.csv','.tsv')) else None
    if items is None:
        sheets=decode_file(name,data,allow_zip=False)
        if len(sheets)!=1:raise ValueError('sheet')
        items=sheets[0]['rows']
    if not 1<=len(items)<=300:raise ValueError('length')
    seen=set()
    lines=[]
    for item in items:
        refs=re.split(r'[,;，、；\s]+',item['ref'].strip().upper())
        if not all(re.fullmatch('[A-Z][A-Z0-9_.-]{0,39}[0-9]',r) for r in refs) or seen.intersection(refs) or len(refs)!=len(set(refs)) or str(len(refs))!=str(item['qty']) or any(re.search(r'\d-\d',r) for r in refs):
            raise ValueError('refs')
        seen.update(refs)
        complete=bool(item.get('standard') and item.get('model') and item.get('package') and re.fullmatch('C[0-9]+',item.get('code','')) and not item.get('note') and not item.get('status'))
        lines.append(dict(complete=complete,code=item.get('code',''),model=item.get('model',''),status=item.get('status',''),name=item.get('model') or item.get('name') or item.get('spec') or '待核型号',
                          detail=' · '.join(str(item[k]) for k in ('spec','package','code','note','status') if item.get(k)),
                          refs=','.join(refs),qty=len(refs)))
    return dict(name=name,digest=hashlib.sha256(data).hexdigest(),lines=lines,
                note='封装装位，含可能不装的器件' if ispcb else '已核数量与位号，仍需核对选配')


def load(path):
    return parse(Path(path).name,read_local_bytes(path))
