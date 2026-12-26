"""Synthetic fixtures. Real B03 geometry is exercised by smoke_studio44.py."""
import copy
import unittest
from types import SimpleNamespace

from src.agent_lab.matrix44 import build_index, lookup, Unavailable
from src.providers.companion44 import MATRIX_PATH


def fixture():
    # Deliberately count backwards so that sorting by the text label fails.
    result=dict(points=[],netEvidence={})
    for x in range(8):
        for y in range(8):
            cx=x*30+5
            cy=y*30+60
            net={"1":"P","2":f"K{x*8+y+1}","3":"G","4":f"K{x*8+y}"}
            ref=f"LED{64-x*8-y}"
            pads=[[str(i),1,cx+a,cy+b,"RECT",5,3,90] for i,(a,b) in
                  enumerate(((-7,5),(7,5),(7,-5),(-7,-5)),1)]
            result["points"].append(dict(ref=ref,side="T",x=7+8*x,y=8*y,pads=pads,netNames=net))
            result["netEvidence"][ref]=dict(net)
    return result


class TestLampGrid(unittest.TestCase):
    def setUp(self):
        self.m=fixture()
        self.bridge=SimpleNamespace(state=dict(id=8,url="https://oshwhub.com"+MATRIX_PATH,
                                               busy=False,kit40={"boards":[{"tag":"B03"}]}),
                                    _active_export=("unused",{"B03":("private",{},[],self.m)}),
                                    _eda_data=("original",),_eda_prefix="B01-")

    def index(self):
        return build_index(self.m,"B03")

    def test_top_view_comes_from_pads_not_label_order(self):
        first=self.index()
        self.m["points"].reverse()
        self.assertEqual(first,self.index())
        self.assertEqual([first["leds"][i]["ref"] for i in (0,7,56,63)],["LED57","LED1","LED64","LED8"])
        self.assertEqual(first["leds"][0]["pads"][0][-1],64)
        self.assertEqual(first["leds"][0]["pads"][3][-1],2)

    def test_rows_allow_rounding_noise(self):
        self.m["points"][0]["x"]+=0.05
        self.m["points"][9]["pads"][0][2]+=0.02
        self.assertEqual(len(self.index()["leds"]),64)

    def test_reject_ambiguous_rows_and_missing_sites(self):
        change=[lambda m:m["points"].pop(),
                lambda m:m["points"].append(copy.deepcopy(m["points"][0])),
                lambda m:m["points"][1].update(ref="led64"),
                lambda m:m["points"][4].update(side="B"),
                lambda m:m["points"][3].update(missingBom=True),
                lambda m:m["points"][5].update(x=float("nan")),
                lambda m:m["points"][9].update(y=0)]
        for f in change:
            self.m=fixture()
            f(self.m)
            with self.assertRaises(Unavailable):
                self.index()

    def test_reject_bad_pad_shapes_and_moved_pads(self):
        for field,v in ((0,"2"),(1,2),(2,900),(3,float("inf")),(4,"ELLIPSE"),(5,-1),(6,None),(7,"zero")):
            self.m=fixture()
            self.m["points"][31]["pads"][0][field]=v
            with self.assertRaises(Unavailable):
                self.index()
        self.m=fixture()
        self.m["points"][0]["pads"],self.m["points"][1]["pads"]=self.m["points"][1]["pads"],self.m["points"][0]["pads"]
        with self.assertRaises(Unavailable):
            self.index()

    def test_missing_networks_and_name_conflicts_leave_positions_only(self):
        self.m["netEvidence"]["LED57"]["1"]="different"
        self.assertEqual(self.index()["leds"][0]["pads"][0][-2:],["",0])
        self.m.pop("netEvidence")
        self.assertTrue(all(p[-2:]==["",0] for q in self.index()["leds"] for p in q["pads"]))

    def test_identity_changes_with_the_layout(self):
        snap=self.index()["layout"]
        self.m["points"][0]["ref"]="LED700"
        self.assertNotEqual(snap,self.index()["layout"])

    def test_preview_does_not_reselect_board_or_expose_files(self):
        before=copy.deepcopy(self.bridge)
        out=lookup(self.bridge,8,"B03")
        self.assertEqual(set(out),{"leds","dx","dy","tag","layout"})
        self.assertEqual(before,self.bridge)
        self.assertNotIn("private",str(out))

    def test_project_epoch_and_selection(self):
        for number,tag in ((7,"B03"),(True,"B03"),(8,None),(8,"B01"),(8,[]),(8,"../B03")):
            self.assertIn("error",lookup(self.bridge,number,tag))
        for key,value in (("busy",True),("kit40",None),("url","https://oshwhub.com/other/other")):
            before=copy.deepcopy(self.bridge)
            self.bridge.state[key]=value
            self.assertIn("error",lookup(self.bridge,8,"B03"))
            self.bridge=before
