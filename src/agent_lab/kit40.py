def kit40(lib):
    import re
    text = str(getattr(lib,'blocks',{}).get('P1',''))
    boards = getattr(lib,'board_index',[]) or []
    if len(boards)!=3 or not all(k in text for k in ('AT32M412','AT32F421','低电量','BGA','LGA','频谱','说话动画')):
        return None
    return dict(boards=[dict(tag=b['tag'],name=b['name'],rows=lib.board_rows.get(b['tag'],[])) for b in boards],
                files=list(dict.fromkeys([line.strip() for line in text.splitlines() if re.search(r'(?i)\.(hex|stl|dxf|xlsx)$',line.strip())]+list((getattr(lib,'fw_plan',None) or {}).get('packages',[])))),
                text=' '.join(x for x in text.splitlines() if re.search('R30|DNI|电池|低电量',x))[:900])


def extras40(path):
    from io import BytesIO
    from openpyxl import load_workbook
    from src.intake.bom_file import read_local_bytes, _archive
    blob=read_local_bytes(path)
    with _archive(blob):
        pass
    book=load_workbook(BytesIO(blob), read_only=True, data_only=True, keep_links=False)
    result=[]
    try:
        for tab in book:
            if tab.title not in ('辅料','工具'):continue
            rows=tab.iter_rows(max_row=201,max_col=6,values_only=True)
            head=list(next(rows))
            if not {'名称','规格'}<=set(head):continue
            for row in rows:
                name,spec,note=[str(row[head.index(k)] or '').strip()[:140] if k in head else '' for k in ('名称','规格','备注')]
                if not name:continue
                info='数量待核'
                if name=='SMT钢网' and '分别开一张' in note:info='主板、灯板各一张'
                if name=='电池' and '2.54反插' in note:info='作者标注 2.54 反插，核对实物极性和空间'
                result.append([tab.title,name,spec or '规格未填写',info,note])
    finally:book.close()
    return result
