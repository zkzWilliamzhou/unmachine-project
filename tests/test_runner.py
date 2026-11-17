import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from unmachine.model import Limits  # noqa: E402
from unmachine.runner import redact, run_once  # noqa: E402

from helpers import python  # noqa: E402


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unmachine-runner-")
        self.io = os.path.join(self.tmp, "io")
        self.cwd = os.path.join(self.tmp, "work")
        os.mkdir(self.io)
        os.mkdir(self.cwd)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, argv, limits=None, env=None):
        return run_once(argv, env or {}, self.cwd, self.io, "baseline", "none",
                        limits or Limits())

    def test_argv_never_goes_through_a_shell(self):
        payload = "hello; echo PWNED && touch /tmp/unmachine_pwned"
        out = self._run([python(), "-c", "import sys; print(sys.argv[1])",
                         payload])
        self.assertEqual(out.status, "EXITED")
        self.assertTrue(out.comparable)
        self.assertIn(payload, out.stdout_preview)
        self.assertNotIn("PWNED", out.stdout_preview.replace(payload, ""))

    def test_missing_binary_is_incomparable(self):
        out = self._run(["definitely-not-a-real-binary-xyz"])
        self.assertEqual(out.status, "SPAWN_ERROR")
        self.assertFalse(out.comparable)
        self.assertTrue(out.incomparable_reason)

    def test_timeout_terminates_and_is_incomparable(self):
        out = self._run([python(), "-c", "import time; time.sleep(10)"],
                        Limits(timeout_seconds=1.0))
        self.assertEqual(out.status, "TIMEOUT")
        self.assertFalse(out.comparable)

    def test_preview_is_capped(self):
        out = self._run([python(), "-c", "print('x'*20000)"],
                        Limits(max_preview_bytes=64))
        self.assertGreater(out.stdout_bytes, 10000)
        self.assertLessEqual(len(out.stdout_preview), 64 * 4)

    def test_output_hashes_full_stream(self):
        a = self._run([python(), "-c", "print('A'*5000)"])
        b = self._run([python(), "-c", "print('A'*5000)"])
        c = self._run([python(), "-c", "print('B'*5000)"])
        self.assertEqual(a.stdout_sha256, b.stdout_sha256)
        self.assertNotEqual(a.stdout_sha256, c.stdout_sha256)

    def test_redaction_removes_common_secret_shapes(self):
        cases = [
            "API_KEY=sk-abcdefghijklmnopqrstuvwxyz",
            "Authorization: Bearer abcdefghijklmnopqrstuvwxyz",
            "token=ghp_abcdefghijklmnopqrstuvwxyz1234",
            "AKIAIOSFODNN7EXAMPLE",
            "-----BEGIN RSA PRIVATE KEY-----",
        ]
        for raw in cases:
            scrubbed = redact(raw)
            self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", scrubbed)
            self.assertNotIn("AKIAIOSFODNN7EXAMPLE", scrubbed)
            self.assertNotIn("BEGIN RSA PRIVATE KEY", scrubbed)
            self.assertIn("[REDACTED]", scrubbed)

    def test_redaction_scrubs_home_prefix(self):
        home = os.path.expanduser("~")
        scrubbed = redact("reading " + home + "/.aws/credentials")
        self.assertNotIn(home + "/.aws", scrubbed)


if __name__ == "__main__":
    unittest.main()
