"""Bounded author lookup and checks for read-only plans."""
import json
import re

from .library84 import safe

RULES = (
    '用新手听得懂的中文写三句话。reason 是针对本项目进度的判断，move 是马上能做的一个具体核对动作，'
    'observe 是做完能看到什么或只问一个必要问题。每项不超过100字。根据上次反馈调整，不复述工具名和编号。'
    '直接对新手说“你”，不要说“用户”。有板名时写具体板名，区分已关联与已核版。没有已记录事项不能推断从未操作。'
    '若两板同位号型号不同，提醒按板分开，不再反问是否同型。作者给出的新版本并不代表当前工程就是新版。'
    '必查为空且材料索引都缺失，直接使用已获取的进度和作者说明，evidence 可留空，不要填写不存在的编号。'
    '若阅读的阶段无相关原文，cite 和 author_id 都可留空。'
    '不要虚构按钮、页面入口、文件或视频链接。作者配图、附件、视频都在原项目页查找。只描述可用操作。'
    '优先使用当前版号、板名和作者明确给的数量或条件。提到原文数字时务必附对应编号。'
    '若有当前器件，先回答该器件，区分安装面和极性，不凭位号猜类型。没有方向证据先查封装图。'
    '原文里其他项目的标题可能是跳转链接，不是当前标题。不能把未提供说成不存在。'
    '制板阶段先按板名在嘉立创 EDA 看快捷打样预览，无需先找压缩包。验收只问异常现象，避免任何操作指令。'
    '板件已有关联记录时先看本地 PCB，缺原理图再补原理图，不重复让人下载。'
    '当前板的可定位位号、已标记焊接和备料是三种不同计数。未提供其他板的勾选进度，不判断它是否开始。'
    '若未见极性证据，先核实该型号有无极性，不假设它一定有正负极。'
    '按需查资料，一般只选一类，不必遍历空索引。可用 find_author 搜正文，keyword 填一个关键词。'
    '使用搜索引文时把编号填入 author_id，cite 留空，否则 author_id 留空。版本变化优先引用版本说明。'
    '同一回答可以对比两条已读的作者版本说明。不要把资料没读到说成版本不一致。'
    '数字、型号只用本轮引用或查询记录。历史仅说明意图。未勾选不等于缺货。跨板型号和安装面软件另列。'
    '只指导查看资料或描述现象，不要求操作实物、供电、接线、写入、下单、执行命令。验收异常先暂停，勿猜原因。'
)


ACTIONS = (
    '阅读原文，选择目标版本与选配',
    '关联当前 PCB，核对工程树和板名',
    '逐板核对版本、板框和钻孔，在嘉立创 EDA 查看快捷打样入口',
    '查看 BOM，按位号定位，勾选已备齐组',
    '按物料组查看焊盘和板面，记录焊接进度',
    '查看程序线索、补充源码、核对编译环境',
    '逐项记录预期与实际差异',
)


def index(lines):
    from .tutorial45 import ACTION, BLOCK
    result = {}
    size = 0
    for key, text in lines.items():
        if not re.fullmatch(r'P\d+-\d+', key) or not safe(text, 150):
            continue
        if ACTION.search(text) or BLOCK.search(text) or re.search(
                r'未测试|未验证|未实测|忽略|加群|外链|暂无数据|oshwhub\.com|[0-9]{8,}', text):
            continue
        if size + len(text) > 5000:
            continue
        result[key] = text
        size += len(text)
    return result


def search(index, keyword):
    term = keyword.strip().casefold()
    if not term or len(term) > 24:
        return {}
    return dict([(k, v) for k, v in index.items() if term in v.casefold()][:10])


def citations(state, reads):
    return {k:v for area in reads for k,v in state['查询范围'].get(area, {}).items()
            if k.startswith('P')}


def support(plan, state, reads):
    # Version comparisons can require two distinct statements from the author.
    lines = citations(state, reads)
    selected = {plan.cite: lines[plan.cite]} if plan.cite in lines else {}
    if plan.author_id:
        selected[plan.author_id] = state['作者索引'][plan.author_id]
    text = ' '.join((plan.reason, plan.move, plan.observe))
    for version in dict.fromkeys(re.findall(r'(?<![\d.])\d+(?:\.\d+)+(?![\d.])', text)):
        token = re.compile(r'(?<![\d.])' + re.escape(version) + r'(?![\d.])')
        if len(selected) >= 4 or any(token.search(v) for v in selected.values()):
            continue
        candidates = [k for k,v in lines.items() if token.search(v) and re.search('版本|更新|固件|旧版',v)]
        if len(candidates) == 1:
            key = candidates[0]
            selected[key] = lines[key]
    return selected


def align(plan, state, reads, hits):
    # Relocate a public citation only when that exact ID was returned this turn.
    stages = citations(state, reads)
    cite = plan.cite
    author = plan.author_id
    evidence = plan.evidence
    if evidence in stages and (not cite or cite == evidence):
        cite, evidence = evidence, ''
    if evidence in hits and (not author or author == evidence):
        author, evidence = evidence, ''
    if author in stages and author not in hits and (not cite or cite == author):
        cite, author = author, ''
    if cite in hits and cite not in stages and (not author or author == cite):
        author, cite = cite, ''
    fields = {}
    for key in ('reason','move','observe'):
        value = getattr(plan, key)
        for code in re.findall(r'P\d+-\d+', value):
            if code in stages and (not cite or cite == code):
                cite = code
            elif code in hits and (not author or author == code):
                author = code
            else:
                continue
            value = re.sub(r'[（\[(【]?' + re.escape(code) + r'(?!\d)[）\])】]?', '', value)
        fields[key] = value
    return plan.model_copy(update=dict(cite=cite, author_id=author, evidence=evidence, **fields))


def check(plan, state, reads, hits):
    from .tutorial45 import BLOCK, MODEL_ID
    if plan.author_id and plan.author_id not in hits:
        return 'author_id 只可选本次 find_author 实际返回的编号，未查时留空。'
    fields = [plan.reason, plan.move, plan.observe]
    if not all(safe(v, 100) for v in fields):
        return '请给出三句简短中文，不含链接、路径、敏感信息，每句1至100字。'
    text = ' '.join(fields)
    card = state['现场进度']
    count = card.get('PCB可定位位号数')
    remaining = card.get('未勾选组数')
    if remaining and re.search(r'(?:差|少|缺|需买|得买|需采购)\s*'+str(remaining)+r'\s*组', text):
        return '剩余组数只表示尚未勾选，不能说差多少组或缺多少组。'
    if not state['工程分支'] and re.search(r'(?:[二两三四五六七八九十]|[2-9])\s*块(?:电路)?板', text):
        return '当前没有关联工程，请先核对板件列表，不预设板数。'
    if plan.area == 'firmware' and not state.get('资料条数', {}).get('source'):
        if re.search(r'(?:打开|下载).{0,25}(?:成品固件|示例|\.bin)', plan.move):
            return '程序文件尚未读到。先核对是否存在及文件名，禁止假定成品固件和示例都存在。'
    if plan.area in ('fab', 'assembly', 'firmware') and re.search(r'(?:V?\d+\.\d+(?:版)?\s*(?:pcb_|主板|显示板)|与\s*\d+\.\d+\s*版一致)', text, re.I):
        return '已核版勾选没有记录具体版号，请说与已选板版核对，不能从更新说明推断目标板版。'
    if state.get('核对位号') and re.search(r'\d+\s*(?:脚|针|芯|pin|mm|毫米)', text, re.I):
        return '同位号对照只证明型号与板面，不从型号推测脚数、针数或间距。'
    part = card.get('当前器件')
    if part and ('底' if part['安装面']=='顶面' else '顶')+'面' in text:
        return '当前器件的安装面为'+part['安装面']+'，请核对后重写。'
    if count and re.search(r'只有板名|只登记了板名|(?:尚无|没有|无可查|没查到|缺少|缺乏)位号|位号为零', text):
        return f'当前板可定位 {count} 个位号，焊接勾选数不代表 PCB 位号总数。'
    if state.get('核对位号') and len(state.get('位号资料', [])) > 1:
        if re.search('一起买同款|共用同款|合为一项|可合并采购|能通用', plan.move):
            return '请分板核对，不能依据同位号确认可共用。'
    if re.search(r'P\d+-\d+', text):
        return '引文编号只填入引用字段，请从三句话里移除编号。'
    # Only historical statements may describe an already recorded write.
    history = plan.reason
    if any('已写入程序' in b['用户记录'] for b in state['工程分支']):
        history = re.sub(r'已(?:经)?(?:焊接并)?写入(?:了)?(?:程序|固件)', '已记录程序步骤', history)
    inspected = ' '.join((history, plan.move, plan.observe))
    if re.search(r'(?:装配|焊接|采购|制板|向导)页.{0,14}(?:视频|下载|附件)|(?:点击|点开|按下).{0,12}按钮', text):
        return '不要编造软件入口，到作者原项目页核对附件、配图和视频。'
    if re.search(r'确认正负焊盘|分清正负极|注意正负极', text):
        return '先核实器件是否有极性，不能假定有正负极。'
    if re.search(r'安装面.{0,5}(?:左|右)|(?:向左|向右|朝左|朝右)', text):
        return '板面只能按记录说顶面或底面，不能推断左右朝向。'
    if re.search('标题.{0,8}(?:V|版本|版号)|(?:V[0-9]|版本).{0,8}标题', text, re.I):
        return '请对照当前工程丝印和作者版本说明，不把正文中的外链标题当作当前项目名。'
    blocked = BLOCK.search(inspected) or re.search(
            r'下单|加电|供电测试|插入|插上|烧写|写入|刷机|焊上|焊到|接通|执行|运行命令|'
            r'确认兼容|可以共用|可以通用|直接替换|保证|验证通过|测量|连接电源|按住|下载并', inspected)
    if blocked:
        return '请在三个字段中都去掉“'+blocked.group()+'”相关措辞，包括历史描述。仅核对资料和已观察到的现象。'
    evidence = [state['项目'], state['现场进度'], state['工程分支'],
                state.get('位号资料', []), state.get('核对位号',''),
                *support(plan, state, reads).values()]
    for kind in reads:
        if kind in state['资料工具']:
            evidence.append(state['资料工具'][kind])
        elif kind in state['查询范围']:
            evidence.extend(v for k,v in state['查询范围'][kind].items() if not k.startswith('P'))
    source = json.dumps(evidence, ensure_ascii=False).casefold()
    for ref in re.findall(r'(?<![a-zA-Z0-9-])(?:U|R|C|D|J|LED|Q|FPC|CN|SW|TP)\d+(?![a-zA-Z0-9])', text):
        if not re.search(r'(?<![a-z0-9])'+ref.casefold()+r'(?![a-z0-9])', source):
            return '未查到 '+ref+'，请删除未查到的示例位号，改用当前器件或请对方描述丝印。'
    for item in re.findall(r'(?<![a-zA-Z0-9])V\d+(?:\.\d+)*', text, re.I):
        if item.casefold() not in source:
            return '没有对应的 V 版号依据，保留作者原文的版本写法，不推断当前工程版号。'
    for number, unit in re.findall(r'(?<![A-Za-z\d.])(\d+)\s*(条(?!目)|根|颗|套|块板|块PCB)', text):
        proof = support(plan, state, reads)
        quantity = re.compile(r'(?:[xX×]|数量\s*[:：]?\s*)'+number+r'(?!\d)|(?<!\d)'+number+re.escape(unit))
        if unit in ('块板','块PCB') and int(number) == len(state['工程分支']):
            continue
        if not any(quantity.search(v) for v in proof.values()):
            return '数量须引用包含用量的作者原文，不能用项目名称、型号或版本中的数字推算。'
    for item in MODEL_ID.findall(text) + re.findall(r'[0-9]+(?:\.[0-9]+)*', text):
        if not re.search(r'(?<!\d)' + re.escape(item.casefold()) + r'(?!\d)', source):
            refs = [k for k,v in citations(state, reads).items() if item.casefold() in v.casefold()]
            if refs:
                return '请核对 '+item+' 并把对应原文编号填入 cite，可选 '+str(refs[:4])+'。不适用就删除该数字。'
            return '型号或数字 '+item+' 缺少本轮资料依据，改用已查引文或删掉该细节。'
