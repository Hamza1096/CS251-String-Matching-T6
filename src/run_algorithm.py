"""
Standard Command-Line Interface for Topic T6: Exact String Matching.

Usage:
    python run_algorithm.py --algorithm <name> --input <file> [--pattern <P>]
    python -m src.run_algorithm --algorithm <name> --input <file> [--pattern <P>]
    python -m src.naive --input <file> --pattern <P>
    python -m src.kmp --input <file> --pattern <P>
    python -m src.rabin_karp --input <file> --pattern <P>

Where:
    --algorithm   One of: naive, kmp, rabin_karp
    --input       Path to a UTF-8 text/log file (used with --pattern or --pattern-file),
                  or a JSON file containing {"text": "...", "pattern": "..."}.
    --pattern     Exact pattern string to search for (case-sensitive).
    --pattern-file Path to a file containing the pattern string.
    --base        Rabin-Karp base (default 256).
    --modulus     Rabin-Karp modulus (default 1000000007).
    --memory      Also measure peak memory usage (tracemalloc) in a separate pass.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Callable, Optional

from src.kmp import kmp_search
from src.naive import naive_search
from src.problem_model import SearchResult
from src.rabin_karp import DEFAULT_BASE, DEFAULT_MODULUS, rabin_karp_search

ALGORITHMS: dict[str, Callable[[str, str], SearchResult]] = {
    "naive": naive_search,
    "kmp": kmp_search,
    "rabin_karp": rabin_karp_search,
}


def read_text_exact(path: Path) -> str:
    """
    Read a UTF-8 file without newline translation.

    Universal-newline mode would turn CRLF into LF, shifting every reported offset
    away from the file's real contents (and from `grep -b`).
    """
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def strip_final_newline(pattern: str) -> str:
    """Drop the single line terminator that editors append to a pattern file."""
    for terminator in ("\r\n", "\n"):
        if pattern.endswith(terminator):
            return pattern[: -len(terminator)]
    return pattern


def load_input(input_path: Path, pattern_arg: str | None, pattern_file: Path | None) -> tuple[str, str]:
    """Load text T and pattern P from CLI arguments (excluded from algorithm timing)."""
    if pattern_arg is not None and pattern_file is not None:
        raise ValueError("Specify either --pattern or --pattern-file, not both.")

    if input_path.suffix.lower() == ".json" and pattern_arg is None and pattern_file is None:
        payload = json.loads(input_path.read_text(encoding="utf-8"))
        if "text" not in payload or "pattern" not in payload:
            raise ValueError("JSON input file must contain 'text' and 'pattern' keys.")
        return str(payload["text"]), str(payload["pattern"])

    text = read_text_exact(input_path)
    if pattern_arg is not None:
        pattern = pattern_arg
    elif pattern_file is not None:
        pattern = strip_final_newline(read_text_exact(pattern_file))
    else:
        raise ValueError("Provide --pattern or --pattern-file for non-JSON input files.")

    return text, pattern


def execute_algorithm(
    algorithm_name: str,
    text: str,
    pattern: str,
    measure_memory: bool = False,
    base: int = DEFAULT_BASE,
    modulus: int = DEFAULT_MODULUS,
) -> SearchResult:
    """Run the selected algorithm and measure execution time (and optionally peak memory)."""
    fn = ALGORITHMS[algorithm_name]

    def invoke() -> SearchResult:
        if algorithm_name == "rabin_karp":
            return fn(text, pattern, base=base, modulus=modulus)
        return fn(text, pattern)

    start = time.perf_counter()
    result = invoke()
    elapsed = time.perf_counter() - start
    result.elapsed_seconds = elapsed

    if measure_memory:
        # Measure memory in a separate pass so tracemalloc overhead does not skew runtime.
        tracemalloc.start()
        _ = invoke()
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        result.peak_memory_bytes = peak

    return result


def build_parser(default_algorithm: Optional[str] = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_algorithm",
        description="Run exact string-matching algorithms (CS-251 Group 2, Topic T6).",
    )
    parser.add_argument(
        "--algorithm",
        required=default_algorithm is None,
        default=default_algorithm,
        choices=sorted(ALGORITHMS.keys()),
        help="Algorithm to execute.",
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to input text/log file or JSON {'text', 'pattern'} file.",
    )
    parser.add_argument(
        "--pattern",
        default=None,
        help="Pattern string P to search for (exact, case-sensitive).",
    )
    parser.add_argument(
        "--pattern-file",
        default=None,
        type=Path,
        help="Path to file containing pattern string P.",
    )
    parser.add_argument(
        "--base",
        type=int,
        default=DEFAULT_BASE,
        help="Rabin-Karp rolling-hash base (default: 256).",
    )
    parser.add_argument(
        "--modulus",
        type=int,
        default=DEFAULT_MODULUS,
        help="Rabin-Karp rolling-hash modulus (default: 1000000007).",
    )
    parser.add_argument(
        "--memory",
        action="store_true",
        help="Measure peak memory usage via tracemalloc (separate pass).",
    )
    return parser


def main(argv: list[str] | None = None, default_algorithm: Optional[str] = None) -> int:
    parser = build_parser(default_algorithm=default_algorithm)
    args = parser.parse_args(argv)

    try:
        text, pattern = load_input(args.input, args.pattern, args.pattern_file)
        result = execute_algorithm(
            args.algorithm,
            text,
            pattern,
            measure_memory=args.memory,
            base=args.base,
            modulus=args.modulus,
        )
    except NotImplementedError as exc:
        print(f"[NOT IMPLEMENTED] {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    preview_limit = 20
    if len(result.positions) <= preview_limit:
        positions_display = str(result.positions)
    else:
        positions_display = f"{result.positions[:preview_limit]} ... ({result.count} total)"

    print(f"Algorithm        : {result.algorithm}")
    print(f"Text length (n)  : {result.text_length}")
    print(f"Pattern len (m)  : {result.pattern_length}")
    print(f"Match count      : {result.count}")
    print(f"Positions        : {positions_display}")
    print(f"Comparisons      : {result.comparisons}")
    if result.algorithm == "rabin_karp":
        print(f"Base             : {args.base}")
        print(f"Modulus          : {args.modulus}")
        print(f"Spurious hits    : {result.spurious_hits}")
    print(f"Execution time   : {result.elapsed_seconds * 1000:.6f} ms")
    if result.peak_memory_bytes is not None:
        print(f"Peak memory      : {result.peak_memory_bytes} bytes")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
