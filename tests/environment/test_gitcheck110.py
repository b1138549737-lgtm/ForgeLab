"""Exercise a disposable Git repository, never the user's real index."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools.studio64.gitcheck110 import check


@unittest.skipUnless(shutil.which("git"), "Git CLI unavailable")
class GitCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        (self.root / ".gitignore").write_bytes(b"private/\n*.key\n")
        self.git("add", ".gitignore")
        self.git("commit", "-q", "-m", "fixture")
        self.git("tag", "baseline")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgSign=false",
                        "-c", "core.hooksPath=disabled", "-c", "core.autocrlf=false", *args],
                       cwd=self.root, capture_output=True, check=True, timeout=20)

    def test_clean_and_unicode(self):
        self.assertEqual(check(self.root, clean=True), 0)
        (self.root / "中文 空格.txt").write_bytes(b"hello\n")
        with self.assertRaisesRegex(ValueError, "clean"):
            check(self.root, clean=True)
        self.git("add", ".")
        self.assertEqual(check(self.root), 1)
        self.git("commit", "-q", "-m", "change")
        self.assertEqual(check(self.root, "baseline", clean=True), 1)

    def test_forced_ignored_file_is_rejected_without_printing_name(self):
        (self.root / "private").mkdir()
        (self.root / "private" / "personal.key").write_bytes(b"fake fixture\n")
        self.git("add", "-f", "private")
        with self.assertRaisesRegex(ValueError, "1 new or changed ignored") as ctx:
            check(self.root)
        self.assertNotIn("personal", str(ctx.exception))

    def test_whitespace_and_wrong_baseline(self):
        (self.root / "sample").write_bytes(b"trailing \n")
        self.git("add", "sample")
        with self.assertRaisesRegex(ValueError, "diff"):
            check(self.root)
        with self.assertRaisesRegex(ValueError, "rev-parse"):
            check(self.root, "no-such-ref")
