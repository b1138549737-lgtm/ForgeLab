"""Small read-only project cards. No files, coordinates or model-generated device actions."""
import re
from .library84 import safe

REF = re.compile(r'(?<![A-Z0-9])([A-Z]{1,8}\d{1,5})(?![A-Z0-9])', re.I)
COMPARE = re.compile(r'同款|一样|通用|同名|同位号|两块板|不同板|分开买|另一块|另一个板|两边|跨板|共用|合并(?:买|采购|下单)?|一起买|互换')
CONTINUE = re.compile(r'还是|仍然|没找到|找不到|还没|依然|没用|无效|行不通|没有用|换个(?:办法|方法|思路)|试过|没看懂|看不清')
RULE = ('先用 inspect_progress 读取当前板、勾选情况和阻塞。未勾选不等于缺货。'
        '跨板核对必须另调用 compare_reference，按查询结果选位号，不能杜撰。'
        '对照缺口未补齐时，不判断型号是否相同，不推断能否通用。'
        '备料只按可勾选组数计算，物料总组数包含待核组。焊接标记只与可确认焊接位号数相比。'
        '资料库的空项不等于板件缺失。若只有一个首步可选就严格使用它。'
        '不要把工程板名当作引文或工具编号。')


def board_mentions(text, boards):
    """Remove exact board names like CTRL2 before parsing part designators."""
    names = []
    for name in sorted(set(boards),key=len,reverse=True):
        if not name or name=='待关联工程':
            continue
        pattern = r'(?<![a-zA-Z0-9_])'+re.escape(name)+r'(?![a-zA-Z0-9_])'
        text, n = re.subn(pattern, ' ', text, flags=re.I)
        if n:
            names.append(name)
    return names, text


def references(text, boards=()):
    _, rest = board_mentions(text,boards)
    # V2, ESP32 and GPIO4 in a release question are not board designators.
    return {r for r in REF.findall(rest.upper()) if not re.fullmatch(r'(?:V|REV|ESP|STM|GPIO|USBV)\d+',r)}


def reference(q, history, boards=()):
    if not COMPARE.search(q):
        return ''
    for text in [q]+[x.get('用户','') for x in reversed(history[-1:])]:
        if re.search(r'程序|固件|源码|编译|板厚|制板|打样|验收',text) and not re.search('位号|物料|同款|采购',text):
            break
        refs = references(text,boards)
        if refs:
            return next(iter(refs)) if len(refs)==1 else ''
        if re.search(r'版本|程序|固件|源码|编译|板厚|制板|打样|验收', text):
            break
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
    def total(key, maximum):
        return count(key, maximum) if key in ctx else maximum if ready else None
    stock = total('stockTotal',len(groups))
    joints = total('tickTotal',len(ev.get('links57',[])))
    return {'当前板':board or '未核对',
            '备料勾选组数':count('stock',stock) if stock is not None else None,
            '物料总组数':len(groups) if ready else None,
            '可勾选组数':stock,
            '未计入组数':len(groups)-stock if stock is not None else None,
            '可确认焊接位号数':joints,
            '已标记焊接位号数':count('joints',joints) if joints is not None else None,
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
        if re.fullmatch(r'UNKNOWN|DNP|DNI|DNO|N/?C|N/?A|NONE|TBD|TEST[_-]?POINT\d*|NULL',model,re.I):
            return []
        result[board]={'板名':board,'型号':model,'安装面':side}
    return list(result.values())


def next_stock(raw, card, branches):
    """Resolve one unmarked example against the same physical board and BOM."""
    ctx=raw.get('progress98') or {}
    target=ctx.get('pending101')
    if not isinstance(target,dict) or not card.get('未勾选组数'):
        return
    ev=(raw.get('material46') or {}).get('evidence') or {}
    groups=ev.get('groups61') or []
    index=target.get('index')
    ref=target.get('ref')
    if (type(index) is not int or not 0<=index<len(groups) or not isinstance(ref,str)
            or not re.fullmatch(r'[A-Z]{1,8}\d{1,5}',ref)):
        return
    g=groups[index]
    if (not g.get('valid') or g.get('reason101') or g.get('hold101') or ref not in g.get('refs',())
            or g.get('qty')!=len(g['refs']) or sum(ref in row.get('refs',()) for row in groups)!=1
            or not (ev.get('view59') or {}).get('pads',{}).get(ref)):
        return
    model=g.get('model101',str(g.get('label','')).split(' ')[0])
    linked=[x for x in ev.get('links57',[]) if x.get('ref')==ref]
    for row in matches(raw,branches,ref):
        if (row['板名']==card.get('当前板')==ev.get('board66') and row['型号']==model
                and len(linked)==1 and linked[0].get('side')==row['安装面']):
            return dict(row,位号=ref)


def comparison(state):
    """Narrow a multi-board comparison only when the user identifies a pair."""
    q = state['问题']
    boards = [b['板名'] for b in state['工程分支']]
    current = state['现场进度']['当前板']
    named, _ = board_mentions(q,boards)
    if len(named) == 1 and current in boards and named[0] != current:
        named.append(current)
    if len(named) >= 2:
        state['位号资料'] = [r for r in state['位号资料'] if r['板名'] in named]
    scope = named if len(named) >= 2 else boards
    rows = state['位号资料']
    missing = [b for b in scope if not any(r['板名']==b for r in rows)]
    if len(scope)>2 and len(named)<2:
        state['对照缺口'] = '有多块板，请先说出要比较的两个板名。'
    elif missing:
        state['对照缺口'] = '请补充'+'、'.join(missing)+'的同位号 BOM 和安装面。'
    elif len(rows)<2:
        state['对照缺口'] = '请确认两块板的位号、型号与安装面。'


def guidance(state, area, branch):
    current=state['现场进度']
    board=current['当前板']
    ref=state.get('核对位号')
    if ref:
        rows=state['位号资料']
        facts='；'.join(f"{r['板名']} · {ref} · {r['型号']} · {r['安装面']}" for r in rows)
        if state.get('对照缺口'):
            return (facts or f'{ref} 暂无可比的板级记录','还不能判断能否共用。'+state['对照缺口'],'仅列出能核对的记录，补齐前不按位号合并。')
        if len(rows)<2:
            return (facts or f'{ref} 暂无可比的板级记录','还不能判断能否共用。请补另一块板的同位号 BOM 和安装面。' if rows else '请确认两块板的位号、型号与安装面。','补齐后再比较，不按位号合并。')
        decision='型号不同，请分开列料。' if len({r['型号'].upper() for r in rows})>1 else '型号标记相同，仍要分别核对封装与方向。'
        return facts,decision,'仅比较已列出的板件。安装面不能证明排线接触方向。'
    if board=='未核对' or (branch and branch!=board):
        return
    if area=='bom' and current['物料总组数'] and current['备料勾选组数'] is not None and '缺' not in state['查询范围']['bom']['物料']:
        total=current.get('可勾选组数',current['物料总组数'])
        marked=current['备料勾选组数']
        if total != current['物料总组数']:
            return (f'{board} · 可勾选 {total} 组，已标记 {marked} 组',
                    '先按同版 BOM 复核不能勾选的组及其装配条件。','未勾选不能证明缺货，不能勾选的组也未自动算作备齐。')
        return (f'{board} · 已标记备齐 {marked}/{total} 组',
                '对照手中物料，先核对未标记组的型号和数量。' if marked<total else '板上物料已标记齐，接着核对作者另列的板外配件。',
                '未标记不代表缺货，先查库存再决定是否购买。')
    if area=='test' and current['验收异常数']:
        return ('验收有异常','先暂停测试，记录异常现象和预期结果。','把现象告诉助手，保留现有进度。')
