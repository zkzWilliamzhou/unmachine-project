import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from helpers import home_env, invoke, invoke_json, make_project, python  # noqa: E402

QUICK = ["--matrix", "quick", "--exclude", "tracked_only", "--timeout", "15"]


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="unmachine-cli-")
        self.home = os.path.join(self.tmp, "home")
        os.mkdir(self.home)
        self.project = os.path.join(self.tmp, "proj")
        make_project(self.project, {"data.txt": "hello"})
        self.env = home_env(self.home)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, code, args=None, env=None):
        return invoke_json(list(args or QUICK) +
                           ["--project-root", self.project, "--",
                            python(), "-c", code], env_overrides=env or self.env)

    def test_home_dependency_is_diagnosed_and_confirmed(self):
        marker = os.path.join(self.home, ".unmachine_fixture")
        with open(marker, "w") as fh:
            fh.write("present")
        code = ("import os; "
                "p=os.path.join(os.path.expanduser('~'),'.unmachine_fixture'); "
                "print('present' if os.path.exists(p) else 'missing')")
        proc, data = self._run(code)
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertEqual(data["analysis"]["verdict"], "DEPENDS_ON", proc.stdout)
        factors = [d["factor"] for d in data["analysis"]["dependencies"]]
        self.assertIn("home_state", factors)
        self.assertEqual(proc.returncode, 1)

    def test_flaky_command_gets_nondeterministic_not_a_fake_cause(self):
        proc, data = self._run("import os; print(os.urandom(8).hex())")
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertEqual(data["analysis"]["verdict"], "NONDETERMINISTIC")
        self.assertEqual(data["analysis"]["dependencies"], [])
        self.assertEqual(proc.returncode, 3)

    def test_stable_command_is_scoped_hermetic(self):
        proc, data = self._run("print('stable')")
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertEqual(data["analysis"]["verdict"], "HERMETIC", proc.stdout)
        self.assertTrue(any("tested matrix" in n
                            for n in data["analysis"]["notes"]))
        self.assertEqual(proc.returncode, 0)

    def test_secret_does_not_reach_receipt(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz123456"
        code = "print('API_KEY=%s')" % secret
        proc, data = self._run(code)
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertNotIn(secret, proc.stdout)
        self.assertNotIn(secret, json.dumps(data))
        for run in data["variants"] + data["baseline"]:
            self.assertIn("[REDACTED]", run["stdout_preview"])

    def test_shell_metacharacters_stay_in_an_argument(self):
        payload = "a; echo INJECTED"
        code = "import sys; print(sys.argv[1])"
        proc = invoke(QUICK + ["--project-root", self.project, "--",
                               python(), "-c", code, payload],
                      env_overrides=self.env)
        self.assertNotIn("INJECTED\n", proc.stdout.replace(payload, ""))

    def test_parent_directory_side_effect_is_observed(self):
        proc, data = self._run("open('../stray','w').write('x')")
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        paths = [e["path"] for run in data["variants"] + data["baseline"]
                 for e in run["side_effects"]]
        self.assertIn("stray", paths)

    def test_timeout_yields_inconclusive_and_no_fake_cause(self):
        args = ["--matrix", "quick", "--exclude", "tracked_only",
                "--exclude", "empty_home", "--exclude", "frozen_path",
                "--timeout", "1"]
        proc, data = self._run("import time; time.sleep(10)", args=args)
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        self.assertEqual(data["analysis"]["verdict"], "INCONCLUSIVE")
        self.assertEqual(data["analysis"]["dependencies"], [])
        self.assertTrue(any(r["status"] == "TIMEOUT"
                            for r in data["baseline"]))

    def test_receipt_file_writes_and_verifies(self):
        out = os.path.join(self.tmp, "receipt.json")
        proc = invoke(QUICK + ["--out", out, "--project-root", self.project,
                               "--", python(), "-c", "print(1)"],
                      env_overrides=self.env)
        self.assertTrue(os.path.isfile(out), proc.stdout + proc.stderr)
        check = invoke(["--verify", out])
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        with open(out) as fh:
            obj = json.load(fh)
        obj["analysis"]["verdict"] = "DEPENDS_ON"
        with open(out, "w") as fh:
            json.dump(obj, fh)
        bad = invoke(["--verify", out])
        self.assertEqual(bad.returncode, 4)

    def test_json_output_is_only_json(self):
        proc = invoke(QUICK + ["--json", "--project-root", self.project,
                               "--", python(), "-c", "print(1)"],
                      env_overrides=self.env)
        self.assertTrue(proc.stdout.lstrip().startswith("{"))

    def test_missing_command_is_usage_error(self):
        proc = invoke([])
        self.assertEqual(proc.returncode, 64)

    def test_dead_proxy_is_never_described_as_network_isolation(self):
        args = ["--matrix", "all", "--exclude", "tracked_only",
                "--timeout", "15"]
        proc, data = self._run("print(1)", args=args)
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        spec = next(m for m in data["matrix"] if m["id"] == "dead_proxy")
        self.assertEqual(spec["strength"], "best-effort")
        self.assertIn("not network isolation", spec["cannot_establish"])

    def test_no_git_index_degrades_one_variant_not_the_whole_run(self):
        args = ["--matrix", "quick", "--timeout", "15"]
        proc, data = self._run("print('no-git')", args=args)
        self.assertIsNotNone(data, proc.stdout + proc.stderr)
        factors = [i["factor"] for i in data["analysis"]["inconclusive_factors"]]
        self.assertIn("untracked_files", factors)
        self.assertNotIn("tracked_only requires", proc.stderr)


if __name__ == "__main__":
    unittest.main()
