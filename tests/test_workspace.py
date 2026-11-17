import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from unmachine.model import Limits  # noqa: E402
from unmachine.workspace import Workspace, WorkspaceError  # noqa: E402

from helpers import make_project  # noqa: E402


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unmachine-test-")
        self.project = os.path.join(self.tmp, "proj")
        make_project(self.project, {"a.txt": "hello", "sub/b.txt": "world"})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_full_copy_is_independent(self):
        ws = Workspace(self.project, Limits())
        paths = ws.make_run("full", None)
        self.assertTrue(os.path.isfile(os.path.join(paths.work, "a.txt")))
        with open(os.path.join(paths.work, "a.txt"), "a") as fh:
            fh.write("changed")
        with open(os.path.join(self.project, "a.txt")) as fh:
            self.assertEqual(fh.read(), "hello")
        ws.close()

    def test_symlink_is_copied_as_link_and_never_followed(self):
        outside = os.path.join(self.tmp, "outside.txt")
        with open(outside, "w") as fh:
            fh.write("SECRET OUTSIDE")
        os.symlink(outside, os.path.join(self.project, "link.txt"))
        ws = Workspace(self.project, Limits())
        self.assertIn("link.txt", ws.symlink_escapes)
        paths = ws.make_run("full", None)
        target = os.path.join(paths.work, "link.txt")
        self.assertTrue(os.path.islink(target))
        snap = ws.snapshot(paths.run_root)
        self.assertTrue(snap["work/link.txt"]["escapes"])
        self.assertNotIn("SECRET", repr(snap))
        ws.close()

    def test_snapshot_detects_write_to_parent_of_cwd(self):
        ws = Workspace(self.project, Limits())
        paths = ws.make_run("full", None)
        before = ws.snapshot(paths.run_root)
        with open(os.path.join(paths.run_root, "stray"), "w") as fh:
            fh.write("escaped side effect")
        diff = ws.diff(before, ws.snapshot(paths.run_root))
        self.assertIn("stray", [e.path for e in diff])
        ws.close()

    def test_diff_reports_modified_file_without_content(self):
        ws = Workspace(self.project, Limits())
        paths = ws.make_run("full", None)
        before = ws.snapshot(paths.run_root)
        with open(os.path.join(paths.work, "a.txt"), "w") as fh:
            fh.write("brand new content")
        diff = ws.diff(before, ws.snapshot(paths.run_root))
        hit = [e for e in diff if e.path == "work/a.txt"]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0].kind, "modified")
        self.assertNotIn("brand new content", repr(diff))
        ws.close()

    def test_tracked_only_excludes_untracked_file(self):
        subprocess_ok = os.system("git --version > /dev/null 2>&1")
        if subprocess_ok != 0:
            self.skipTest("git not available")
        make_project(self.project, {"tracked.txt": "yes"}, git=True)
        with open(os.path.join(self.project, "untracked.txt"), "w") as fh:
            fh.write("no")
        ws = Workspace(self.project, Limits())
        tracked = ws.tracked_paths()
        self.assertIsNotNone(tracked)
        self.assertIn("tracked.txt", tracked)
        self.assertNotIn("untracked.txt", tracked)
        paths = ws.make_run("tracked", tracked)
        self.assertTrue(os.path.isfile(os.path.join(paths.work, "tracked.txt")))
        self.assertFalse(os.path.exists(os.path.join(paths.work, "untracked.txt")))
        ws.close()

    def test_bounds_reject_oversized_tree(self):
        make_project(self.project, {})
        for i in range(12):
            with open(os.path.join(self.project, "f%d" % i), "w") as fh:
                fh.write("x")
        with self.assertRaises(WorkspaceError):
            Workspace(self.project, Limits(max_files=5))

    def test_close_only_removes_own_directories(self):
        sentinel = os.path.join(self.tmp, "keep-me.txt")
        with open(sentinel, "w") as fh:
            fh.write("stay")
        ws = Workspace(self.project, Limits())
        ws.make_run("full", None)
        errors = ws.close()
        self.assertEqual(errors, [])
        self.assertTrue(os.path.isfile(sentinel))


if __name__ == "__main__":
    unittest.main()
