"""Offline tests for the shot-list compiler and the shared request checks."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import support
import seedance_api as api
import shotlist

ROOT = support.ROOT


class ShotList(unittest.TestCase):
    def setUp(self):
        self.catalog = api.load_snapshot()
        self.spec = json.loads((ROOT / "examples/shotlists/train.json").read_text(encoding="utf-8"))

    def reject(self, pattern, spec=None):
        with self.assertRaisesRegex(api.SpecError, pattern):
            shotlist.compile_shotlist(spec or self.spec, self.catalog)

    def test_example_compiles_to_the_shipped_prompt(self):
        shipped = re.search(r'VIDEO_PROMPT = "(.*)"\n', (ROOT / "examples/python.py").read_text(encoding="utf-8")).group(1)
        body = shotlist.compile_shotlist(self.spec, self.catalog)
        self.assertEqual(body["input"]["prompt"], shipped)
        self.assertEqual((body["model"], body["input"]["duration"]), ("seedance-2.5-frames", 10))

    def test_no_start_image_uses_text_to_video(self):
        del self.spec["image_url"]
        self.spec["aspect_ratio"] = "9:16"
        self.assertEqual(shotlist.compile_shotlist(self.spec, self.catalog)["model"], "seedance-2.5")

    def test_end_frame_needs_a_start_frame(self):
        del self.spec["image_url"]
        self.spec["end_image_url"] = "https://example.com/end.jpg"
        self.reject("needs an 'image_url'")

    def test_duration_limits(self):
        for seconds in (3, 31):
            with self.subTest(seconds=seconds):
                self.reject("'duration' must be 4 to 30", {"shots": [{"seconds": seconds, "action": "a"}]})

    def test_prompt_limit(self):
        self.spec["shots"][0]["action"] = "x" * 2000
        self.reject("'prompt' must be 1 to 2000 characters")

    def test_frames_model_rejects_fixed_aspect_ratio(self):
        self.spec["aspect_ratio"] = "16:9"
        self.reject("must be one of adaptive")

    def test_typos_are_errors_not_ignored(self):
        self.spec["resolutoin"] = "480P"
        self.reject("unknown key")

    def test_bad_shots(self):
        for shots in ([], "x", [1], [{"seconds": 4.5, "action": "a"}], [{"seconds": True, "action": "a"}],
                      [{"seconds": 5, "action": " "}], [{"seconds": 5, "action": "a", "camera": "pan"}]):
            with self.subTest(shots=shots), self.assertRaises(api.SpecError):
                shotlist.compile_shotlist({"shots": shots}, self.catalog)


class Framing(unittest.TestCase):
    def test_null_framing_adds_no_words_to_the_prompt(self):
        prompt, _ = shotlist.build_prompt({"shots": [{"seconds": 5, "framing": None, "action": "x"}]})
        self.assertEqual(prompt, "Shot 1 (0-5s): x.")

    def test_framing_must_be_text(self):
        with self.assertRaisesRegex(api.SpecError, "'framing' must be text"):
            shotlist.build_prompt({"shots": [{"seconds": 5, "framing": ["wide"], "action": "x"}]})


class CommandLine(unittest.TestCase):
    def test_body_is_valid_utf8_under_a_legacy_code_page(self):
        """As when Windows redirects the output to body.json. The file starts with a BOM, as some editors save it."""
        said = 'she says "caf\u00e9, \u3053\u3093"'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "shots.json"
            path.write_text(json.dumps({"shots": [{"seconds": 5, "action": said}]}), encoding="utf-8-sig")
            run = subprocess.run([sys.executable, str(ROOT / "tools/shotlist.py"), str(path)], capture_output=True,
                                 env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(said, json.loads(run.stdout.decode("utf-8"))["input"]["prompt"])


class Pricing(unittest.TestCase):
    def setUp(self):
        self.catalog = api.load_snapshot()

    def test_price_is_rate_times_seconds_and_uses_model_defaults(self):
        rate = self.catalog["prices"]["seedance-2.5-frames"]["factors"]["resolution"]["values"]["720P"]
        self.assertEqual(api.credits(self.catalog, "seedance-2.5-frames", {}), rate * 5)

    def test_unknown_formula_is_refused(self):
        self.catalog["prices"]["seedance-2.5"]["formula"] = "base * resolution + duration"
        with self.assertRaises(api.SpecError):
            api.credits(self.catalog, "seedance-2.5", {})

    def test_money_format(self):
        self.assertEqual((api.usd(660), api.usd(30)), ("$1.98", "$0.09"))


if __name__ == "__main__":
    unittest.main()
