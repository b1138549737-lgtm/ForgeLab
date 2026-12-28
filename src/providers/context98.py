"""Small read-only project cards. No files, coordinates or model-generated device actions."""
import re
from .library84 import safe

REF = re.compile(r'(?<![A-Z0-9])([A-Z]{1,8}\d{1,5})(?![A-Z0-9])', re.I)
COMPARE = re.compile(r'同款|一样|通用|同名|两块板|分开买|另一块|另一个板|两边|跨板|能共用')
RULE = ('先用 inspect_progress 读取当前板、勾选情况和阻塞。未勾选不等于缺货。'
        '跨板核对必须另调用 compare_reference，按查询结果选位号，不能杜撰。'
        '资料库的空项不等于板件缺失。若只有一个首步可选就严格使用它。'
        '不要把工程板名当作引文或工具编号。')


def reference(q, history):
    if not COMPARE.search(q):
        return ''
    for text in [q]+[x.get('用户','') for x in reversed(history[-1:])]:
        refs = set(REF.findall(text.upper()))
        if refs:
            return next(iter(refs)) if len(refs)==1 else ''
    return ''


def clean_card(raw, ready):
    ctx=raw.get('progress98')
    if not isinstance(ctx,dict):
        return
    ev=(raw.get('material46') or {}).get('evidence') or {}
    board=safe(ev.get('board66',''),48) if ready else ''
    groups=ev.get('groups61') or []
    def count(key, maximum):
        n=ctx.get(key)
        return n if ready and type(n) is int and 0<=n<=maximum else None
    return {'当前板':board or '未核对', '备料勾选组数':count('stock',len(groups)),
            '物料总组数':len(groups) if ready else None,
            '已标记焊接位号数':count('joints',len(ev.get('links57',[]))),
            '验收异常数':count('failed',32) if ready else None}


def matches(raw, branches, ref):
    allowed=[b['板名'] for b in branches]
    result={}
    rows = raw.get('progress98',{}).get('parts') or []
    if not isinstance(rows, list) or len(rows) > 96:
        return []
    for row in rows:
        if not isinstance(row,dict) or row.get('ref')!=ref:
            continue
        board=safe(row.get('board',''),48)
        model=safe(row.get('model',''),60)
        side=row.get('side')
        if board not in allowed or board in result or side not in ('顶面','底面') or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._+/-]{1,59}',model):
            return []
        if model.upper() in ('UNKNOWN','DNP','NC','N/A','NONE','TBD'):
            return []
        result[board]={'板名':board,'型号':model,'安装面':side}
    return list(result.values())


def guidance(state, area, branch):
    current=state['现场进度']
    board=current['当前板']
    ref=state.get('核对位号')
    if ref:
        rows=state['位号资料']
        facts='；'.join(f"{r['板名']} · {ref} · {r['型号']} · {r['安装面']}" for r in rows)
        if len(rows)<2:
            return (facts or f'{ref} 暂无可比的板级记录','还不能判断能否共用。请补另一块板的同位号 BOM 和安装面。' if rows else '请确认两块板的位号、型号与安装面。','补齐后再比较，不按位号合并。')
        decision='型号不同，请分开列料。' if len({r['型号'].upper() for r in rows})>1 else '型号标记相同，仍要分别核对封装与方向。'
        return facts,decision,'仅比较已列出的板件。安装面不能证明排线接触方向。'
    if board=='未核对' or (branch and branch!=board):
        return
    if area=='bom' and current['物料总组数'] and current['备料勾选组数'] is not None and '缺' not in state['查询范围']['bom']['物料']:
        total=current['物料总组数']
        marked=current['备料勾选组数']
        return (f'{board} · 已标记备齐 {marked}/{total} 组',
                '对照手中物料，先核对未标记组的型号和数量。' if marked<total else '板上物料已标记齐，接着核对作者另列的板外配件。',
                '未标记不代表缺货，先查库存再决定是否购买。')
    if area=='test' and current['验收异常数']:
        return ('验收有异常','先暂停测试，记录异常现象和预期结果。','把现象告诉助手，保留现有进度。')
