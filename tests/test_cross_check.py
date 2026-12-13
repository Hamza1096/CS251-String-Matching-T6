"""
Cross-Algorithm Verification Test Suite.

Author: Hamza Sultan (458446) — Member 1 (with hooks for Members 2 & 3)
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Automatically verifies that `naive_search`, `kmp_search` (Zakriya), and
`rabin_karp_search` (Aqil) all return identical starting position lists and counts
matching `reference_find_all`. Unimplemented teammate algorithms are skipped cleanly
until their modules are completed.
"""

from __future__ import annotations

import json
import random
import unittest
from pathlib import Path
from typing import Callable

from src.kmp import kmp_search
from src.naive import naive_search
from src.problem_model import SearchResult, reference_find_all
from src.rabin_karp import rabin_karp_search

CASES_PATH = Path(__file__).parent / "hand_checkable_cases.json"

ALGORITHM_FUNCS: list[tuple[str, Callable[[str, str], SearchResult]]] = [
    ("naive", naive_search),
    ("kmp", kmp_search),
    ("rabin_karp", rabin_karp_search),
]


class TestCrossAlgorithmConsistency(unittest.TestCase):
    """Cross-checks all implemented algorithms against the trusted reference."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.hand_cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))

    def _check_algorithm(self, name: str, fn: Callable[[str, str], SearchResult]) -> None:
        # 1. Hand-checkable cases
        for case in self.hand_cases:
            text = case["text"]
            pattern = case["pattern"]
            expected = reference_find_all(text, pattern)
            try:
                result = fn(text, pattern)
            except NotImplementedError as exc:
                self.skipTest(f"{name} not implemented yet: {exc}")
                return
            self.assertEqual(
                result.positions,
                expected,
                msg=f"{name} failed on hand-checkable case '{case['name']}'",
            )
            self.assertEqual(result.count, len(expected))

        # 2. Seeded random stress cases (small alphabet -> frequent overlapping matches)
        rng = random.Random(42)
        for idx in range(25):
            n = rng.randint(50, 300)
            m = rng.randint(1, 8)
            text = "".join(rng.choice("ab") for _ in range(n))
            pattern = "".join(rng.choice("ab") for _ in range(m))
            expected = reference_find_all(text, pattern)
            result = fn(text, pattern)
            self.assertEqual(
                result.positions,
                expected,
                msg=f"{name} failed on random small-alphabet case #{idx}",
            )
            self.assertEqual(result.count, len(expected))

    def test_naive_matches_reference(self) -> None:
        self._check_algorithm("naive", naive_search)

    def test_kmp_matches_reference(self) -> None:
        # Activates automatically once Zakriya implements src/kmp.py
        self._check_algorithm("kmp", kmp_search)

    def test_rabin_karp_matches_reference(self) -> None:
        # Activates automatically once Aqil implements src/rabin_karp.py
        self._check_algorithm("rabin_karp", rabin_karp_search)


if __name__ == "__main__":
    unittest.main()
