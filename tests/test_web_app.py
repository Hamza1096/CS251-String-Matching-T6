"""Tests for the Flask web GUI API (using Flask's test client)."""

from __future__ import annotations

import unittest

from src.scenarios import list_scenarios
from src.web_app import create_app


class TestWebApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def test_index_page_renders_scenarios_and_commands(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("Topic T6: Exact String Matching", page)
        self.assertIn("overlapping_matches_alternating", page)
        self.assertIn("run_scenarios.py --scenario no_match", page)

    def test_search_returns_all_algorithms_matching_reference(self) -> None:
        response = self.client.post(
            "/api/search",
            json={
                "text": "abababa",
                "pattern": "aba",
                "algorithm": "all",
                "base": 256,
                "modulus": 1_000_000_007,
                "measure_memory": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["all_match_reference"])
        self.assertEqual(data["reference"]["count"], 3)
        for name in ("naive", "kmp", "rabin_karp"):
            entry = data["results"][name]
            self.assertEqual(entry["positions_preview"], [0, 2, 4])
            self.assertEqual(entry["count"], 3)
            self.assertTrue(entry["passed"])
            self.assertIsNotNone(entry["peak_memory_bytes"])

    def test_search_collision_modulus_reports_spurious_hits(self) -> None:
        response = self.client.post(
            "/api/search",
            json={
                "text": "baab",
                "pattern": "ab",
                "algorithm": "rabin_karp",
                "base": 256,
                "modulus": 255,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        entry = data["results"]["rabin_karp"]
        self.assertEqual(entry["positions_preview"], [2])
        self.assertEqual(entry["spurious_hits"], 1)
        self.assertTrue(entry["passed"])

    def test_search_rejects_empty_pattern_and_unknown_algorithm(self) -> None:
        for body in (
            {"text": "abc", "pattern": "", "algorithm": "kmp"},
            {"text": "abc", "pattern": "a", "algorithm": "unknown"},
            {"text": "abc", "pattern": "a", "algorithm": "rabin_karp", "modulus": 0},
        ):
            response = self.client.post("/api/search", json=body)
            self.assertEqual(response.status_code, 400, msg=str(body))
            self.assertFalse(response.get_json()["ok"])

    def test_scenario_endpoint_runs_selected_scenario(self) -> None:
        response = self.client.post("/api/scenario", json={"id": "hash_collision_anagram"})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["passed"])
        self.assertEqual(data["expected_positions"], [2])
        self.assertEqual(data["algorithms"]["rabin_karp"]["spurious_hits"], 1)

    def test_scenario_endpoint_unknown_id_returns_404(self) -> None:
        response = self.client.post("/api/scenario", json={"id": "missing_scenario"})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["ok"])

    def test_run_all_scenarios_by_category(self) -> None:
        response = self.client.post("/api/scenarios/run-all", json={"category": "boundary"})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["summary"]["all_passed"])
        self.assertGreater(data["summary"]["total"], 0)

    def test_sample_endpoint_and_scenarios_listing(self) -> None:
        response = self.client.get("/api/sample?name=log_excerpt")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Failed password", response.get_json()["text"])
        response = self.client.get("/api/scenarios")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["scenarios"]), len(list_scenarios()))

    def test_export_edge_cases_endpoint(self) -> None:
        response = self.client.post("/api/export-edge-cases", json={})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], len(list_scenarios()))


if __name__ == "__main__":
    unittest.main()
