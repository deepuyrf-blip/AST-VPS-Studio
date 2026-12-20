"""Run in this folder with python3 -B -m unittest."""
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cues


def beat(first, last, start, end):
    return dict(first=first, last=last, hit=first, visual="A bell swings",
                camera="Insert", keys=[[start, "contact"], [end, "rebound"]])


class CueTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "timing.json"
        self.sheet = Path(tmp.name) / "map.json"
        self.source.write_text(json.dumps({"duration": 1.1, "lines": [
            {"text": "Ding Ding", "start": 0, "end": .8, "words": [
                {"word": "Ding", "start": 0, "end": .4},
                {"word": "Ding", "start": .4, "end": .8}]},
            {"text": "Bas", "start": .8, "end": 1, "words": [
                {"word": "Bas", "start": .8, "end": 1}]}]}))

    def test_generate_edit_validate_and_preserve(self):
        cues.run("init", self.source, self.sheet)
        data = json.loads(self.sheet.read_text())
        with self.assertRaises(ValueError):
            cues.run("check", self.source, self.sheet)
        planned = {**data, "beats": [beat(1, 1, 0, .35), beat(2, 2, .4, .75),
                                    beat(3, 3, .8, 1.06)]}
        self.sheet.write_text(json.dumps(planned))
        self.assertEqual(cues.run("check", self.source, self.sheet), (2, 3, 3))
        with self.assertRaises(FileExistsError):
            cues.run("init", self.source, self.sheet)
        self.source.write_text(self.source.read_text().replace("Bas", "Chup"))
        with self.assertRaises(ValueError):
            cues.run("check", self.source, self.sheet)

    def test_invalid_ranges_and_motion(self):
        data = cues.template(json.loads(self.source.read_text()))
        valid = beat(1, 2, 0, .7)
        for change in (dict(first=2), dict(first=-1), dict(last=1), dict(last=3),
                       dict(last=1.5), dict(last=0), dict(hit=0),
                       dict(hit=2, keys=[[0, "first"], [.39, "early"]]),
                       dict(camera=" "), dict(visual="TBD"), dict(keys=[]),
                       dict(keys=[[0, "a"], [0, "b"]]),
                       dict(keys=[[.2, "a"], [.1, "b"]]),
                       dict(keys=[[0, "a"], [.8, "b"]])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                cues.audit(data, [{**valid, **change}, beat(3, 3, .8, 1)])
        with self.assertRaises(ValueError):
            cues.audit(data, [valid])
        with self.assertRaisesRegex(ValueError, "line break"):
            cues.audit(data, [beat(1, 3, 0, .75)])

    def test_boolean_cannot_replace_zero_timestamp(self):
        ref = cues.template(json.loads(self.source.read_text()))
        row, *rest = ref["words"]
        bad = [*row[:3], False, row[4]]
        self.sheet.write_text(json.dumps({**ref, "words": [bad, *rest],
                              "beats": [beat(1, 2, 0, .7), beat(3, 3, .8, 1)]}))
        with self.assertRaises(ValueError):
            cues.run("check", self.source, self.sheet)

    def test_gap_and_late_opening_are_review_hints(self):
        output = StringIO()
        with redirect_stdout(output):
            cues.pacing(dict(words=[[1, 1, "A", 1.2], [2, 1, "B", 6.8]],
                             beats=[dict(hit=1), dict(hit=2)], duration=7.3))
        self.assertIn("INSPECT opening", output.getvalue())
        self.assertIn("1.20–6.80", output.getvalue())

    def test_single_frame_candidate_never_passes_the_original(self):
        shots = [dict(f=1, stop=15), dict(f=16, stop=31)]
        candidate = self.source.parent / "candidate.json"
        with self.assertRaisesRegex(ValueError, "expected 16"):
            cues.check_shots(shots, 1, candidate)
        self.assertEqual(shots[0]["stop"], 15)
        fixed = json.loads(candidate.read_text())
        self.assertEqual(cues.check_shots(fixed, 1), 30)
        with self.assertRaises(FileExistsError):
            cues.check_shots(shots, 1, candidate)

    def test_no_guess_for_missing_frames_bad_start_or_misplaced_hit(self):
        for shots in [[dict(f=1, stop=29)], [dict(f=2, stop=31)], [dict(f=1, stop=31, hit=31)],
                      [dict(f=True, stop=31)], [dict(f=1, stop=1), dict(f=1, stop=31)]]:
            with self.assertRaises(ValueError):
                cues.check_shots(shots, 1, self.sheet)
            self.assertFalse(self.sheet.exists())

    def test_malformed_timing(self):
        raw = json.loads(self.source.read_text())
        for invalid in (dict(duration=.9), dict(duration=float('nan')), dict(lines=[]),
                        dict(lines=raw["lines"][::-1])):
            with self.assertRaises(ValueError):
                cues.template({**raw, **invalid})

    def test_cli_missing_then_complete_plan(self):
        def invoke(mode):
            with patch("sys.argv", ["cues", mode, str(self.source), str(self.sheet)]):
                cues.main()
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            invoke("init")
            with self.assertRaises(SystemExit) as error:
                invoke("check")
            self.assertEqual(error.exception.code, 2)
            draft = json.loads(self.sheet.read_text())
            self.sheet.write_text(json.dumps({**draft, "beats": [
                beat(1, 2, 0, .55), beat(3, 3, .8, 1.07)]}))
            invoke("check")
        self.assertIn("2 lines, 3 words, 2 visual beats", output.getvalue())


if __name__ == "__main__":
    unittest.main()
