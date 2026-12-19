"""
Case study, CLI loading and plotting tests.

Author: Aqil Ahmad (454880) — Member 3
"""

from __future__ import annotations

import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

from src.case_study import LineIndex, byte_offsets, can_self_overlap, run_case_study
from src.log_generator import CASE_STUDY_PATTERNS, generate_log
from src.plot_results import REQUIRED_COLUMNS, generate_plots, load_rows
from src.problem_model import offset_to_line_column, reference_find_all
from src.run_algorithm import load_input


class TempDirTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name)


class TestCaseStudy(TempDirTest):
    def test_line_index_matches_problem_model_helper(self) -> None:
        text = "ab\n\ncd\nefg\n"
        index = LineIndex(text)
        for offset in range(len(text) + 1):
            self.assertEqual(index.locate(offset), offset_to_line_column(text, offset))

    def test_byte_offsets_and_overlap_detection(self) -> None:
        self.assertEqual(byte_offsets("é€ab", [1, 2]), [2, 5])
        self.assertTrue(can_self_overlap("aba"))
        self.assertFalse(can_self_overlap("ERROR "))

    def test_generator_is_deterministic_and_truth_is_correct(self) -> None:
        log = generate_log(lines=500, seed=3)
        self.assertEqual(log, generate_log(lines=500, seed=3))
        index = LineIndex(log.text)
        for pattern in CASE_STUDY_PATTERNS:
            found = [index.locate(p)[0] for p in reference_find_all(log.text, pattern)]
            self.assertEqual(found, log.planted_lines[pattern], msg=pattern)

    def test_end_to_end(self) -> None:
        passed = run_case_study(output_dir=self.tmp, lines=300, data_path=self.tmp / "log.txt")
        self.assertTrue(passed)
        for name in ("case_study.json", "case_study_matches.csv", "case_study_summary.md"):
            self.assertTrue((self.tmp / name).is_file(), name)


class TestInputLoading(TempDirTest):
    def test_crlf_offsets_are_preserved(self) -> None:
        path = self.tmp / "crlf.log"
        path.write_bytes(b"one\r\ntwo\r\n")
        text, _ = load_input(path, "two", None)
        self.assertEqual(text.find("two"), 5)

    def test_pattern_file_newline_is_ignored(self) -> None:
        log, pattern_file = self.tmp / "a.log", self.tmp / "p.txt"
        log.write_bytes(b"x ERROR y\n")
        pattern_file.write_bytes(b"ERROR\r\n")
        self.assertEqual(load_input(log, None, pattern_file)[1], "ERROR")


@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib not installed")
class TestPlotting(TempDirTest):
    """Uses made-up rows in a temporary folder to exercise the drawing code."""

    def write_csv(self, rows: list[list]) -> Path:
        path = self.tmp / "experiments.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(REQUIRED_COLUMNS)
            writer.writerows(rows)
        return path

    def test_all_figures_are_written(self) -> None:
        rows = []
        for family in ("random", "adverse"):
            for n in (100, 1000):
                for algorithm, modulus in (("naive", ""), ("kmp", ""),
                                           ("rabin_karp", 11), ("rabin_karp", 101)):
                    rows.append([family, algorithm, n, 4, "absent", modulus, 1.5, n, 0, 512])
        written = generate_plots(self.write_csv(rows), self.tmp)
        self.assertEqual(len(written), 5)

    def test_duplicate_configuration_is_rejected(self) -> None:
        row = ["random", "naive", 10, 2, "absent", "", 1, 1, 0, 1]
        with self.assertRaises(ValueError):
            load_rows(self.write_csv([row, row]))


if __name__ == "__main__":
    unittest.main()
