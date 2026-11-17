import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from helpers import home_env, invoke_json, make_project, python  # noqa: E402


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unmachine-trace-")
        self.home = os.path.join(self.tmp, "home")
        os.mkdir(self.home)
        self.project = os.path.join(self.tmp, "proj")
        make_project(self.project, {"a.txt": "x"})
        self.outside = os.path.join(self.tmp, "outside.txt")
        with open(self.outside, "w") as fh:
            fh.write("outside content")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _args(self):
        return ["--matrix", "quick", "--exclude", "tracked_only",
                "--exclude", "empty_home", "--exclude", "frozen_path",
                "--exclude", "c_locale", "--trace-python", "--timeout", "15",
                "--project-root", self.project, "--"]

    def test_hook_activates_and_records_outside_read(self):
        code = "open(%r, 'rb').read()" % self.outside
        proc, data = invoke_json(self._args() + [python(), "-c", code],
                                 env_overrides=home_env(self.home))
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertTrue(data["trace"]["enabled"])
        self.assertTrue(data["trace"]["activated"], proc.stdout)
        self.assertGreater(data["trace"]["outside_read_events"], 0)

    def test_non_python_command_reports_hook_inactive(self):
        proc, data = invoke_json(self._args() + ["/bin/true"],
                                 env_overrides=home_env(self.home))
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertTrue(data["trace"]["enabled"])
        self.assertFalse(data["trace"]["activated"])
        self.assertTrue(any("did not activate" in w
                            for w in data["warnings"]))

    def test_trace_scope_is_stated_in_receipt(self):
        proc, data = invoke_json(self._args() + [python(), "-c", "print(1)"],
                                 env_overrides=home_env(self.home))
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertIn("not subprocesses", data["trace"]["scope"])


if __name__ == "__main__":
    unittest.main()
