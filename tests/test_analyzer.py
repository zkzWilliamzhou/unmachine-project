import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from unmachine import DEPENDS_ON, HERMETIC, INCONCLUSIVE, NONDETERMINISTIC  # noqa: E402
from unmachine import analyzer  # noqa: E402
from helpers import fake_outcome  # noqa: E402


class AnalyzerTests(unittest.TestCase):
    def test_flaky_baseline_never_names_a_cause(self):
        b1 = fake_outcome(out="h1")
        b2 = fake_outcome(out="h2")
        v = fake_outcome("empty_home", "home_state", out="h9")
        r = analyzer.analyze([b1, b2], [v], {})
        self.assertEqual(r["verdict"], NONDETERMINISTIC)
        self.assertEqual(r["dependencies"], [])
        self.assertFalse(r["baseline_stable"])

    def test_candidate_without_confirmation_is_inconclusive(self):
        b = [fake_outcome(), fake_outcome()]
        v = fake_outcome("empty_home", "home_state", out="h9")
        r = analyzer.analyze(b, [v], {})
        self.assertEqual(r["verdict"], INCONCLUSIVE)
        self.assertEqual(r["dependencies"], [])
        self.assertEqual(len(r["inconclusive_factors"]), 1)

    def test_repeated_effect_becomes_dependency(self):
        b = [fake_outcome(), fake_outcome()]
        v = fake_outcome("empty_home", "home_state", out="h9")
        again = fake_outcome("empty_home", "home_state", out="h9")
        r = analyzer.analyze(b, [v], {"empty_home": again})
        self.assertEqual(r["verdict"], DEPENDS_ON)
        self.assertEqual([d["factor"] for d in r["dependencies"]], ["home_state"])
        self.assertEqual(r["candidates"], [])

    def test_effect_that_does_not_repeat_is_inconclusive(self):
        b = [fake_outcome(), fake_outcome()]
        v = fake_outcome("empty_home", "home_state", out="h9")
        again = fake_outcome("empty_home", "home_state", out="h0")
        r = analyzer.analyze(b, [v], {"empty_home": again})
        self.assertEqual(r["verdict"], INCONCLUSIVE)
        self.assertEqual(r["dependencies"], [])

    def test_incomparable_variant_is_not_a_dependency(self):
        b = [fake_outcome(), fake_outcome()]
        v = fake_outcome("sleep", "timeout_factor", status="TIMEOUT",
                         comparable=False, reason="wall clock timeout")
        r = analyzer.analyze(b, [v], {})
        self.assertEqual(r["verdict"], INCONCLUSIVE)
        self.assertEqual(r["dependencies"], [])
        self.assertEqual(r["inconclusive_factors"][0]["factor"],
                         "timeout_factor")

    def test_incomparable_baseline_blocks_attribution(self):
        b = [fake_outcome(), fake_outcome(status="TIMEOUT", comparable=False)]
        r = analyzer.analyze(b, [], {})
        self.assertEqual(r["verdict"], INCONCLUSIVE)

    def test_multiple_dependencies_stay_a_set(self):
        b = [fake_outcome(), fake_outcome()]
        v1 = fake_outcome("a", "home_state", out="h1")
        v2 = fake_outcome("b", "locale", out="h2")
        r = analyzer.analyze(b, [v1, v2],
                             {"a": fake_outcome("a", "home_state", out="h1"),
                              "b": fake_outcome("b", "locale", out="h2")})
        self.assertEqual(r["verdict"], DEPENDS_ON)
        self.assertEqual(len(r["dependencies"]), 2)
        self.assertTrue(any("multiple factors" in n for n in r["notes"]))

    def test_hermetic_includes_scope_language(self):
        b = [fake_outcome(), fake_outcome()]
        v = fake_outcome("empty_home", "home_state")
        r = analyzer.analyze(b, [v], {})
        self.assertEqual(r["verdict"], HERMETIC)
        self.assertTrue(any("tested matrix" in n for n in r["notes"]))

    def test_side_effect_change_is_part_of_signature(self):
        b = [fake_outcome(), fake_outcome()]
        v = fake_outcome("w", "write", effects=[("stray", "added")])
        self.assertEqual(analyzer.candidate_ids(b, [v]), ["w"])
        r = analyzer.analyze(b, [v], {})
        self.assertEqual(r["verdict"], INCONCLUSIVE)
        self.assertEqual(r["inconclusive_factors"][0]["factor"], "write")


if __name__ == "__main__":
    unittest.main()
