"""Controller tests run without OS windows, clipboard changes, threads or networking."""
import queue
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from src.ui.help_view import HelpPane


class TestConsent(unittest.TestCase):
    def test_copy_updates_redacted_preview_then_stops_before_clipboard(self):
        w=Mock()
        w.stamp=w._snapshot.return_value=("report",1)
        w.draft.get.return_value="secret=unsafe"
        w.key.get.return_value=""
        w._review=lambda:HelpPane._review(w)
        HelpPane.copy(w)
        w._set_draft.assert_called_once_with("[已隐藏]")
        w.clipboard_clear.assert_not_called()
        w.clipboard_append.assert_not_called()
        self.assertIn("尚未复制",w.note.set.call_args.args[0])

    def test_stale_report_or_unknown_draft_rejected(self):
        w=Mock()
        w.stamp=("old",1)
        w._snapshot.return_value=("new",2)
        with self.assertRaisesRegex(ValueError,"当前资料"):
            HelpPane._review(w)
        w.invalidate_context.assert_called_once()
        w.draft.get.assert_not_called()

    def test_ignored_late_and_global_timeout(self):
        w=Mock()
        w.closed=False
        other={}
        w.run={}
        HelpPane._poll(w,other)
        w._answer.assert_not_called()
        st={"start":time.monotonic()-26,"cancel":threading.Event(),"queue":queue.SimpleQueue(),"stamp":None}
        w.run=st
        w.cancel=lambda:HelpPane.cancel(w)
        HelpPane._poll(w,st)
        self.assertTrue(st["cancel"].is_set())
        self.assertIsNone(w.run)
        w._answer.assert_not_called()

    def test_running_worker_blocks_retry_after_cancel(self):
        w=Mock()
        w.run=None
        w.worker.is_alive.return_value=True
        with patch("src.ui.help_view.complete",side_effect=AssertionError):
            HelpPane._begin(w)
        w._review.assert_not_called()
        self.assertIn("不会重复",w.note.set.call_args.args[0])

    def test_author_draft_not_sent_to_service(self):
        w=Mock()
        w.run=w.worker=None
        w.target.get.return_value="作者"
        with patch("src.ui.help_view.complete",side_effect=AssertionError):
            HelpPane._begin(w)
        w._review.assert_not_called()
        self.assertIn("问 AI",w.note.set.call_args.args[0])

    def test_new_draft_stamps_report_revision(self):
        c={"report":{"overall":"UNKNOWN","input_revision":"one"}}
        stamp=HelpPane._stamp(c)
        c["report"]["input_revision"]="two"
        self.assertNotEqual(stamp,HelpPane._stamp(c))


if __name__=="__main__":
    unittest.main()
