"""Offline regression tests. All observations and QA records here are synthetic."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import learn


def sample(name="alpha", **overrides):
    return {**dict(series="demo", video=name, seen="2026-01-05", source="studio-screen",
                   age_h=48, window_h=48, stayed=63.5, duration_s=48), **overrides}


class Feedback(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = learn.database(self.root)
        self.addCleanup(self.db.close)

    def test_private_records_deduplicate_and_no_invented_metrics(self):
        row = sample(views=1200, likes=12, age_h=16, window_h=None, approx=["age_h", "views"])
        learn.observe(self.db, row)
        self.assertEqual(learn.observe(self.db, row), "already recorded")
        self.assertEqual(len(learn.observations(self.db, "demo")), 1)
        self.assertFalse(learn.observations(self.db, "other"))
        text = learn.brief(self.db, "demo")
        self.assertIn("APV pending", text)
        self.assertIn("~1.00%", text)
        self.assertIn("No comparable", text)

    def test_updates_are_separate_and_corrected_source_is_preserved(self):
        learn.observe(self.db, sample(age_h=16, window_h=None))
        learn.observe(self.db, sample())
        with self.assertRaises(ValueError):
            learn.observe(self.db, sample(at30=52))
        learn.observe(self.db, sample(at30=52), correct=True)
        self.assertEqual(len(learn.observations(self.db, "demo")), 2)
        self.assertEqual(self.db.execute("SELECT count(*) FROM snapshots").fetchone()[0], 3)
        self.assertIn("at30 52%", learn.brief(self.db, "demo"))

    def test_bad_inputs_and_replays(self):
        for bad in [dict(stayed=103), dict(swiped=50), dict(views=True), dict(age_h=16),
                    dict(approx=["age_h"]), dict(account="private"), dict(apv=float("nan")),
                    dict(feed=98, search=7), dict(at30=45, duration_s=25),
                    dict(test="opening", reference="alpha"), dict(countries={"USA":25})]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                learn.validate(sample(**bad))
        learn.validate(sample(apv=142.7, countries={"IN":43.5, "US":3.4}))

    def test_different_age_duration_or_missing_metric_never_compared(self):
        baseline = sample()
        for bad in [dict(duration_s=80), dict(stayed=None), dict(age_h=24, window_h=24),
                    dict(window_h=None), dict(series="another"), dict(duration_s=None)]:
            trial = sample("beta", test="opening", reference="alpha", **bad)
            self.assertEqual(learn.pairs([baseline, trial]), {})

    def test_independent_pairs_and_repeated_decline(self):
        for i in range(3):
            learn.observe(self.db, sample(f"a-{i}"))
            learn.observe(self.db, sample(f"b-{i}", test="opening", reference=f"a-{i}", stayed=58.5))
        learn.observe(self.db, sample("copy", test="opening", reference="a-0", stayed=79))
        result = learn.brief(self.db, "demo")
        self.assertIn("3 pairs, median stayed -5.0 pp", result)
        self.assertIn("repeated decline", result)
        self.assertNotIn("positive signal", result)

    def test_new_evidence_changes_the_suggestion_and_conflicts_are_retained(self):
        for i in range(3):
            learn.observe(self.db, sample(f"base-{i}", at30=53))
            learn.observe(self.db, sample(f"try-{i}", test="opening", reference=f"base-{i}", stayed=70))
        result = learn.brief(self.db, "demo")
        self.assertIn("positive signal", result)
        self.assertIn("next test (at30)", result)
        learn.observe(self.db, sample("base-3"))
        learn.observe(self.db, sample("try-3", test="opening", reference="base-3", stayed=50))
        self.assertIn("mixed or insufficient", learn.brief(self.db, "demo"))

    def test_longer_watch_and_lower_apv_are_distinct(self):
        learn.observe(self.db, sample(duration_s=90, apv=50, avd_s=45))
        learn.observe(self.db, sample("beta", test="duration", reference="alpha",
                                      duration_s=40, apv=80, avd_s=32))
        result = learn.brief(self.db, "demo")
        self.assertIn("trade-off", result)
        self.assertIn("AVD change -13.0s", result)

    def make_review(self):
        for name in ["forward", "reverse", "contact"]:
            (self.root / name).write_text(f"abc123\nTest report: {name}")
        self.master = self.root / "synthetic-bytes"
        self.master.write_bytes(b"file-identity-test")
        (self.root / "export").write_text("abc123\n" + sha256(self.master.read_bytes()).hexdigest())
        self.record = dict(project="trial", revision="abc123", series="demo", prevent="contact",
                           experiment=dict(change="angle", baseline="wide", measure="owner visible"),
                           reads=dict(method="two-full-reads", forward="forward", reverse="reverse"),
                           issues=[dict(stage="render", kind="contact", at="frame 20", problem="gap",
                                        change="adjust hand", recheck="grip for 6 frames", status="fixed",
                                        checked_on="abc123", evidence="contact")],
                           export=dict(report="export", decoded=True, inspected=True, listening="unverified",
                                       result="grip visible"))

    def gate(self, stage="render", revision="abc123"):
        path = self.root / "review.json"
        path.write_text(json.dumps(self.record))
        return learn.gate_review(self.db, stage, path, revision, learn.PREVENT, self.master)

    def test_incomplete_or_stale_reads_are_blocked(self):
        self.make_review()
        with self.assertRaisesRegex(ValueError, "Wrong revision"):
            self.gate(revision="abc456")
        self.record["reads"]["method"] = "automated"
        with self.assertRaisesRegex(ValueError, "Automated"):
            self.gate()
        self.make_review()
        self.record["reads"]["reverse"] = "forward"
        with self.assertRaisesRegex(ValueError, "identical"):
            self.gate()
        self.make_review()
        (self.root / "reverse").write_text("abc1234\nwrong version")
        with self.assertRaisesRegex(ValueError, "revision"):
            self.gate()

    def test_open_issue_requires_fix_and_current_recheck(self):
        self.make_review()
        issue = self.record["issues"][0]
        for status, revision in [("open", "abc123"), ("fixed", "abc999")]:
            issue.update(status=status, checked_on=revision)
            with self.assertRaisesRegex(ValueError, "Unresolved"):
                self.gate()
        issue.update(checked_on="abc123")
        self.gate()
        self.assertNotIn("Prevent contact", learn.brief(self.db, "demo"))
        self.assertIn("unverified listening", self.gate("delivery"))
        self.gate("delivery")
        self.assertIn("Prevent contact (1 reviewed", learn.brief(self.db, "demo"))

    def test_export_needs_matching_reviews_and_identical_bytes(self):
        self.make_review()
        with self.assertRaisesRegex(ValueError, "matching render"):
            self.gate("delivery")
        self.gate()
        self.master.write_bytes(b"different file")
        with self.assertRaisesRegex(ValueError, "differs"):
            self.gate("delivery")
        self.make_review()
        (self.root / "forward").write_text("abc123\nchanged evidence")
        with self.assertRaisesRegex(ValueError, "matching render"):
            self.gate("delivery")


if __name__ == "__main__":
    unittest.main()
