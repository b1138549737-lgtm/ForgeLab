"""Read-only workspace affordances. Neither URLs nor selectors come from a model."""
import re
from types import SimpleNamespace
from typing import NamedTuple
from urllib.parse import urlsplit

from .library84 import public_index, public_pairs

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
    '公开补查未读到时只说本次未读到，不能说作者没有提供。补查返回的线索数不是文件数量或版本号。'
    '补查有线索时核对作者发布说明与目标板，不要再叫人重查同一处。不能声称已导入或已核验。'
    '同位号对比只需定位 pin，回复不要重复型号、针数或采购数量，系统会显示两板的型号。'
    '不能操作其他应用、确认步骤、下单或操作设备。'
)
NO_PUBLIC = re.compile(r'离线|只回答|只解释|只说|仅回答|(?:只|仅)(?:用|查|看|根据|参考)?(?:本地|本机|现有|已有)|'
                       r'(?:不(?:要|用|必|许|准|允许|需要)?|别|禁止|取消)(?:再|去|自动|帮我|尝试|额外|公开|访问|从)?'
                       r'(?:联网|连网|上网|外网|搜索|访问|下载|补查|查找|公开|原页|网页|外发|上传)')
FOUND = '读到静态源码线索，仍需核版'
UNCONFIRMED = '找到附件，未确认源码'
NAME_ONLY = '仅读到附件名称，未能确认内容'
NO_ADDRESS = '没有可直接读取的公开源码地址，请核对原项目附件区'
PAGE_FAILED = '公开页读取失败，已有资料保持不变'
READ_FAILED = '公开附件读取失败'


class _PublicIndex(NamedTuple):
    key: tuple
    attachments: tuple[str,...]
    source: tuple[str,...]


def public_status(result):
    """The public tool returns only controlled status and counts, even on errors."""
    if not isinstance(result, dict):
        return {'状态':READ_FAILED}
    status = result.get('状态')
    if status not in (FOUND, UNCONFIRMED, NAME_ONLY, NO_ADDRESS, PAGE_FAILED, READ_FAILED):
        return {'状态':READ_FAILED}
    if status in (PAGE_FAILED, READ_FAILED):
        return {'状态':status}
    n = result.get('源码线索数',0)
    if type(n) is not int or not 0 <= n <= 28 or bool(n) != (status == FOUND):
        return {'状态':READ_FAILED}
    return {'状态':status,'重新读取原页':result.get('重新读取原页') is True,'源码线索数':n}


def describe(state, step, raw):
    if not isinstance(raw, list):
        return
    card = state['现场进度']
    options = {k:v for k,v in PANELS[step].items() if k in raw}
    if step in (3, 4) and 'pin' in raw:
        ref = state.get('核对位号') or card.get('当前器件', {}).get('位号') or card.get('未勾选示例', {}).get('位号')
        matched = not state.get('核对位号') or any(r['板名']==card['当前板'] for r in state.get('位号资料', []))
        if matched and ref and card.get('PCB可定位位号数') and re.fullmatch(r'[A-Z]{1,8}\d{1,5}', ref):
            options['pin'] = '在当前板定位 '+ref+' 的焊盘'
            state['定位目标'] = {'ref': ref, 'board': card['当前板']}
    if re.search('别动|不要操作|不要定位|只回答|只解释|不用打开|不要打开|别打开|不定位|不切换|不要切换|不用定位|只说|仅回答', state['问题']):
        options = {}
    if (step in (1,3,4,5,6) and state.get('目标板') and state['目标板']!=card['当前板']
            or state.get('核对位号') and not any(r['板名']==card['当前板'] for r in state.get('位号资料',[]))):
        options = {k:v for k,v in options.items() if k=='boards'}
    state['工作区'] = options
    if (step == 5 and 'firmware' in state.get('首步可选',['firmware'])
            and not state['资料条数']['source'] and not NO_PUBLIC.search(state['问题'])):
        state['公开补查'] = '只读当前项目公开页和最多两个源码附件。只反馈状态与计数，不上传文件。'


def _read_public(pairs, page_url):
    from src.agent_lab.reader import project
    refreshed = False
    if not pairs and page_url:
        try:
            _, page = project(page_url)
            refreshed = True
            for link in getattr(page, 'links', [])[:100]:
                if isinstance(link,str) and link.startswith('https://image.lceda.cn/'):
                    pairs.append((urlsplit(link).path.split('/')[-1], link))
        except Exception:
            return None,False
    return public_index(SimpleNamespace(downloads84=pairs)),refreshed


def _public_scan(snapshot, url, *, adopt=False):
    """Keep a single immutable, successful index on the live project only.

    The private field is outside project_space.FIELDS, context45 and all model
    inputs. Only explicit local adoption can read its rows. A new planning
    lookup checks the page again instead of silently using a previous result.
    """
    pairs = list((getattr(snapshot, 'downloads84', None) or [])[:40])
    page_url = url if isinstance(url,str) and re.fullmatch(r'https://oshwhub\.com/[\w.-]+/[\w.-]+/?',url) else None
    eligible = tuple(public_pairs(SimpleNamespace(downloads84=pairs)))
    key = (page_url, bool(pairs), eligible) if page_url or url is None else None
    local = getattr(snapshot,'__dict__',{})
    cache = local.get('_public101')
    if adopt and key and isinstance(cache,_PublicIndex) and cache.key==key:
        return dict(attachments=list(cache.attachments),source=list(cache.source)),False
    # An overlapping, newer lookup takes precedence over a late result.
    pending = object()
    local['_public101'] = pending
    try:
        result,refreshed = _read_public(pairs,page_url)
        if key and result and result['source'] and local.get('_public101') is pending:
            local['_public101'] = _PublicIndex(key,tuple(result['attachments']),tuple(result['source']))
        return result,refreshed
    finally:
        if local.get('_public101') is pending:
            local.pop('_public101',None)


def recover_public101(snapshot, url):
    """Local, explicit adoption of the same bounded index as the planning lookup."""
    result,_ = _public_scan(snapshot,url,adopt=True)
    return result or {'attachments':[],'source':[]}


def lookup(snapshot, url):
    result,refreshed = _public_scan(snapshot,url)
    if result is None:
        return {'状态':PAGE_FAILED}
    count = len(result['source'])
    status = (FOUND if count else UNCONFIRMED if any(r.endswith(' · 已读取') for r in result['attachments'])
              else NAME_ONLY if result['attachments'] else NO_ADDRESS)
    return {'状态':status, '重新读取原页':refreshed, '源码线索数':count}
