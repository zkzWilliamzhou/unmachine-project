import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from unmachine import envmatrix as em  # noqa: E402
from unmachine.model import VariantSpec  # noqa: E402


class MatrixTests(unittest.TestCase):
    def test_all_has_nine_distinct_factors(self):
        specs = em.select_variants("all")
        self.assertEqual(len(specs), 9)
        self.assertEqual(len({s.id for s in specs}), 9)
        self.assertEqual(len({s.factor for s in specs}), 9)

    def test_quick_is_four(self):
        self.assertEqual(len(em.select_variants("quick")), 4)

    def test_unknown_id_rejected(self):
        with self.assertRaises(ValueError):
            em.select_variants("all", include=["nope"])
        with self.assertRaises(ValueError):
            em.select_variants("all", exclude=["nope"])

    def test_baseline_injects_no_marker_variable(self):
        ambient = {"PATH": "/bin", "HOME": "/home/x", "SECRET": "value"}
        self.assertEqual(em.build_env(em.BASELINE, ambient), ambient)

    def test_each_variant_changes_only_its_declared_names(self):
        ambient = {
            "HOME": "/home/tester", "PATH": "/usr/bin", "TZ": "Asia/Shanghai",
            "LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8",
            "TMPDIR": "/tmp", "PYTHONHASHSEED": "random",
            "XDG_CONFIG_HOME": "/home/tester/.config",
            "SOME_TOKEN": "do-not-record",
        }
        for spec in em.VARIANTS:
            if spec.env_mode == "allowlist":
                continue
            delta = em.factor_delta(spec, ambient, "@EMPTY_HOME@", "@PRIVATE_TMP@")
            touched = set(delta["added"] + delta["removed"] + delta["changed"])
            declared = {k.upper() for k in spec.env_deltas}
            self.assertTrue(touched.issubset(declared),
                            "%s touched %s, declared %s" %
                            (spec.id, sorted(touched), sorted(declared)))

    def test_allowlist_removes_everything_else(self):
        ambient = {"PATH": "/bin", "HOME": "/h", "SOME_TOKEN": "value",
                   "AWS_SECRET_ACCESS_KEY": "value"}
        env = em.build_env(
            next(v for v in em.VARIANTS if v.id == "scrubbed_env"), ambient,
            "/h2", "/t2")
        self.assertNotIn("SOME_TOKEN", env)
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", env)
        self.assertEqual(env["PATH"], "/bin")

    def test_case_insensitive_set_removes_duplicate_keys(self):
        ambient = {"Path": "old", "PATH": "older"}
        spec = VariantSpec(id="x", factor="path", label="x", strength="observation",
                           cannot_establish="x", env_deltas={"PATH": "/new"})
        env = em.build_env(spec, ambient, "/h", "/t")
        self.assertEqual([v for k, v in env.items() if k.upper() == "PATH"],
                         ["/new"])

    def test_dead_proxy_is_labelled_best_effort(self):
        spec = next(v for v in em.VARIANTS if v.id == "dead_proxy")
        self.assertEqual(spec.strength, "best-effort")
        self.assertIn("not network isolation", spec.cannot_establish)

    def test_specs_leak_no_host_derived_paths(self):
        host = [os.path.expanduser("~"), os.getcwd(), tempfile.gettempdir()]
        for spec in em.VARIANTS:
            for value in spec.env_deltas.values():
                if value is None:
                    continue
                for h in host:
                    self.assertNotIn(h, value,
                                     "%s leaks host path %s" % (spec.id, h))

    def test_token_resolution(self):
        spec = next(v for v in em.VARIANTS if v.id == "private_tmp")
        env = em.build_env(spec, {"TMPDIR": "/old"}, "/home/x", "/private/tmp")
        self.assertEqual(env["TMPDIR"], "/private/tmp")
        self.assertEqual(env["TMP"], "/private/tmp")

    def test_home_variant_points_every_declared_key_into_private_dir(self):
        spec = next(v for v in em.VARIANTS if v.id == "empty_home")
        ambient = {k: "@AMBIENT@" for k in set(spec.env_deltas)}
        env = em.build_env(spec, ambient, "/private/home", "/private/tmp")
        for key in spec.env_deltas:
            self.assertTrue(env[key].startswith("/private/home"),
                            "%s resolved to %r" % (key, env[key]))


if __name__ == "__main__":
    unittest.main()
