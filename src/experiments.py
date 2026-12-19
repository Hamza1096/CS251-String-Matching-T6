"""
Controlled Experiment Harness and Timing Suite.

Author: Zakriya Mansoor (458368) — Member 2
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

This module implements the experiment plan in the project proposal:

    * Fixed random seed (default 42) for every synthetic input.
    * Input families: natural English-like text, generated server logs,
      random text over a small alphabet, random text over a large alphabet,
      and adverse repeated-prefix inputs.
    * Search cases: frequent, rare and absent patterns; short to long m.
    * Identical text and pattern objects are used for all algorithms.
    * One unrecorded warm-up call per configuration, then 10 timed
      repetitions with time.perf_counter(); the median is reported.
    * Peak memory is measured in a separate pass with tracemalloc, so its
      overhead never affects the runtime numbers.
    * Every warm-up result is checked against `reference_find_all`.
    * Raw results are written to results/experiments.csv with the columns
      required by src/plot_results.py, plus a metadata JSON file with machine
      and Python details and all raw per-repetition timings.

Usage (from the project root):
    python -m src.experiments
    python -m src.experiments --output-dir results --repetitions 10 --seed 42
    python -m src.experiments --quick        # fast smoke run -> results/quick/
"""

from __future__ import annotations

import argparse
import csv
import gc
import json
import os
import platform
import random
import statistics
import string
import sys
import time
import tracemalloc
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, Sequence

from src.kmp import kmp_search
from src.log_generator import generate_log
from src.naive import naive_search
from src.problem_model import SearchResult, reference_find_all
from src.rabin_karp import DEFAULT_BASE, DEFAULT_MODULUS, rabin_karp_search

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_DIR = ROOT / "results"
DEFAULT_SEED = 42
DEFAULT_REPETITIONS = 10
SMALL_MODULUS = 101

# Text lengths (characters) for the non-adverse families and the adverse family.
DEFAULT_SIZES = (10_000, 100_000, 1_000_000)
DEFAULT_ADVERSE_SIZES = (10_000, 50_000, 200_000)

SMALL_ALPHABET = "abcd"
LARGE_ALPHABET = string.ascii_letters + string.digits + string.punctuation

# Approximate average line length of the synthetic log generator, measured from
# 5,000 lines = 380,210 characters. Used only to choose a line count that gives
# a text near the requested character size; the actual length is recorded.
_LOG_CHARS_PER_LINE = 380_210 / 5_000

CSV_COLUMNS = (
    "family",
    "algorithm",
    "n",
    "m",
    "case",
    "modulus",
    "median_ms",
    "comparisons",
    "spurious_hits",
    "peak_memory_bytes",
)

ALGORITHM_ORDER = ("naive", "kmp", "rabin_karp")

# Natural-language word list. "the" is repeated so it is a genuinely frequent
# word; no word contains "zebra", so that pattern is a reliable absent search.
_WORD_BANK = (
    "the", "the", "the", "the",
    "quick", "brown", "fox", "jumps", "over", "lazy", "dog",
    "algorithm", "data", "structure", "search", "pattern", "text", "match",
    "string", "window", "prefix", "suffix", "array", "index", "compare",
    "linear", "binary", "system", "log", "server", "network", "request",
    "error", "failed", "login", "user", "admin", "root", "file", "memory",
    "time", "space", "input", "output", "value", "number", "result", "method",
    "step", "shift", "hash", "table", "model", "design", "analysis", "course",
    "project", "report", "test", "node", "edge", "graph", "path", "tree",
    "list", "queue", "stack", "sort", "merge", "split", "count", "order",
    "case", "bound", "limit", "grow", "small", "large", "fast", "slow",
    "first", "last", "start", "end", "right", "left", "high", "low",
    "new", "old", "one", "two", "three", "four", "five",
)


@dataclass(frozen=True)
class Scenario:
    """One timed search problem (family, case, shared text and pattern)."""

    family: str
    case: str
    text: str
    pattern: str

    @property
    def n(self) -> int:
        return len(self.text)

    @property
    def m(self) -> int:
        return len(self.pattern)


@dataclass(frozen=True)
class ExperimentRow:
    """One measured configuration (one CSV row)."""

    family: str
    algorithm: str
    n: int
    m: int
    case: str
    modulus: Optional[int]
    median_ms: float
    comparisons: int
    spurious_hits: int
    peak_memory_bytes: int
    raw_seconds: tuple[float, ...]
    match_count: int


def generate_natural_text(n: int, seed: int = DEFAULT_SEED) -> str:
    """Deterministically generate English-like prose of exactly `n` characters."""
    if n < 0:
        raise ValueError("n must be >= 0.")
    rng = random.Random(seed)
    parts: list[str] = []
    total = 0
    index = 0
    while total < n:
        word = rng.choice(_WORD_BANK)
        index += 1
        if index % 12 == 0:
            chunk = word + ".\n"
        elif index % 7 == 0:
            chunk = word + ", "
        else:
            chunk = word + " "
        parts.append(chunk)
        total += len(chunk)
    return "".join(parts)[:n]


def generate_random_text(n: int, alphabet: str, seed: int = DEFAULT_SEED) -> str:
    """Deterministically generate `n` uniform characters from `alphabet`."""
    if n < 0:
        raise ValueError("n must be >= 0.")
    if not alphabet:
        raise ValueError("alphabet must be non-empty.")
    rng = random.Random(seed)
    choice = rng.choice
    return "".join(choice(alphabet) for _ in range(n))


def generate_log_text(target_length: int, seed: int = DEFAULT_SEED) -> str:
    """Generate a deterministic server log with length close to `target_length`."""
    if target_length < 1:
        raise ValueError("target_length must be >= 1.")
    lines = max(1, round(target_length / _LOG_CHARS_PER_LINE))
    return generate_log(lines=lines, seed=seed).text


def _slice_pattern(text: str, offset: int, length: int) -> str:
    """Return a deterministic pattern slice, clamped to stay inside `text`."""
    if not text:
        raise ValueError("Scenario text must be non-empty.")
    length = max(1, min(length, len(text)))
    start = min(max(0, offset), len(text) - length)
    return text[start : start + length]


def _absent_pattern(
    text: str,
    alphabet: str,
    length: int,
    rng: random.Random,
) -> str:
    """Pick a deterministic pattern of `length` characters that is not in `text`."""
    for _ in range(1_000):
        candidate = "".join(rng.choice(alphabet) for _ in range(length))
        if not reference_find_all(text, candidate):
            return candidate
    # Extremely unlikely fallback: extend until the pattern is genuinely absent.
    candidate = "".join(rng.choice(alphabet) for _ in range(length))
    while reference_find_all(text, candidate):
        candidate += rng.choice(alphabet)
    return candidate


def build_scenarios(
    seed: int = DEFAULT_SEED,
    sizes: Sequence[int] = DEFAULT_SIZES,
    adverse_sizes: Sequence[int] = DEFAULT_ADVERSE_SIZES,
) -> list[Scenario]:
    """Build all deterministic scenarios for the proposal's input families."""
    sizes = tuple(sorted(int(n) for n in sizes))
    adverse_sizes = tuple(sorted(int(n) for n in adverse_sizes))
    if not sizes or sizes[0] < 1:
        raise ValueError("sizes must contain positive integers.")
    if not adverse_sizes or adverse_sizes[0] < 1:
        raise ValueError("adverse_sizes must contain positive integers.")

    # Fixed "base" size for the rare/absent/long-pattern extra cases.
    base_n = sizes[-2] if len(sizes) >= 2 else sizes[-1]
    scenarios: list[Scenario] = []

    # --- 1. Natural English-like text -------------------------------------
    natural_texts = {n: generate_natural_text(n, seed) for n in sizes}
    for n in sizes:
        scenarios.append(Scenario("natural", "frequent", natural_texts[n], "the"))
    natural_base = natural_texts.get(base_n) or generate_natural_text(base_n, seed)
    scenarios.append(
        Scenario(
            "natural",
            "rare",
            natural_base,
            _slice_pattern(natural_base, base_n // 2, 16),
        )
    )
    scenarios.append(
        Scenario(
            "natural",
            "rare",
            natural_base,
            _slice_pattern(natural_base, base_n // 3, 64),
        )
    )
    scenarios.append(Scenario("natural", "absent", natural_base, "zebra"))

    # --- 2. Generated server log ------------------------------------------
    log_texts = {target: generate_log_text(target, seed) for target in sizes}
    for target in sizes:
        scenarios.append(
            Scenario("log", "frequent", log_texts[target], "Failed password")
        )
    log_base = log_texts.get(base_n) or generate_log_text(base_n, seed)
    scenarios.append(
        Scenario(
            "log",
            "rare",
            log_base,
            "ERROR DiskMonitor I/O timeout on /dev/sda1",
        )
    )
    scenarios.append(Scenario("log", "absent", log_base, "kernel panic"))

    # --- 3. Random text, small alphabet -----------------------------------
    small_texts = {
        n: generate_random_text(n, SMALL_ALPHABET, seed) for n in sizes
    }
    small_sweep_pattern = small_texts[sizes[0]][: min(4, sizes[0])]
    for n in sizes:
        scenarios.append(
            Scenario("random_small", "frequent", small_texts[n], small_sweep_pattern)
        )
    small_base = small_texts.get(base_n) or generate_random_text(
        base_n, SMALL_ALPHABET, seed
    )
    scenarios.append(
        Scenario(
            "random_small",
            "rare",
            small_base,
            _slice_pattern(small_base, base_n // 2, 10),
        )
    )
    scenarios.append(
        Scenario(
            "random_small",
            "absent",
            small_base,
            _absent_pattern(
                small_base,
                SMALL_ALPHABET,
                12,
                random.Random(seed + 1001),
            ),
        )
    )
    scenarios.append(
        Scenario(
            "random_small",
            "rare",
            small_base,
            _slice_pattern(small_base, base_n // 3, 64),
        )
    )

    # --- 4. Random text, large alphabet -----------------------------------
    large_texts = {
        n: generate_random_text(n, LARGE_ALPHABET, seed) for n in sizes
    }
    large_sweep_pattern = large_texts[sizes[0]][: min(8, sizes[0])]
    for n in sizes:
        scenarios.append(
            Scenario("random_large", "rare", large_texts[n], large_sweep_pattern)
        )
    large_base = large_texts.get(base_n) or generate_random_text(
        base_n, LARGE_ALPHABET, seed
    )
    scenarios.append(
        Scenario(
            "random_large",
            "frequent",
            large_base,
            large_base[min(base_n // 10, len(large_base) - 1)],
        )
    )
    scenarios.append(
        Scenario(
            "random_large",
            "absent",
            large_base,
            _absent_pattern(
                large_base,
                LARGE_ALPHABET,
                16,
                random.Random(seed + 1002),
            ),
        )
    )
    scenarios.append(
        Scenario(
            "random_large",
            "rare",
            large_base,
            _slice_pattern(large_base, base_n // 2, 64),
        )
    )

    # --- 5. Adverse repeated-prefix input ---------------------------------
    for n in adverse_sizes:
        scenarios.append(
            Scenario("adverse", "absent", "a" * n, "a" * 15 + "b")
        )
    adverse_base_n = adverse_sizes[-2] if len(adverse_sizes) >= 2 else adverse_sizes[-1]
    adverse_base = "a" * adverse_base_n
    scenarios.append(Scenario("adverse", "absent", adverse_base, "aaab"))
    scenarios.append(
        Scenario("adverse", "absent", adverse_base, "a" * 63 + "b")
    )

    return scenarios


def _algorithm_specs() -> list[tuple[str, Optional[int], Callable[[str, str], SearchResult]]]:
    """Return (name, modulus, callable) for every algorithm row configuration."""
    return [
        ("naive", None, naive_search),
        ("kmp", None, kmp_search),
        ("rabin_karp", DEFAULT_MODULUS, rabin_karp_search),
        (
            "rabin_karp",
            SMALL_MODULUS,
            lambda text, pattern: rabin_karp_search(
                text, pattern, base=DEFAULT_BASE, modulus=SMALL_MODULUS
            ),
        ),
    ]


def _time_median_ms(
    fn: Callable[[str, str], SearchResult],
    text: str,
    pattern: str,
    repetitions: int,
) -> tuple[SearchResult, float, tuple[float, ...]]:
    """
    Run one unrecorded warm-up, then time `repetitions` calls.

    Returns the warm-up result (for comparisons and match positions), the
    median runtime in milliseconds, and the raw timings in seconds.
    """
    warm_result = fn(text, pattern)
    seconds: list[float] = []
    for _ in range(repetitions):
        start = time.perf_counter()
        fn(text, pattern)
        seconds.append(time.perf_counter() - start)
    median_ms = statistics.median(seconds) * 1000.0
    return warm_result, median_ms, tuple(seconds)


def _measure_peak_memory(
    fn: Callable[[str, str], SearchResult],
    text: str,
    pattern: str,
) -> int:
    """Measure peak traced memory of one call in a separate pass."""
    gc.collect()
    tracemalloc.start()
    try:
        fn(text, pattern)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak


def measure_scenarios(
    scenarios: Sequence[Scenario],
    repetitions: int = DEFAULT_REPETITIONS,
    validate: bool = True,
    progress: Optional[Callable[[int, int, Scenario], None]] = None,
) -> list[ExperimentRow]:
    """Run all algorithms on every scenario and return the measured rows.

    If `progress` is given, it is called after each scenario with
    `(completed, total, scenario)`.
    """
    if repetitions < 1:
        raise ValueError("repetitions must be >= 1.")

    specs = _algorithm_specs()
    rows: list[ExperimentRow] = []
    total = len(scenarios)

    for scenario_index, scenario in enumerate(scenarios, start=1):
        text, pattern = scenario.text, scenario.pattern
        expected = reference_find_all(text, pattern) if validate else None

        for algorithm, modulus, fn in specs:
            warm_result, median_ms, raw_seconds = _time_median_ms(
                fn, text, pattern, repetitions
            )
            if validate and warm_result.positions != expected:
                raise AssertionError(
                    f"{algorithm} (modulus={modulus}) disagreed with the reference "
                    f"on {scenario.family}/{scenario.case} n={scenario.n} m={scenario.m}"
                )
            peak = _measure_peak_memory(fn, text, pattern)
            rows.append(
                ExperimentRow(
                    family=scenario.family,
                    algorithm=algorithm,
                    n=scenario.n,
                    m=scenario.m,
                    case=scenario.case,
                    modulus=modulus,
                    median_ms=median_ms,
                    comparisons=warm_result.comparisons,
                    spurious_hits=warm_result.spurious_hits,
                    peak_memory_bytes=peak,
                    raw_seconds=raw_seconds,
                    match_count=warm_result.count,
                )
            )

        if progress is not None:
            progress(scenario_index, total, scenario)

    family_rank = {
        name: i
        for i, name in enumerate(
            ("natural", "log", "random_small", "random_large", "adverse")
        )
    }
    rows.sort(
        key=lambda row: (
            family_rank.get(row.family, len(family_rank)),
            row.family,
            row.n,
            row.m,
            row.case,
            ALGORITHM_ORDER.index(row.algorithm),
            row.modulus if row.modulus is not None else -1,
        )
    )
    return rows


def _environment_metadata() -> dict:
    """Collect machine and interpreter details for reproducibility."""
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
    }


def _row_key(row: ExperimentRow) -> str:
    modulus = "none" if row.modulus is None else str(row.modulus)
    return (
        f"{row.family}/{row.case}/n={row.n}/m={row.m}/"
        f"{row.algorithm}/modulus={modulus}"
    )


def write_results(
    rows: Sequence[ExperimentRow],
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    *,
    seed: int = DEFAULT_SEED,
    repetitions: int = DEFAULT_REPETITIONS,
    sizes: Sequence[int] = DEFAULT_SIZES,
    adverse_sizes: Sequence[int] = DEFAULT_ADVERSE_SIZES,
    validate: bool = True,
) -> tuple[Path, Path]:
    """Write experiments.csv and experiments_metadata.json to `output_dir`."""
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "experiments.csv"
    metadata_path = output_dir / "experiments_metadata.json"

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow(
                [
                    row.family,
                    row.algorithm,
                    row.n,
                    row.m,
                    row.case,
                    "" if row.modulus is None else row.modulus,
                    f"{row.median_ms:.6f}",
                    row.comparisons,
                    row.spurious_hits,
                    row.peak_memory_bytes,
                ]
            )

    metadata = {
        **_environment_metadata(),
        "method": {
            "seed": seed,
            "repetitions": repetitions,
            "warmup_runs": 1,
            "timer": "time.perf_counter",
            "reported_statistic": "median",
            "memory_method": "tracemalloc (separate pass)",
            "validated_against_reference": validate,
            "rabin_karp_base": DEFAULT_BASE,
            "rabin_karp_normal_modulus": DEFAULT_MODULUS,
            "rabin_karp_small_modulus": SMALL_MODULUS,
        },
        "sizes": list(sizes),
        "adverse_sizes": list(adverse_sizes),
        "row_count": len(rows),
        "raw_timings_seconds": {
            _row_key(row): [round(seconds, 9) for seconds in row.raw_seconds]
            for row in rows
        },
        "match_counts": {_row_key(row): row.match_count for row in rows},
    }
    metadata_path.write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    return csv_path, metadata_path


def run_experiment_suite(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    seed: int = DEFAULT_SEED,
    repetitions: int = DEFAULT_REPETITIONS,
    sizes: Sequence[int] = DEFAULT_SIZES,
    adverse_sizes: Sequence[int] = DEFAULT_ADVERSE_SIZES,
    validate: bool = True,
    progress: Optional[Callable[[int, int, Scenario], None]] = None,
) -> list[ExperimentRow]:
    """Build scenarios, measure them, write CSV/JSON results, and return rows."""
    scenarios = build_scenarios(seed=seed, sizes=sizes, adverse_sizes=adverse_sizes)
    rows = measure_scenarios(
        scenarios, repetitions=repetitions, validate=validate, progress=progress
    )
    write_results(
        rows,
        output_dir,
        seed=seed,
        repetitions=repetitions,
        sizes=sizes,
        adverse_sizes=adverse_sizes,
        validate=validate,
    )
    return rows


def run_experiments(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    seed: int = DEFAULT_SEED,
    repetitions: int = DEFAULT_REPETITIONS,
    sizes: Sequence[int] = DEFAULT_SIZES,
    adverse_sizes: Sequence[int] = DEFAULT_ADVERSE_SIZES,
    validate: bool = True,
) -> None:
    """Run the controlled experiment suite and write raw results to `results/`."""
    run_experiment_suite(
        output_dir=output_dir,
        seed=seed,
        repetitions=repetitions,
        sizes=sizes,
        adverse_sizes=adverse_sizes,
        validate=validate,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run controlled string-matching experiments."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for results files (default: results; results/quick with --quick).",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--repetitions", type=int, default=DEFAULT_REPETITIONS)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Small smoke run (2 repetitions, shorter inputs) written to results/quick by default.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    seed = args.seed
    repetitions = args.repetitions
    sizes = DEFAULT_SIZES
    adverse_sizes = DEFAULT_ADVERSE_SIZES
    if args.quick:
        if args.repetitions == DEFAULT_REPETITIONS:
            repetitions = 2
        sizes = (2_000, 10_000)
        adverse_sizes = (1_000, 4_000, 10_000)

    output_dir = args.output_dir
    if output_dir is None:
        output_dir = DEFAULT_OUTPUT_DIR / "quick" if args.quick else DEFAULT_OUTPUT_DIR

    interactive = sys.stdout.isatty()

    def report(done: int, total: int, scenario: Scenario) -> None:
        label = f"{scenario.family}/{scenario.case} (n={scenario.n}, m={scenario.m})"
        if interactive:
            print(f"\r[{done}/{total}] {label}".ljust(72), end="", flush=True)
        else:
            print(f"[{done}/{total}] {label}", flush=True)

    print(
        f"Running {repetitions} timed repetitions per configuration "
        f"(seed={seed}, quick={args.quick})...",
        flush=True,
    )
    start = time.perf_counter()
    try:
        rows = run_experiment_suite(
            output_dir=output_dir,
            seed=seed,
            repetitions=repetitions,
            sizes=sizes,
            adverse_sizes=adverse_sizes,
            progress=report,
        )
    except (OSError, ValueError, AssertionError) as exc:
        if interactive:
            print()
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if interactive:
        print()
    elapsed = time.perf_counter() - start
    print(
        f"Done: {len(rows)} rows in {elapsed:.1f}s\n"
        f"  CSV:      {output_dir / 'experiments.csv'}\n"
        f"  Metadata: {output_dir / 'experiments_metadata.json'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
