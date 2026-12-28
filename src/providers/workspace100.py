"""Read-only workspace affordances. Neither URLs nor selectors come from a model."""
import re
from types import SimpleNamespace
from urllib.parse import urlsplit

from .library84 import public_index

PANELS = (
    {'version': '查看目标版本提示和作者原页入口'},
    {'board': '展开本地 PCB 查看板图', 'boards': '查看工程与板件'},
    {'fab': '查看嘉立创 EDA 快捷打样菜单路径，不在这里提交订单'},
    {'stock': '查看当前板的备料清单和勾选进度'},
    {'joints': '查看焊接物料组与焊盘'},
    {'program': '查看程序线索和补充源码入口，不能直接写入'},
    {'issue': '查看已标记异常的验收项', 'checks': '查看验收记录'},
)
RULES = (
    '工作区非空时调用 focus_workspace 选择最相关的一处，有 pin 优先 pin，有 issue 优先 issue，回复通过后本机才尝试显示，'
    '不要声称已执行。不要重复要求打开已有关联的工程。板图只展示当前板，不含手册或封装图。'
    '需要外部资料说清来源。缺源码且提供 check_public 时，先查再回答，仅有文件线索不证明适配。'
    '同位号对比只需定位 pin，回复不要重复型号、针数或采购数量，系统会显示两板的型号。'
    '不能操作其他应用、确认步骤、下单或操作设备。'
)


def describe(state, step, raw):
    if not isinstance(raw, list):
        return
    card = state['现场进度']
    options = {k:v for k,v in PANELS[step].items() if k in raw}
    if step in (3, 4) and 'pin' in raw:
        ref = state.get('核对位号') or card.get('当前器件', {}).get('位号')
        matched = not state.get('核对位号') or any(r['板名']==card['当前板'] for r in state.get('位号资料', []))
        if matched and ref and card.get('PCB可定位位号数') and re.fullmatch(r'[A-Z]{1,8}\d{1,5}', ref):
            options['pin'] = '在当前板定位 '+ref+' 的焊盘'
            state['定位目标'] = {'ref': ref, 'board': card['当前板']}
    if re.search('别动|不要操作|不要定位|只回答|只解释|不用打开|不要打开|别打开|不定位|不切换|不要切换|不用定位|只说|仅回答', state['问题']):
        options = {}
    state['工作区'] = options
    if step == 5 and not state['资料条数']['source'] and not re.search('离线|不要联网|别联网|只回答', state['问题']):
        state['公开补查'] = '只读当前项目公开页和最多两个源码附件。只反馈状态与计数，不上传文件。'


def lookup(snapshot, url):
    from src.agent_lab.reader import project
    pairs = list(getattr(snapshot, 'downloads84', [])[:40])
    refreshed = False
    if not pairs and isinstance(url,str) and re.fullmatch(r'https://oshwhub\.com/[\w.-]+/[\w.-]+/?', url):
        try:
            _, page = project(url)
            refreshed = True
            for link in getattr(page, 'links', [])[:100]:
                if isinstance(link,str) and link.startswith('https://image.lceda.cn/'):
                    pairs.append((urlsplit(link).path.split('/')[-1], link))
        except Exception:
            return {'状态':'公开页读取失败，已有资料保持不变'}
    result = public_index(SimpleNamespace(downloads84=pairs))
    count = len(result['source'])
    status = ('读到静态源码线索，仍需核版' if count else
              '找到附件，未确认源码' if result['attachments'] else
              '没有可直接读取的公开源码地址，请核对原项目附件区')
    return {'状态':status, '重新读取原页':refreshed, '源码线索数':count}
