import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from unmachine import orchestrator, receipt as R  # noqa: E402
from helpers import make_project, python  # noqa: E402


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unmachine-session-")
        self.home = os.path.join(self.tmp, "home")
        os.mkdir(self.home)
        self.project = os.path.join(self.tmp, "proj")
        make_project(self.project, {"a.txt": "x"})
        self.ambient = dict(os.environ)
        self.ambient["HOME"] = self.home

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _session(self, **overrides):
        values = dict(
            command=[python(), "-c", "print('session')"],
            project_root=self.project, matrix="quick",
            exclude=("tracked_only",), timeout=15.0,
        )
        values.update(overrides)
        return orchestrator.Session(orchestrator.Request(**values),
                                    ambient=self.ambient)

    def test_run_returns_a_sealed_receipt(self):
        session = self._session()
        body = session.run()
        self.assertEqual(body["analysis"]["verdict"], "HERMETIC")
        self.assertTrue(body["digest"].startswith("sha256:"))
        self.assertEqual(body["digest"], R.digest_of(body))
        self.assertEqual(session.cleanup_errors, [])

    def test_injected_clock_and_run_id_are_honoured(self):
        session = orchestrator.Session(
            orchestrator.Request(
                command=[python(), "-c", "print(1)"],
                project_root=self.project, matrix="quick",
                exclude=("tracked_only",), timeout=15.0),
            ambient=self.ambient,
            clock=lambda: "2026-01-01T00:00:00+00:00",
            run_id="fixed",
        )
        body = session.run()
        self.assertEqual(body["generated_at"], "2026-01-01T00:00:00+00:00")
        self.assertEqual(body["run_id"], "fixed")

    def test_invalid_request_is_rejected(self):
        with self.assertRaises(ValueError):
            orchestrator.Session(
                orchestrator.Request(command=[python()],
                                     project_root=self.project,
                                     timeout=0),
                ambient=self.ambient)


if __name__ == "__main__":
    unittest.main()
