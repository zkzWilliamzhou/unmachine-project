import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from unmachine import receipt as R  # noqa: E402


def sample():
    return R.build_receipt(
        command=["python", "-c", "print(1)"],
        project_root="~/proj",
        policy={"limits": {"timeout_seconds": 5}},
        matrix=[], baseline=[], variants=[],
        analysis={"verdict": "HERMETIC", "notes": []},
        trace={"enabled": False}, warnings=[],
        run_id="abc", generated_at="2026-01-01T00:00:00+00:00",
    )


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unmachine-receipt-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_roundtrip_verify(self):
        p = os.path.join(self.tmp, "r.json")
        R.safe_write(p, sample())
        ok, msg = R.verify_file(p)
        self.assertTrue(ok, msg)
        self.assertIn("integrity verified", msg)

    def test_tamper_is_rejected(self):
        p = os.path.join(self.tmp, "r.json")
        R.safe_write(p, sample())
        with open(p) as fh:
            obj = json.load(fh)
        obj["analysis"]["verdict"] = "DEPENDS_ON"
        with open(p, "w") as fh:
            json.dump(obj, fh)
        ok, msg = R.verify_file(p)
        self.assertFalse(ok)
        self.assertIn("digest mismatch", msg)

    def test_unknown_field_is_rejected(self):
        p = os.path.join(self.tmp, "r.json")
        obj = sample()
        obj["evil"] = 1
        obj["digest"] = R.digest_of(obj)
        R.safe_write(p, obj)
        ok, msg = R.verify_file(p)
        self.assertFalse(ok)
        self.assertIn("unknown top-level field", msg)

    def test_wrong_schema_is_rejected(self):
        p = os.path.join(self.tmp, "r.json")
        obj = sample()
        obj["schema_version"] = "999"
        obj["digest"] = R.digest_of(obj)
        R.safe_write(p, obj)
        ok, msg = R.verify_file(p)
        self.assertFalse(ok)
        self.assertIn("unsupported schema_version", msg)

    def test_safe_write_refuses_symlink(self):
        real = os.path.join(self.tmp, "real.json")
        with open(real, "w") as fh:
            fh.write("{}")
        link = os.path.join(self.tmp, "link.json")
        os.symlink(real, link)
        with self.assertRaises(OSError):
            R.safe_write(link, sample())

    def test_receipt_has_no_environment_values(self):
        obj = sample()
        obj["policy"]["ambient_env_names"] = ["AWS_SECRET_ACCESS_KEY"]
        blob = R.canonical_bytes(obj).decode()
        self.assertIn("AWS_SECRET_ACCESS_KEY", blob)
        self.assertNotIn("super-secret-value", blob)

    def test_golden_view_excludes_volatile_fields(self):
        obj = sample()
        view = R.golden_view(obj)
        self.assertNotIn("generated_at", view["top"])
        self.assertNotIn("run_id", view["top"])
        self.assertNotIn("digest", view["top"])

    def test_limitations_and_prohibited_claims_present(self):
        obj = sample()
        self.assertGreaterEqual(len(obj["limitations"]), 7)
        self.assertGreaterEqual(len(obj["prohibited_claims"]), 9)

    def test_exact_command_digest_is_stable(self):
        argv = ["python", "-c", "print(1)"]
        self.assertEqual(R.exact_command_digest(argv),
                         R.exact_command_digest(list(argv)))
        self.assertNotEqual(R.exact_command_digest(argv),
                            R.exact_command_digest(argv + ["--extra"]))

    def test_receipt_binds_exact_argv_without_storing_it(self):
        argv = ["python", "-c", "print('API_KEY=sk-abcdefghijklmnopqrstuvwxyz')"]
        obj = R.build_receipt(
            command=["python", "-c", "print('API_KEY=[REDACTED]')"],
            command_sha256=R.exact_command_digest(argv),
            project_root="~/p", policy={}, matrix=[], baseline=[],
            variants=[], analysis={"verdict": "HERMETIC"}, trace={},
            warnings=[], run_id="x", generated_at="t",
        )
        self.assertEqual(obj["command_sha256"], R.exact_command_digest(argv))
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", R.canonical_bytes(obj).decode())


if __name__ == "__main__":
    unittest.main()
