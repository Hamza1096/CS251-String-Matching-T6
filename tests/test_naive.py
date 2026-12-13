"""
Hand-checkable correctness test suite for Problem Model and Naïve Search.

Author: Hamza Sultan (458446) — Member 1
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Run with:
    python -m unittest tests/test_naive.py -v
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src.naive import naive_search
from src.problem_model import offset_to_line_column, reference_find_all, validate_inputs

CASES_PATH = Path(__file__).parent / "hand_checkable_cases.json"
SAMPLE_LOG_PATH = Path(__file__).parent / "sample_log_input.txt"


class TestProblemModel(unittest.TestCase):
    """Tests for input validation, reference matcher, and offset-to-line helper."""

    def test_empty_pattern_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            validate_inputs("abcdef", "")
        with self.assertRaises(ValueError):
            naive_search("abcdef", "")

    def test_non_string_inputs_raise_type_error(self) -> None:
        with self.assertRaises(TypeError):
            validate_inputs(b"abcdef", "abc")  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            validate_inputs("abcdef", None)  # type: ignore[arg-type]

    def test_offset_to_line_column(self) -> None:
        text = "line1\nline2\nline3"
        self.assertEqual(offset_to_line_column(text, 0), (1, 1))
        self.assertEqual(offset_to_line_column(text, 6), (2, 1))
        self.assertEqual(offset_to_line_column(text, 12), (3, 1))
        self.assertEqual(offset_to_line_column(text, 14), (3, 3))

    def test_offset_out_of_bounds_raises(self) -> None:
        with self.assertRaises(ValueError):
            offset_to_line_column("abc", -1)
        with self.assertRaises(ValueError):
            offset_to_line_column("abc", 4)


class TestNaiveSearchHandCheckable(unittest.TestCase):
    """Tests naive_search on all hand-checkable boundary, ordinary, and adverse cases."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))

    def test_all_hand_checkable_cases(self) -> None:
        for case in self.cases:
            with self.subTest(case=case["name"]):
                text = case["text"]
                pattern = case["pattern"]
                expected_positions = case["expected_positions"]
                expected_comparisons = case["expected_comparisons_naive"]

                result = naive_search(text, pattern)
                ref_positions = reference_find_all(text, pattern)

                self.assertEqual(result.algorithm, "naive")
                self.assertEqual(result.text_length, len(text))
                self.assertEqual(result.pattern_length, len(pattern))
                self.assertEqual(result.positions, expected_positions)
                self.assertEqual(result.positions, ref_positions)
                self.assertEqual(result.count, len(expected_positions))
                self.assertEqual(result.comparisons, expected_comparisons)

    def test_sample_log_excerpt(self) -> None:
        log_text = SAMPLE_LOG_PATH.read_text(encoding="utf-8")

        failed_pw = naive_search(log_text, "Failed password")
        self.assertEqual(failed_pw.count, 2)
        self.assertEqual(failed_pw.positions, reference_find_all(log_text, "Failed password"))
        lines = [offset_to_line_column(log_text, pos)[0] for pos in failed_pw.positions]
        self.assertEqual(lines, [2, 4])

        errors = naive_search(log_text, "ERROR")
        self.assertEqual(errors.count, 2)
        error_lines = [offset_to_line_column(log_text, pos)[0] for pos in errors.positions]
        self.assertEqual(error_lines, [3, 5])


if __name__ == "__main__":
    unittest.main()
