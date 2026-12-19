"""
Case Study: Searching Server/Application Logs.

Author: Aqil Ahmad (454880) — Member 3
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Usage (from the project root):
    python -m src.case_study                     # seeded synthetic log
    python -m src.case_study --log server.log --pattern "Failed password" --pattern ERROR

The whole log file is one text T and each search term is one pattern P. Every
algorithm's positions are validated against:
    1. `reference_find_all` (Python str.find loop),
    2. `grep -b -o` byte offsets,
    3. the generator's planted line numbers (synthetic log only),
    4. a hand-checked excerpt (tests/sample_log_input.txt).
An algorithm that is not implemented yet is reported as such and skipped.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import shutil
import subprocess
import sys
from bisect import bisect_right
from collections import Counter
from pathlib import Path
from typing import Callable, Optional

from src.kmp import kmp_search
from src.log_generator import (
    CASE_STUDY_PATTERNS,
    DEFAULT_LINES,
    DEFAULT_SEED,
    OFFICE_IP,
    GeneratedLog,
    generate_log,
)
from src.naive import naive_search
from src.problem_model import SearchResult, reference_find_all
from src.rabin_karp import rabin_karp_search
from src.run_algorithm import read_text_exact

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG_PATH = ROOT / "data" / "server_log.txt"
EXCERPT_PATH = ROOT / "tests" / "sample_log_input.txt"
DEFAULT_OUTPUT_DIR = ROOT / "results"

# Line numbers read directly from tests/sample_log_input.txt, not computed by a search.
EXCERPT_EXPECTED_LINES = {
    "Failed password": [2, 4],
    "10.0.0.5": [2, 4],
    "ERROR": [3, 5],
    "kernel panic": [],
}

ALGORITHMS: dict[str, Callable[[str, str], SearchResult]] = {
    "naive": naive_search,
    "kmp": kmp_search,
    "rabin_karp": rabin_karp_search,
}


class LineIndex:
    """
    Offset-to-(line, column) lookup in O(log L) after one O(n) pass.

    Gives the same answers as `offset_to_line_column`, which rescans the text on
    every call and is too slow for thousands of matches.
    """

    def __init__(self, text: str) -> None:
        self._starts = [0]
        position = text.find("\n")
        while position != -1:
            self._starts.append(position + 1)
            position = text.find("\n", position + 1)

    def locate(self, offset: int) -> tuple[int, int]:
        line = bisect_right(self._starts, offset)
        return line, offset - self._starts[line - 1] + 1


def can_self_overlap(pattern: str) -> bool:
    """True if a proper prefix of `pattern` is also its suffix."""
    return any(pattern.startswith(pattern[k:]) for k in range(1, len(pattern)))


def byte_offsets(text: str, positions: list[int]) -> list[int]:
    """Convert ascending character offsets to UTF-8 byte offsets in one pass."""
    converted: list[int] = []
    previous = total = 0
    for position in positions:
        total += len(text[previous:position].encode("utf-8"))
        previous = position
        converted.append(total)
    return converted


def grep_offsets(path: Path, pattern: str) -> Optional[list[int]]:
    """
    Byte offsets reported by `grep -b -o -F`, or None if grep cannot check this case.

    grep reports only non-overlapping matches and treats newlines in the pattern
    as alternatives, so self-overlapping and multi-line patterns are not comparable.
    """
    if shutil.which("grep") is None or "\n" in pattern or can_self_overlap(pattern):
        return None
    completed = subprocess.run(
        ["grep", "-a", "-b", "-o", "-F", "-e", pattern, "--", str(path)],
        capture_output=True,
        env={**os.environ, "LC_ALL": "C"},
        check=False,
    )
    if completed.returncode not in (0, 1):  # 1 means "no match"
        raise OSError(completed.stderr.decode("utf-8", "replace").strip())
    return [int(row.split(b":", 1)[0]) for row in completed.stdout.splitlines()]


def analyse_pattern(
    path: Path,
    text: str,
    index: LineIndex,
    pattern: str,
    planted_lines: Optional[list[int]] = None,
) -> dict:
    """Run every algorithm for one pattern and validate the results."""
    expected = reference_find_all(text, pattern)
    lines = [index.locate(position)[0] for position in expected]
    checks: dict[str, str] = {}
    comparisons: dict[str, int] = {}

    def verdict(passed: bool) -> str:
        return "pass" if passed else "FAIL"

    spurious_hits = 0
    for name, search in ALGORITHMS.items():
        try:
            result = search(text, pattern)
        except NotImplementedError:
            checks[name] = "not implemented"
            continue
        checks[name] = verdict(result.positions == expected and result.count == len(expected))
        comparisons[name] = result.comparisons
        if name == "rabin_karp":
            spurious_hits = result.spurious_hits

    from_grep = grep_offsets(path, pattern)
    checks["grep"] = (
        "skipped" if from_grep is None else verdict(from_grep == byte_offsets(text, expected))
    )
    if planted_lines is not None:
        checks["planted"] = verdict(lines == planted_lines)

    return {
        "pattern": pattern,
        "count": len(expected),
        "positions": expected,
        "lines": lines,
        "comparisons": comparisons,
        "spurious_hits": spurious_hits,
        "checks": checks,
    }


def check_excerpt() -> list[dict]:
    """Validate against line numbers that were counted by hand."""
    text = read_text_exact(EXCERPT_PATH)
    index = LineIndex(text)
    return [
        analyse_pattern(EXCERPT_PATH, text, index, pattern, lines)
        for pattern, lines in EXCERPT_EXPECTED_LINES.items()
    ]


def interpret(text: str, records: list[dict], generated: Optional[GeneratedLog]) -> list[str]:
    """Turn match positions into log-analysis observations."""
    log_lines = text.split("\n")
    notes: list[str] = []
    for record in records:
        if record["count"] == 0:
            notes.append(f"`{record['pattern']}`: no occurrences.")
            continue
        # Hour of each matching line, when the line starts with "YYYY-MM-DD HH".
        hours = Counter(
            log_lines[line - 1][11:13]
            for line in record["lines"]
            if log_lines[line - 1][11:13].isdigit()
        )
        note = (
            f"`{record['pattern']}`: {record['count']} occurrence(s), "
            f"first on line {record['lines'][0]}, last on line {record['lines'][-1]}"
        )
        if hours:
            hour, hits = hours.most_common(1)[0]
            note += f"; busiest hour {hour}:00 with {hits}"
        notes.append(note + ".")

    if generated is not None:
        substring = len(generated.planted_lines[OFFICE_IP])
        exact = len(generated.exact_office_ip_lines)
        notes.append(
            f"`{OFFICE_IP}` matches {substring} lines, but only {exact} belong to that host: "
            "the rest are a longer address containing it. Exact substring matching has "
            "no notion of token boundaries."
        )
    return notes


def write_reports(output_dir: Path, source: str, text: str, records: list[dict],
                  excerpt: list[dict], notes: list[str]) -> None:
    """Write the raw results (JSON, CSV) and a readable Markdown summary."""
    output_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "source": source,
        "text_length": len(text),
        "line_count": text.count("\n"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "patterns": [{k: v for k, v in r.items() if k not in ("positions", "lines")}
                     for r in records],
        "excerpt_checks": {r["pattern"]: r["checks"] for r in excerpt},
    }
    (output_dir / "case_study.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )

    index = LineIndex(text)
    with (output_dir / "case_study_matches.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["pattern", "offset", "line", "column"])
        for record in records:
            for position in record["positions"]:
                writer.writerow([record["pattern"], position, *index.locate(position)])

    check_names = list(dict.fromkeys(name for r in records for name in r["checks"]))
    summary = [
        "# Case study: searching server logs",
        "",
        f"Source: {source} (n = {len(text)} characters, {text.count(chr(10))} lines)",
        "",
        "| Pattern | Matches | " + " | ".join(check_names) + " |",
        "|---|---:|" + "---|" * len(check_names),
    ]
    for record in records:
        cells = " | ".join(record["checks"].get(name, "-") for name in check_names)
        summary.append(f"| `{record['pattern']}` | {record['count']} | {cells} |")
    failed = any("FAIL" in r["checks"].values() for r in excerpt)
    summary += ["", f"Hand-checked excerpt: {'FAIL' if failed else 'pass'}", "", "## Observations", ""]
    summary += [f"- {note}" for note in notes]
    (output_dir / "case_study_summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")


def run_case_study(
    log_path: Optional[Path] = None,
    patterns: Optional[list[str]] = None,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    lines: int = DEFAULT_LINES,
    seed: int = DEFAULT_SEED,
    data_path: Path = DEFAULT_LOG_PATH,
) -> bool:
    """
    Execute the case study and write its results.

    With no `log_path`, the seeded log is regenerated at `data_path`.

    Returns:
        True if no validation check failed.
    """
    generated: Optional[GeneratedLog] = None
    if log_path is None:
        generated = generate_log(lines, seed)
        data_path.parent.mkdir(parents=True, exist_ok=True)
        data_path.write_bytes(generated.text.encode("utf-8"))
        log_path = data_path
        source = f"synthetic log (seed={seed}, lines={lines})"
    else:
        source = log_path.name

    text = read_text_exact(log_path)
    index = LineIndex(text)
    records = [
        analyse_pattern(
            log_path,
            text,
            index,
            pattern,
            generated.planted_lines.get(pattern) if generated else None,
        )
        for pattern in (patterns or CASE_STUDY_PATTERNS)
    ]
    excerpt = check_excerpt()
    # The office-IP note only applies when that pattern was actually searched.
    notes = interpret(text, records, generated if not patterns or OFFICE_IP in patterns else None)
    write_reports(output_dir, source, text, records, excerpt, notes)

    return not any("FAIL" in record["checks"].values() for record in records + excerpt)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run the log-searching case study.")
    parser.add_argument("--log", type=Path, help="Search an existing log instead of generating one.")
    parser.add_argument("--pattern", action="append", help="Pattern to search (repeatable).")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--lines", type=int, default=DEFAULT_LINES)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)

    try:
        passed = run_case_study(args.log, args.pattern, args.output_dir, args.lines, args.seed)
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print((args.output_dir / "case_study_summary.md").read_text(encoding="utf-8"))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
