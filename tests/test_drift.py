"""The drift check must pass on this repository and fail on the mistakes it is there to catch."""
import unittest

import support
import check_drift
import seedance_api as api


class Drift(unittest.TestCase):
    def setUp(self):
        self.catalog = api.load_snapshot()
        self.readme = (support.ROOT / "README.md").read_text(encoding="utf-8")

    def problems(self, readme):
        return check_drift.check_prices(readme, self.catalog) + check_drift.check_parameters(readme, self.catalog)

    def test_repository_is_in_step(self):
        self.assertEqual(self.problems(self.readme), [])
        self.assertEqual(check_drift.check_examples(support.ROOT, self.readme, self.catalog), [])

    def test_price_change_is_reported(self):
        self.catalog["prices"]["seedance-2.5-frames"]["factors"]["resolution"]["values"]["720P"] += 1
        self.assertTrue(any("API says" in p for p in self.problems(self.readme)))

    def test_other_models_in_the_comparison_are_checked(self):
        found = self.problems(self.readme.replace("| $0.48 (720p) |", "| $0.465 (720p) |"))
        self.assertEqual(found, ["README Kling 4 comparison price: says $0.465, API says $0.48"])

    def test_reworded_price_sentence_is_not_silently_skipped(self):
        found = self.problems(self.readme.replace("credits per second", "credits each second"))
        self.assertTrue(any("could not find the credit rates" in p for p in found))

    def test_missing_and_invented_parameters(self):
        row = next(line for line in self.readme.splitlines() if line.startswith("| `end_image_url`"))
        found = self.problems(self.readme.replace(row, "| `seed` | integer | no | any | 1 |"))
        self.assertTrue(any("end_image_url is accepted" in p for p in found))
        self.assertTrue(any("seed is listed" in p for p in found))

    def test_wrong_range(self):
        found = self.problems(self.readme.replace("4 to 30 seconds", "4 to 15 seconds"))
        self.assertTrue(any("duration range does not mention 30" in p for p in found))

    def test_catalog_changes_are_named(self):
        live = api.load_snapshot()
        live["models"]["seedance-2.5"]["duration"]["max"] = 45
        self.assertEqual(check_drift.compare(self.catalog, live),
                         ["API changed at models.seedance-2.5.duration.max: was 30, now 45"])


if __name__ == "__main__":
    unittest.main()
