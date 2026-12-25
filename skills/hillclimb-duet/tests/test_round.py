#!/usr/bin/env python3
"""Tests for round.py, on fake pictures and fake verdicts. No model is called."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "round.py"
spec = importlib.util.spec_from_file_location("duet_round", SCRIPT)
duet = importlib.util.module_from_spec(spec)
spec.loader.exec_module(duet)


def defect(number):
    return {"id": f"D{number}", "aspect": "A1", "where": "w", "wrong": "x", "fix": "f", "closed_when": "c"}


class RoundTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "work"
        self.item = self.root / "item"
        temp = Path(folder.name) / "temp"
        temp.mkdir()
        patch = mock.patch.object(tempfile, "tempdir", str(temp))
        patch.start()
        self.addCleanup(patch.stop)
        self.ok("init", "--critic", "fable", "--via", "agent")
        (self.root / "rubric.md").write_text("## A1 Shape\n")
        self.anchor("weak", "weak")
        self.anchor("strong", "strong")
        for number in range(9):
            self.version(f"v{number}")

    def run_script(self, command, *args):
        out = io.StringIO()
        code = 0
        with mock.patch.object(sys, "argv", ["round.py", command, str(self.item), *map(str, args)]):
            with contextlib.redirect_stdout(out):
                try:
                    duet.main()
                except SystemExit as stop:
                    code = stop.code
        return code, out.getvalue()

    def ok(self, *args):
        code, out = self.run_script(*args)
        self.assertEqual(code, 0, out)
        return out

    def refused(self, *args):
        code, out = self.run_script(*args)
        self.assertEqual(code, 1, out)
        return out

    def anchor(self, name, text):
        (self.root / "anchors" / f"{name}.png").write_text(text)

    def version(self, name):
        folder = self.item / "versions" / name
        folder.mkdir()
        (folder / "front.png").write_text(name)

    def own(self, number, count=2):
        conditions = {f"D{i}": {"met": True, "evidence": "e"} for i in range(1, count + 1)}
        duet.save(self.item / "own" / f"r{number}.json", {"scores": {"A1": 5}, "conditions": conditions})

    def first_round(self):
        self.own(1)
        self.ok("build", 1, "--current", "v0")
        duet.save(self.item / "r1" / "first" / "verdict.json",
                  {"model": "claude-fable", "scores": {"A1": 4}, "defects": [defect(1), defect(2)], "preserve": ["p"]})
        self.ok("check", 1)

    def build_later(self, number):
        self.own(number)
        return self.ok("build", number, "--previous", f"v{number - 2}", "--current", f"v{number - 1}")

    def blind_folder(self, built):
        """The blind folder is the last path that build prints."""
        return Path([line for line in built.splitlines() if line.startswith("built ")][-1][len("built "):])

    def answer(self, number, built, statuses):
        score = 10 if set(statuses) == {"closed"} else 6
        duet.save(self.item / f"r{number}" / "memory" / "verdict.json",
                  {"model": "claude-fable", "scores": {"A1": score},
                   "items": [{"id": f"D{i}", "status": status} for i, status in enumerate(statuses, 1)]})
        duet.save(self.blind_folder(built) / "verdict.json",
                  {"model": "claude-fable", "scores": {"X": {"A1": 5}, "Y": {"A1": 6}}, "better": "Y", "sure": "low"})

    def later_round(self, number, *statuses):
        built = self.build_later(number)
        self.answer(number, built, statuses)
        return self.ok("check", number)

    def test_two_rounds_from_list_to_table(self):
        self.first_round()
        self.assertIn("2 closed", self.later_round(2, "closed", "closed"))
        self.assertIn("won" if json.loads((self.item / "keys" / "r2.json").read_text())["new"] == "Y" else "LOST",
                      self.ok("reveal", 2))
        self.assertIn("R2: 2 of 2 closed", self.ok("table"))


    def test_a_failed_build_can_run_again(self):
        (self.root / "anchors" / "weak.png").unlink()
        self.own(1)
        self.assertIn("two anchors", self.refused("build", 1, "--current", "v0"))
        self.anchor("weak", "weak")
        self.first_round()
        self.own(2)
        self.assertIn("v99 is missing", self.refused("build", 2, "--previous", "v0", "--current", "v99"))
        self.assertIn("v98 is missing", self.refused("build", 2, "--previous", "v98", "--current", "v99"))
        self.later_round(2, "closed", "open")


    def test_blind_folder_is_away_from_the_answer(self):
        self.first_round()
        built = self.build_later(2)
        blind = self.blind_folder(built)
        self.assertNotIn(self.root.resolve(), blind.resolve().parents)
        self.assertEqual({path.name for path in blind.iterdir()}, {"rubric.md", "anchors", "X", "Y"})
        self.assertEqual([path.name for path in blind.parent.iterdir()], ["blind"])
        self.answer(2, built, ["closed", "open"])
        self.refused("reveal", 2)
        self.ok("check", 2)
        self.assertFalse(blind.parent.exists())
        self.ok("reveal", 2)
        self.ok("check", 2)

    def test_a_touched_blind_folder_spoils_the_round(self):
        self.first_round()
        built = self.build_later(2)
        self.answer(2, built, ["closed", "open"])
        (self.blind_folder(built) / "extra.md").write_text("x")
        self.assertIn("extra.md: the round is spoiled", self.refused("check", 2))


    def test_x_is_always_created_first(self):
        self.first_round()
        self.own(2)
        for new in "XY":
            made = []
            copy = duet.copy_version
            with mock.patch.object(duet.secrets, "choice", return_value=new), \
                    mock.patch.object(duet, "copy_version", lambda i, v, to: (made.append(to.name), copy(i, v, to))):
                built = self.ok("build", 2, "--previous", "v0", "--current", "v1")
            self.assertEqual(made[-2:], ["X", "Y"])
            self.assertEqual((self.blind_folder(built) / new / "front.png").read_text(), "v1")
            duet.shutil.rmtree(self.item / "r2")


    def test_rubric_and_anchors_are_frozen(self):
        self.first_round()
        self.own(2)
        build = ("build", 2, "--previous", "v0", "--current", "v1")
        self.anchor("weak", "softer")
        self.assertIn("anchors/weak.png changed", self.refused(*build))
        self.anchor("weak", "weak")
        self.anchor("third", "third")
        self.assertIn("anchors/third.png changed", self.refused(*build))
        (self.root / "anchors" / "third.png").unlink()
        (self.root / "rubric.md").write_text("## A1 Shape\nsofter\n")
        self.assertIn("rubric.md changed", self.refused(*build))
        (self.root / "rubric.md").write_text("## A1 Shape\n")
        self.ok(*build)


    def test_check_says_when_to_stop(self):
        self.first_round()
        self.assertNotIn("STALLED", self.later_round(2, "open", "open"))
        self.assertIn("STALLED", self.later_round(3, "partial", "open"))
        fourth = self.later_round(4, "closed", "open")
        self.assertNotIn("STALLED", fourth)
        self.assertIn("CAP", fourth)

    def test_add_takes_the_shape_of_the_list_once(self):
        self.first_round()
        extra = self.root / "extra.json"
        duet.save(extra, {"defects": [defect(3)]})
        self.assertIn("the list has 3", self.ok("add", extra))
        duet.save(extra, [defect(4)])
        self.assertIn("happens once", self.refused("add", extra))

    def test_add_takes_a_bare_array(self):
        self.first_round()
        extra = self.root / "extra.json"
        duet.save(extra, [defect(3)])
        self.assertIn("the list has 3", self.ok("add", extra))


if __name__ == "__main__":
    unittest.main()
