"""Local-only fallback for the planning loop. Never echo model or provider errors."""
from . import context98, workspace100


def reason_for(error):
    """Only pre-defined messages are shown in a failed turn's transcript."""
    for token, reason in (
            ('check_public', '未完成本轮公开附件查询'),
            ('focus_workspace', '没有选中当前页可用的查看入口'),
            ('compare_reference', '缺少目标位号的分板对照'),
            ('inspect_progress', '未核对当前板的记录'),
            ('read_material', '未核对所需资料索引'),
            ('inspect_stage', '未核对当前步骤和相关依据'),
            ('上次已经', '重复了上次没有解决问题的办法'),
            ('源码', '源码或程序判断缺少依据'),
            ('文件名', '文件名没有资料支持'),
            ('板名', '板名与记录不一致'),
            ('位号', '位号与现有资料不符'),
            ('安装面', '安装面与现有资料不符'),
            ('原理图端点', '本次缺少能核对的原理图网络'),
            ('极性', '当前材料无法确认元件方向或极性'),
            ('勾选', '备料进度与记录不一致'),
            ('编号', '引用未能对应到本轮查过的资料'),
            ('数字', '数量或型号缺少依据'),
            ('操作', '建议超出本轮只读范围'),
            ('措辞', '建议超出本轮只读范围')):
        if token in error:
            return reason
    return '建议未通过资料核对'


def next_action(state, public):
    if state.get('核对位号'):
        if state.get('对照缺口'):
            return state['对照缺口']
        return context98.guidance(state,'bom','')[1]
    area = state['首步可选'][0]
    if area == 'firmware':
        if public.get('源码线索数') or state.get('资料条数',{}).get('source'):
            return '已有静态源码线索。请对照作者发布说明，核对源码版本与目标板的对应关系。'
        if public.get('状态') == workspace100.NAME_ONLY:
            return '只读到了附件名称。请在作者原页核对该附件的内容说明与适用板名。'
        if public.get('状态') == workspace100.UNCONFIRMED:
            return '已读附件还不能确认源码。请核对作者说明是否另列程序仓库或成品文件。'
        if public:
            return '本次未取得可核对的源码。请在原项目附件区核对程序入口和作者标注的适用板名。'
        return '先核对现有资料有没有说明本板需要程序，缺少说明时请向作者确认。'
    if area == 'test' and state.get('现场进度',{}).get('验收异常数'):
        return '先暂停测试。把第一个异常项目的预期现象和已观察到的差异记下来。'
    ready = state.get('现场进度',{}).get('PCB可定位位号数')
    if area in ('board','bom','assembly') and not ready:
        return '先在工程树中核对目标板名，确认选择的是带焊盘的 PCB。'
    return {
        'project':'在作者原文中找版本变更说明，先确定要复刻的版号。',
        'board':'对照当前板名和作者的工程树，核实目标板与版号。',
        'fab':'按目标板名核对同版制板预览中的板框与钻孔。',
        'bom':'先核对同一块板上的物料型号和装配条件，未勾选不能证明缺货。',
        'assembly':'核对目标位号在板图上的安装面，用同型号封装图确认方向。',
        'test':'把作者描述的预期现象和已观察到的结果分开记录。',
    }[area]


def local(state, audit, reason, labels):
    problems = list(dict.fromkeys(reason_for(e) for e in audit['errors']))
    if not reason:
        reason = problems[-1] if problems else '助手未返回能对照资料的建议'
    brief = dict(reason=reason, calls=[labels[k] for k in audit['calls']], errors=problems)
    public = audit.get('public') or {}
    if public:
        brief['public100'] = public
    return dict(local=dict(kind='local', answer=reason+'，本轮已停止。',
                           action=next_action(state, public),
                           follow='原有记录保持不变。本轮不会继续请求模型。',
                           citation='', recovery101=brief))
