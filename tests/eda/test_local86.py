from unittest import TestCase
from unittest.mock import patch
from src.eda import public_board as pb, live


class LocalConfirmation(TestCase):
    def setUp(self):
        self.target=dict(project='local',board='main',title='demo_copy',uuid='1'*32)
        self.tree=dict(project='local',title='demo_copy',items=[dict(name='main',uuid='1'*32)])
        for name, result in [('sessions',[dict(id='A')]),('identify',self.target),('invoke',self.tree)]:
            obj=patch.object(live,name,return_value=result)
            setattr(self,name,obj.start())
            self.addCleanup(obj.stop)

    def test_only_explicit(self):
        self.assertFalse(pb.local_choices('other'))
        choice,=pb.local_choices('demo - 立创开源硬件平台')
        with patch.object(pb,'export_selected') as export:
            export.assert_not_called()
            pb.read_confirmed(choice,None)
            export.assert_called_once()

    def test_changed_tab(self):
        choice,=pb.local_choices('demo')
        self.identify.return_value=dict(self.target,board='other')
        with self.assertRaises(pb.EditorProblem):
            pb.read_confirmed(choice,None)

    def test_added_board(self):
        choice,=pb.local_choices('demo')
        self.tree['items'].append(dict(name='other',uuid='2'*32))
        with self.assertRaises(pb.EditorProblem):
            pb.read_confirmed(choice,None)
