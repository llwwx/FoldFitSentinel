"""Regressions for shared scene."""

import json
import unittest
from pathlib import Path

from foldfitsentinel import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="shared_scene"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class SharedSceneTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("shared_scene.report"))
        self.assertEqual(data, example())

    def test_group_leak_with_disjoint_sample_ids(self):
        got = analyze(example(), ROOT)
        self.assertFalse(got["ok"])
        fit = got["details"]["fits"][0]
        self.assertEqual(fit["outside_training"], [])
        self.assertEqual(fit["evaluation_group_ids"], ["patch1"])
        self.assertEqual(got["details"]["violations"][0]["evaluation_ids"], ["patch3"])

    def test_split_overlap_and_fit_exposure_are_separate(self):
        data = example()
        data["fits"][0]["ids"] = ["patch2"]
        got = analyze(data, ROOT)
        self.assertFalse(got["ok"])
        self.assertEqual(got["details"]["fits"][0]["evaluation_group_ids"], [])
        data["fits"][0]["ids"] = ["other"]
        self.assertEqual(analyze(data, ROOT)["summary"]["violations"], 2)

    def test_reuse_across_distinct_folds_is_valid(self):
        got = analyze(dict(example("clean"), groups={"a": "X", "b": "Y", "c": "Z"}), ROOT)
        self.assertTrue(got["ok"])

    def test_reject_partial_or_invalid_groups(self):
        for groups in [
            None,
            {},
            {"patch1": "X", "patch2": "Y"},
            dict(example()["groups"], patch2=""),
        ]:
            with self.assertRaises(ValueError):
                analyze(dict(example(), groups=groups), ROOT)
