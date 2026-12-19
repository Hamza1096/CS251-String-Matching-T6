"""
KMP correctness tests: LPS array, boundaries, overlapping matches, counting.

Author: Zakriya Mansoor (458368) — Member 2
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Run with:
    python -m unittest tests/test_kmp.py -v
"""

from __future__ import annotations

import json
import random
import unittest
from pathlib import Path

from src.kmp import compute_lps, kmp_search
from src.problem_model import offset_to_line_column, reference_find_all

CASES_PATH = Path(__file__).parent / "hand_checkable_cases.json"
SAMPLE_LOG_PATH = Path(__file__).parent / "sample_log_input.txt"


class TestComputeLps(unittest.TestCase):
    def test_known_lps_values(self) -> None:
        self.assertEqual(compute_lps("ababaca"), [0, 0, 1, 2, 3, 0, 1])
        self.assertEqual(compute_lps("aaaa"), [0, 1, 2, 3])
        self.assertEqual(compute_lps("abacabad"), [0, 0, 1, 0, 1, 2, 3, 0])
        self.assertEqual(compute_lps("abcde"), [0, 0, 0, 0, 0])

    def test_single_character_and_empty_pattern(self) -> None:
        self.assertEqual(compute_lps("a"), [0])
        self.assertEqual(compute_lps(""), [])

    def test_every_entry_is_a_valid_border_length(self) -> None:
        for pattern in ("aabaaab", "mississippi", "abcabcabd", "zzzzzz"):
            lps = compute_lps(pattern)
            self.assertEqual(len(lps), len(pattern))
            for q, length in enumerate(lps):
                self.assertGreaterEqual(length, 0)
                self.assertLessEqual(length, q)
                if length:
                    # Prefix of length `length` equals suffix ending at q.
                    self.assertEqual(pattern[:length], pattern[q - length + 1 : q + 1])


class TestKmpSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))

    def test_all_hand_checkable_cases(self) -> None:
        for case in self.cases:
            with self.subTest(case=case["name"]):
                text = case["text"]
                pattern = case["pattern"]
                expected = case["expected_positions"]
                result = kmp_search(text, pattern)

                self.assertEqual(result.algorithm, "kmp")
                self.assertEqual(result.text_length, len(text))
                self.assertEqual(result.pattern_length, len(pattern))
                self.assertEqual(result.positions, expected)
                self.assertEqual(result.positions, reference_find_all(text, pattern))
                self.assertEqual(result.count, len(expected))

    def test_overlapping_and_single_character_patterns(self) -> None:
        self.assertEqual(kmp_search("aaaaa", "aa").positions, [0, 1, 2, 3])
        self.assertEqual(kmp_search("banana", "ana").positions, [1, 3])
        self.assertEqual(kmp_search("banana", "a").positions, [1, 3, 5])

    def test_m_greater_than_n_returns_empty_without_comparisons(self) -> None:
        result = kmp_search("abc", "abcdef")
        self.assertEqual(result.positions, [])
        self.assertEqual(result.count, 0)
        self.assertEqual(result.comparisons, 0)

    def test_sample_log_excerpt(self) -> None:
        log_text = SAMPLE_LOG_PATH.read_text(encoding="utf-8")
        failed_pw = kmp_search(log_text, "Failed password")
        self.assertEqual(failed_pw.count, 2)
        lines = [offset_to_line_column(log_text, pos)[0] for pos in failed_pw.positions]
        self.assertEqual(lines, [2, 4])

    def test_matches_reference_on_random_texts(self) -> None:
        rng = random.Random(123)
        alphabets = ("ab", "abcd", "abc def\n", "é€😀xyz", "abcdeABCDE")
        for alphabet in alphabets:
            for _ in range(80):
                n = rng.randint(0, 120)
                m = rng.randint(1, 12)
                text = "".join(rng.choice(alphabet) for _ in range(n))
                pattern = "".join(rng.choice(alphabet) for _ in range(m))
                result = kmp_search(text, pattern)
                self.assertEqual(result.positions, reference_find_all(text, pattern))
                self.assertEqual(result.count, len(result.positions))

    def test_comparisons_stay_linear_on_adverse_input(self) -> None:
        # Naive search performs O(n * m) comparisons here; KMP must stay O(n + m).
        n, m = 2000, 50
        text = "a" * n
        pattern = "a" * (m - 1) + "b"
        result = kmp_search(text, pattern)
        self.assertEqual(result.positions, [])
        self.assertLessEqual(result.comparisons, 2 * n + 2 * m)

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            kmp_search("abc", "")
        with self.assertRaises(TypeError):
            kmp_search(b"abc", "a")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
