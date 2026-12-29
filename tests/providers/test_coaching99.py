import unittest

from src.providers import coaching99 as coach
from src.providers.planner83 import CoachPlan, validate


class CoachingTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            '项目':'Keyboard', '现场进度':{'PCB可定位位号数':51,'已标记焊接位号数':0},
            '工程分支':[{'板名':'main','用户记录':['已写入程序']}],
            '作者索引':{'P1-7':'面板数量三套'},
            '查询范围':{'project':{}, 'board':{'P1-1':'2.0 版本已更新','P1-2':'1.0版本停更'}},
            '资料工具':{}, '必查':[], '首步可选':['project'], '关联范围':{'project':['board']}
        }
        self.reads = {'progress','board','project'}
        self.plan = CoachPlan(area='project', then='board', cite='P1-1', evidence='',
                              branch='', focus='compare', author_id='', reason='2.0 已更新，1.0 停更',
                              move='核对主板版本。', observe='丝印是什么？')

    def error(self, **changes):
        return validate(self.plan.model_copy(update=changes), self.state, self.reads)

    def test_multi_source(self):
        self.assertFalse(self.error())
        self.assertEqual(len(coach.support(self.plan,self.state,self.reads)), 2)
        self.assertTrue(self.error(reason='当前板版本是7.0'))
        self.assertTrue(self.error(reason='当前板V2'))

    def test_citation_scope(self):
        self.assertTrue(self.error(author_id='P1-7'))
        self.assertTrue(self.error(cite='P1-7'))
        p = self.plan.model_copy(update={'author_id':'P1-7'})
        self.assertFalse(validate(p,self.state,self.reads,{'P1-7'}))
        p = self.plan.model_copy(update={'evidence':'P1-1'})
        self.assertEqual(coach.align(p,self.state,self.reads,set()).evidence, '')
        self.assertTrue(self.error(evidence='invented'))

    def test_no_physical_actions_or_invented_ui(self):
        self.assertFalse(self.error(reason='主板已写入程序'))
        for action in ['写入程序', '点击烧录按钮', '先上电', '去装配页打开视频', '向左安装']:
            self.assertTrue(self.error(move=action),action)
        self.assertTrue(self.error(reason='只有板名，尚无位号'))

    def test_missing_is_not_unchecked(self):
        self.state['现场进度']['未勾选组数'] = 22
        self.assertTrue(self.error(reason='还差22组'))
        self.assertFalse(self.error(reason='未勾选22组'))
        self.state['工程分支'] = []
        self.assertTrue(self.error(move='查清三块板的板名'))

    def test_names_are_not_evidence(self):
        self.state['项目'] = '3Plus'
        self.assertTrue(self.error(move='买3条排线'))
        self.state['核对位号']='FPC1'
        self.reads.add('compare')
        self.assertFalse(self.error(move='查看FPC1条目'))
        self.assertTrue(self.error(move='核对1脚顶装FPC1'))
        self.assertTrue(self.error(move='看U1的型号'))
        self.state['查询范围']['board']['P1-4'] = '排线 数量x3'
        self.assertFalse(self.error(cite='P1-4', move='核对3条排线'))

    def test_index(self):
        data = coach.index({'P1-3':'主板版本说明', 'P1-4':'https://example.org',
                            'P1-5':'V2 (oshwhub.com)', 'A4':'用户私有备注'})
        self.assertEqual(coach.search(data, '版本'), {'P1-3':'主板版本说明'})
        self.assertEqual(len(data),1)
        self.assertFalse(coach.search(data,''))
