"""
Scenario catalogue and command-line scenario runner tests.

These tests verify that every edge-case and proposal scenario passes for the
naïve, KMP and Rabin–Karp algorithms on the shared reference matcher.
"""

from __future__ import annotations

import contextlib
import io
import json
import unittest

from src.run_scenarios import main as scenario_main
from src.scenarios import (
    EDGE_CASES_DIR,
    evaluate_scenario,
    evaluate_scenarios,
    get_scenario,
    list_scenarios,
)


class TestScenarioCatalogue(unittest.TestCase):
    def test_ids_are_unique_and_non_empty(self) -> None:
        scenarios = list_scenarios()
        ids = [scenario.id for scenario in scenarios]
        self.assertGreaterEqual(len(ids), 20)
        self.assertEqual(len(ids), len(set(ids)))
        for scenario in scenarios:
            self.assertTrue(scenario.name)
            self.assertTrue(scenario.description)
            self.assertTrue(scenario.category)

    def test_every_scenario_passes_for_all_algorithms(self) -> None:
        payload = evaluate_scenarios()
        summary = payload["summary"]
        self.assertTrue(summary["all_passed"], msg=f"Failed: {summary['failures']}")
        self.assertEqual(summary["total"], len(list_scenarios()))
        self.assertEqual(summary["failed"], 0)

    def test_validation_scenario_expects_value_error(self) -> None:
        entry = evaluate_scenario(get_scenario("validation_empty_pattern"))
        self.assertTrue(entry["passed"])
        for data in entry["algorithms"].values():
            self.assertTrue(data["passed"])
            self.assertIn("ValueError", data["error"])

    def test_collision_scenarios_use_configured_modulus(self) -> None:
        anagram = evaluate_scenario(get_scenario("hash_collision_anagram"))
        self.assertEqual(anagram["expected_positions"], [2])
        self.assertEqual(anagram["algorithms"]["rabin_karp"]["spurious_hits"], 1)
        self.assertTrue(anagram["passed"])

    def test_edge_case_json_files_match_catalogue(self) -> None:
        for scenario in list_scenarios():
            path = EDGE_CASES_DIR / f"{scenario.id}.json"
            self.assertTrue(path.is_file(), msg=f"Missing {path}")
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["text"], scenario.text, msg=scenario.id)
            self.assertEqual(payload["pattern"], scenario.pattern, msg=scenario.id)


class TestScenarioCommandLine(unittest.TestCase):
    def test_list_returns_zero(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(scenario_main(["--list"]), 0)
        output = buffer.getvalue()
        self.assertIn("run_scenarios.py --scenario no_match", output)
        self.assertIn("run_algorithm.py --algorithm kmp", output)

    def test_single_scenario_returns_zero(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(scenario_main(["--scenario", "overlapping_matches_alternating"]), 0)
        self.assertIn("[PASS] overlapping_matches_alternating", buffer.getvalue())

    def test_unknown_scenario_returns_one(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer):
            self.assertEqual(scenario_main(["--scenario", "does_not_exist"]), 1)
        self.assertIn("Unknown scenario id", buffer.getvalue())

    def test_category_filter_runs(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(scenario_main(["--category", "boundary", "--algorithm", "kmp"]), 0)
        self.assertIn("scenarios passed", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
