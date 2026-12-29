"""Read-only local evidence. Directory entries and read results are distinct."""
from pathlib import Path, PurePosixPath
import re
from src.intake.bom_file import read_local_bytes, _archive, decode_file, MAX_BYTES


def read(path):
    return read_local_bytes(path,limit=32*1024**2 if Path(path).suffix.lower()=='.zip' else MAX_BYTES)


def describe(name,data):
    from src.agent_lab.depth import PRIVATE
    from src.providers.library84 import safe,scan
    from src.ui.evidence101 import indexed_source101
    info=dict(name=name[:150],size=len(data),items=[],tables=[],programs=[],symbols=[])
    if not name.lower().endswith('.zip'):
        info['programs']=indexed_source101(name,data)
        if name.lower().endswith(('.xlsx','.tsv','.csv')):
            info['tables']=decode_file(name,data)
        return info
    table_attempts=0
    with _archive(data) as z:
        for f in z.infolist():
            if f.is_dir():continue
            path=PurePosixPath(f.filename.replace(chr(92),'/'))
            label=path.name
            ext=path.suffix.lower()
            kind={'.bin':'成品固件候选','.hex':'成品固件候选','.uf2':'成品固件候选','.epro2':'硬件工程','.pdf':'文档','.exe':'工具 · 不运行','.step':'三维模型','.stl':'三维模型','.md':'说明'}.get(ext,'其他')
            status='仅目录'
            if ext in ('.c','.cpp','.ino','.h','.hpp','.py'):kind='源码'
            if 'gerber' in label.lower() and ext=='.zip':kind='制板包'
            if ext in ('.xlsx','.tsv','.csv'):
                kind='表格'
                table_attempts+=1
                if len(info['tables'])>=4 or not 0<f.file_size<=MAX_BYTES or table_attempts>8:status='跳过 · 超出表格数量或大小限制'
                else:
                    try:
                        rows=decode_file(label,z.read(f))
                        info['tables'].extend(rows[:4-len(info['tables'])])
                        status='已解析 '+str(sum(len(t['rows']) for t in rows))+' 行' if rows else '未识别表头'
                    except Exception:status='未解析，请单独导入表格'
            if ext in ('.bin','.hex','.uf2'):
                # Local inventory only. Never relax the public firmware filter.
                check=re.sub(r'(?i)(?<=-)wifi(?=-ethernet-)','network',str(path))
                if PRIVATE.search(check) or not safe(label) or re.search(r'(?i)(^|/)(examples?|tests?|demos?|libraries|third_party|node_modules|libdeps|\.pio)/',str(path)):
                    status='跳过 · 示例或敏感文件'
                elif 0<f.file_size<=MAX_BYTES and len(info['programs'])<32:
                    from src.agent_lab.firmware import check as inspect
                    from src.agent_lab.flash_review import inspect as metadata
                    blob=z.read(f)
                    if blob.lstrip().startswith(b'<'):status='跳过 · 内容异常'
                    else:
                        status=inspect(ext,blob)
                        row=metadata(ext,blob)
                        info['programs'].append(dict(name=label,status=status,chip=row.get('chip',''),local101=True,tool=''))
                else:status='跳过 · 大小或数量超限'
            info['items'].append([kind,label[:130],status])
    info['symbols']=scan(name,data)['source']
    entries=indexed_source101(name,data)
    known={p['name'] for p in entries}
    info['programs']=(entries+[p for p in info['programs'] if p['name'] not in known])[:32]
    return info


def summary(info):
    return dict(name=info['name'],size=info['size'],items=info['items'][:160],
                total=len(info['items']),
                bom=[[str(row.get(k) or '—')[:80] for k in ('ref','model','spec','package','qty','code')]
                     for table in info['tables'] for row in table['rows']][:100],
                rows=sum(len(t['rows']) for t in info['tables']),
                programs=info['programs'],symbols=info['symbols'])
