"""Bounded author lookup and checks for read-only plans."""
import json
import re

from .library84 import safe

RULES = (
    '用新手听得懂的中文回答。要求分项核对打样时，工作区会另列板名版本、外形钻孔和工艺参数三行依据、未知项和操作。你要结合工程说明最关键的差异，不要把文件存在说成已核版。其他分项问题优先在各字段内用对应序号分项。reason 是针对本项目进度的判断，move 是马上能做的一个具体核对动作，'
    'observe 是做完能看到什么或只问一个必要问题。每项不超过100字。根据上次反馈调整，不复述工具名和编号。'
    '直接对新手说“你”，不要说“用户”。有板名时写具体板名，区分已关联与已核版。没有已记录事项不能推断从未操作。'
    '若两板同位号型号不同，提醒按板分开，不再反问是否同型。作者给出的新版本并不代表当前工程就是新版。'
    '必查为空且材料索引都缺失，直接使用已获取的进度和作者说明，evidence 可留空，不要填写不存在的编号。'
    '若阅读的阶段无相关原文，cite 和 author_id 都可留空。'
    '不要虚构按钮、页面入口、文件或视频链接。作者配图、附件、视频都在原项目页查找。只描述可用操作。'
    '优先使用当前版号、板名和作者明确给的数量或条件。提到原文数字时务必附对应编号。'
    '若有当前器件，先回答该器件，区分安装面和极性，不凭位号猜类型。没有方向证据先查封装图。'
    '原文里其他项目的标题可能是跳转链接，不是当前标题。不能把未提供说成不存在。'
    '制板页有 fab 时，优先在嘉立创 EDA 的「文件 → 导出 → PCB/FPC 一键打样」看预览，核对板名和钻孔。'
    '不把导出 Gerber 或问作者作为第一步。验收先问具体异常现象，避免任何操作指令。'
    '有未勾选示例时，提及这个位号并提示对照实物标签和清单。不能说用户没买，未计入的待核项另列。'
    '安装面已经读到时直接说出位号和安装面。没有极性证据时，先查型号是否区分方向，不假定手册有极性页或板上有极性标记。'
    '板件已有关联记录时先看本地 PCB，缺原理图再补原理图，不重复让人下载。'
    '当前板的可定位位号、已标记焊接和备料是三种不同计数。未提供其他板的勾选进度，不判断它是否开始。'
    '若未见极性证据，先核实该型号有无极性，不假设它一定有正负极。位号和焊盘不能证明朝向。'
    '已备、未勾选和未计入组数以进度工具为准。未计入可能是选配或资料不全，不能直接忽略。'
    '原理图端点数为零时，说明只读到 PCB 信息，不能声称取得原理图网络。'
    '按需查资料，一般只选一类，不必遍历空索引。可用 find_author 搜正文，keyword 填一个关键词。'
    '使用搜索引文时把编号填入 author_id，cite 留空，否则 author_id 留空。版本变化优先引用版本说明。'
    '同一回答可以对比两条已读的作者版本说明。不要把资料没读到说成版本不一致。'
    '数字、型号只用本轮引用或查询记录。历史仅说明意图。未勾选不等于缺货。跨板型号和安装面软件另列。'
    '遇到上次办法未解决时，换一条证据或改问一个能区分原因的问题，不能原样重复上次动作。'
    '查程序先分清目录、静态源码和成品文件；均不能证明可用。没有程序依据时先查是否需要程序。'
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
    exact = {k:v for k,v in index.items() if term in v.casefold()}
    if exact:
        return dict(list(exact.items())[:10])
    # Recover an empty keyword search from the same previewed, bounded index.
    for words in (('固件','源码','源代码','程序','firmware','编译'),
                  ('物料表','物料清单','bom','元件清单'),
                  ('板版','板号','版号','版本','更新记录'),
                  ('电路图','原理图','schematic'),
                  ('选装','选配','可选','不装','不焊')):
        if term in words:
            return dict([(k,v) for k,v in index.items() if any(w in v.casefold() for w in words)][:10])
    return {}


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


def program_check(plan, state, text, public):
    local = state.get('资料条数', {}).get('source')
    found = (public or {}).get('源码线索数')
    claims = re.sub(r'(?:不代表|不等于|不能(?:说明|断定|证明)|不能据此(?:判断|认定|推断))[^，。！？；]{1,32}', '', text)
    if re.search(r'(?:作者|原页|项目|附件(?:里|中)?)(?:根本|确实|并|也|就|完全)?(?:没有|没|未|不)(?:提供|发布|上传|开源|附带|包含|给出|放出|有)?(?:任何|对应|配套|可用)?(?:的)?(?:程序|源码|固件|代码|附件)',claims):
        return '本轮只能确认查到哪些源码或程序资料。请说“本次未取得”，不能断定作者没有提供。'
    if re.search(r'(?:固件|程序|源码|编译|软件包).{0,9}(?:已(?:经)?(?:匹配|适配|兼容|验证|通过|成功|编译|导入|安装)|可以(?:直接)?(?:用|烧录|写入))|'
                 r'(?:已经?|可直接)(?:适配|匹配|编译|导入|安装|烧录).{0,6}(?:主板|固件|程序|源码|芯片|工程)',text):
        return '只取得程序资料线索，不能声称已导入、编译成功、适配或可以使用。'
    if found and re.search(r'(?:没找到|未(?:能)?(?:读到|找到|取得|查到|识别到)|没有|缺少).{0,6}(?:源码线索|静态源码|任何源码)|(?:再|重[新试]).{0,4}(?:补查|查找公开源码)',claims):
        return '本次公开补查有静态源码线索，请改查作者发布说明与目标板，不要重复补查。'
    if not (local or found):
        if re.search(r'(?<![未不没])(?:已(?:经)?(?:有|找到|读到|获取|拿到|取得|查到|识别到)|读到了|找到了|查到了|包含了?|提供了).{0,5}(?:静态)?(?:源码|源代码|程序代码)(?!入口|文件名|目录|名称|说明|线索)',claims):
            return '没有取得可核对的源码内容。请区分文件名、附件入口和已读到的源码。'
        if re.search(r'(?:打开|下载).{0,25}(?:成品固件|示例|\.bin)|(?:各|分别|全(?:部)?|都)(?:先)?下载(?:一份|下来|一遍)?', plan.move):
            return '程序文件尚未读到。先核对是否存在及文件名，禁止假定成品固件和示例都存在。'


def progress_check(card, text):
    """Bind progress numerals to their own units, not any number present in the project."""
    for key, pattern in (
        ('备料勾选组数',r'(?:已勾选?|已标记备齐|已备齐?)\s*(\d+)\s*组'),
        ('未勾选组数',r'(?:未勾选?|未标记(?:备齐)?)\s*(\d+)\s*组'),
        ('未勾选组数',r'(?<!\d)(\d+)\s*组(?:尚|还)?未(?:勾选?|标记备齐)'),
        ('未计入组数',r'(?:不可勾选?|无法勾选?|不计入|未计入)\s*(\d+)\s*组'),
        ('未计入组数',r'(?<!\d)(\d+)\s*组(?:暂时?|仍)?(?:不可勾选?|无法勾选?|不计入|未计入)'),
        ('可勾选组数',r'(?<!不)可勾选\s*(\d+)\s*组'),
        ('已标记焊接位号数',r'(?:已标记焊接|已焊接)\s*(\d+)\s*个?位号'),
        ('PCB可定位位号数',r'可定位\s*(\d+)\s*个?位号'),
        ('验收异常数',r'验收异常\s*(\d+)\s*项'),
        ('验收异常数',r'验收有\s*(\d+)\s*项异常')):
        for number in re.findall(pattern,text):
            if card.get(key) != int(number):
                return key+'与当前记录不一致。只使用进度工具返回的对应计数，未知时不写数字。'
    for marked, total in re.findall(r'(?:已备齐|已勾选|已标记备齐)\s*(\d+)\s*/\s*(\d+)\s*组',text):
        if (int(marked),int(total)) != (card.get('备料勾选组数'),card.get('可勾选组数')):
            return '备料比例要用已勾选组数与可勾选组数，不能把待核组算入分母。'
    if (card.get('可勾选组数') is not None and card.get('可勾选组数') != card.get('物料总组数')
            and re.search('全部备齐|已备齐全部|物料已齐|都备齐|已全部勾选|全部已勾选',text)):
        return '有待核物料不能计入可勾选组，不能说全部备齐。'


def check(plan, state, reads, hits, public=None):
    from .tutorial45 import ACTION, BLOCK, MODEL_ID
    if plan.author_id and plan.author_id not in hits:
        return 'author_id 只可选本次 find_author 实际返回的编号，未查时留空。'
    fields = [plan.reason, plan.move, plan.observe]
    if not all(safe(v, 100) for v in fields):
        return '请给出三句简短中文，不含链接、路径、敏感信息，每句1至100字。'
    text = ' '.join(fields)
    card = state['现场进度']
    target = state.get('目标板')
    if target and not state.get('目标板端点条数') and re.search(
            r'(?:已(?:经)?(?:查到|读到|找到|取得|有)|(?<![无不])可查|已确认)'
            r'(?:(?!尚未|未能|仍缺|还缺|缺少|没有|未[见取读找查]|[无不未缺，。！？；、]).){0,8}(?:原理图端点|同名端点|引脚网络)',text):
        return '目标板没有已核对的原理图端点。请改为说明还缺哪些资料。'
    if (target and target != card.get('当前板') and
            re.search(re.escape(target)+r'.{0,8}(?:已备齐|已勾选|未勾选|已标记|已焊接)\s*\d+',text)):
        return '目标板与当前板不同，不能用当前板的勾选数量代替另一块板的进度。'
    if (re.search(r'作者(?:已|明确|原文|在文中)?(?:表示|指出|提到|给出|要求|建议|写明|标注|确认|说过|说明了)',plan.reason)
            and not (plan.cite or plan.author_id)):
        return '请引用本轮已读到的对应作者原文编号，缺少原文时不要替作者作出结论。'
    if state.get('本轮反馈','').startswith('上次') and state.get('同版近期对话'):
        previous = state['同版近期对话'][-1].get('上一条建议','')
        move = re.sub(r'\W','',plan.move)
        if len(move) >= 5 and move in re.sub(r'\W','',previous):
            return '上次已经给过这项办法。请换一个能核对的来源，或问一个能区分原因的问题。'
    count = card.get('PCB可定位位号数')
    remaining = card.get('未勾选组数')
    if remaining and re.search(r'(?:还缺(?:不少|很多|一大批)|(?:全都?|全部|都|肯定|一定)(?:没买|缺货|还没买)|未勾选.{0,6}(?:就是|说明|表示)没买)',text):
        return '勾选只记录软件里的进度，实际库存未知。只提示核对未标记的实物。'
    if remaining and re.search(r'(?:差|少|缺|需买|得买|需采购)\s*'+str(remaining)+r'\s*组', text):
        return '剩余组数只表示尚未勾选，不能说差多少组或缺多少组。'
    if not state['工程分支'] and re.search(r'(?:[二两三四五六七八九十]|[2-9])\s*块(?:电路)?板', text):
        return '当前没有关联工程，请先核对板件列表，不预设板数。'
    if plan.area == 'firmware' or public or re.search('固件|程序|源码|代码',text):
        error = program_check(plan, state, text, public)
        if error:
            return error
    if (re.search(r'已(?:经)?(?:为你|帮你|替你|自动)?(?:切换|定位|高亮|打开|选中|展开|跳转)',plan.move)
            or re.search(r'(?:我|助手|本机|系统)已(?:经)?(?:为你|帮你|替你|自动)?(?:切换|定位|高亮|打开|选中|展开|勾选|跳转)',text)):
        return '工作区只安排查看，不能声称已经打开、选中、勾选或定位。'
    error = progress_check(card,text)
    if error:
        return error
    if plan.area in ('fab', 'assembly', 'firmware') and re.search(r'(?:V?\d+\.\d+(?:版)?\s*(?:pcb_|主板|显示板)|与\s*\d+\.\d+\s*版一致)', text, re.I):
        return '已核版勾选没有记录具体版号，请说与已选板版核对，不能从更新说明推断目标板版。'
    if state.get('核对位号') and re.search(r'\d+\s*(?:脚|针|芯|pin|mm|毫米)', text, re.I):
        return '同位号对照只证明型号与板面，不从型号推测脚数、针数或间距。'
    if state.get('当前页')=='fab' and 'fab' in state.get('工作区',{}) and re.search(
            r'(?:导出|先找|获取|补齐|下载).{0,14}(?:[Gg]erber|制板包)',plan.move):
        return '当前有快捷打样路径。请先引导查看对应 PCB 的一键打样预览，核实板名、板框和钻孔。'
    part = card.get('当前器件') or card.get('未勾选示例')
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
    # “补上电路图” is about evidence, not an instruction to power a board.
    # Only normalize unambiguous phrases. A second action must still be checked.
    inspected = re.sub(r'([补附])上电路(?=依据|图|资料|说明|设计|原理图)',r'\1齐电路',inspected)
    inspected = re.sub(r'(?:无需|不用|不要|暂不|不必)(?:先|直接)?下单(?=$|[\s，。；！、])','保留待核',inspected)
    if re.search(r'(?:装配|焊接|采购|制板|向导)页.{0,14}(?:视频|下载|附件)|(?:点击|点开|按下).{0,12}按钮', text):
        return '不要编造软件入口，到作者原项目页核对附件、配图和视频。'
    if re.search(r'确认正负焊盘|分清正负极|注意正负极|有极性(?:的)?那一端|'
                 r'(?:对照|找出|找到|对准|对齐|按照|检查|查看)[^，。！？；]{0,10}(?:的极性标记|正极标记|负极标记)|'
                 r'(?:手册(?:的)?极性页|带极性标识的手册|焊盘(?:上)?的极性标识)|'
                 r'(?:该器件|这个器件|这颗|[A-Z]+\d+)(?:是|为|有|属于)(?:有|无)?极性', text):
        return '先核实器件是否有极性，不能假定有正负极。'
    if re.search(r'安装面.{0,5}(?:左|右)|(?:向左|向右|朝左|朝右)', text):
        return '板面只能按记录说顶面或底面，不能推断左右朝向。'
    if re.search('标题.{0,8}(?:V|版本|版号)|(?:V[0-9]|版本).{0,8}标题', text, re.I):
        return '请对照当前工程丝印和作者版本说明，不把正文中的外链标题当作当前项目名。'
    blocked = BLOCK.search(inspected) or ACTION.search(inspected) or re.search(
            r'下单|加电|供电测试|插入|插上|烧写|写入|刷机|焊上|焊到|接通|执行|运行命令|'
            r'插电|送电|带电(?:操作|检查|测)|(?:接入|接好|接上|连上|插接|插好|打开|开启|合上|启动)(?:外部|外接|板载|直流|稳定|稳压|主)?(?:电源|供电|电池|电源开关)|'
            r'(?:下载|上传|烧录|刷|灌)(?:程序|代码|固件)?(?:进|至|到)(?:这块|当前|目标|开发)?(?:主板|板|单片机|芯片|设备|MCU)|'
            r'(?:进行|去|立即|开始|先|直接|请|现在|尝试)(?:给.{1,8})?(?:烧录|刷固件|接电|焊上|焊好|点焊|插线|接入USB|连接设备|按下复位)|'
            r'确认兼容|可以共用|可以通用|直接替换|保证|验证通过|测量|连接电源|按住|下载并', inspected)
    if blocked:
        return '请在三个字段中都去掉“'+blocked.group()+'”相关措辞，包括历史描述。仅核对资料和已观察到的现象。'
    evidence = [state['项目'], state['现场进度'], state['工程分支'],
                state.get('位号资料', []), state.get('核对位号',''),
                *support(plan, state, reads).values()]
    for kind in reads:
        if kind=='schematic' and target:
            evidence.extend(row for row in state['资料工具'][kind] if row.startswith(target+' · '))
        elif kind in state['资料工具']:
            evidence.append(state['资料工具'][kind])
        elif kind in state['查询范围']:
            evidence.extend(v for k,v in state['查询范围'][kind].items() if not k.startswith('P'))
    source = json.dumps(evidence, ensure_ascii=False).casefold()
    for filename in re.findall(r'[\w.+-]+\.(?:cpp|cc|ino|h|c|py|ini|zip|hex|bin|uf2)(?![a-zA-Z0-9])', text, re.I|re.ASCII):
        if not re.search(r'(?<![a-z0-9_.+-])'+re.escape(filename.casefold())+r'(?![a-z0-9_.+-])',source):
            return '未取得这个文件名，公开补查只给状态和数量，请改为核对作者原页中的实际文件名。'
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
            refs = [k for k,v in citations(state, reads).items() if re.search(r'(?<!\d)'+re.escape(item.casefold())+r'(?!\d)',v.casefold())]
            if refs:
                return '请核对 '+item+' 并把对应原文编号填入 cite，可选 '+str(refs[:4])+'。不适用就删除该数字。'
            return '型号或数字 '+item+' 缺少本轮资料依据，改用已查引文或删掉该细节。'
