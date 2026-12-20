"""
Scenario catalogue for Topic T6: Exact String Matching.

This module defines every hand-checkable edge case, adverse case, collision case,
log case and validation case in one place. The same catalogue is used by:

    * `python -m src.run_scenarios` (Windows CMD / command-line form), and
    * `python run_web.py` (web GUI form).

Each scenario can also be exported as a JSON input file under `data/edge_cases/`,
so the standard CLI can run it directly:

    python run_algorithm.py --algorithm kmp --input data\\edge_cases\\no_match.json
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from src.kmp import kmp_search
from src.naive import naive_search
from src.problem_model import SearchResult, offset_to_line_column, reference_find_all
from src.rabin_karp import DEFAULT_BASE, DEFAULT_MODULUS, rabin_karp_search
from src.run_algorithm import execute_algorithm, read_text_exact

ROOT = Path(__file__).resolve().parent.parent
HAND_CASES_PATH = ROOT / "tests" / "hand_checkable_cases.json"
SAMPLE_EXCERPT_PATH = ROOT / "tests" / "sample_log_input.txt"
EDGE_CASES_DIR = ROOT / "data" / "edge_cases"

ALGORITHMS = ("naive", "kmp", "rabin_karp")
ALGORITHM_LABELS = {
    "naive": "Naïve",
    "kmp": "KMP",
    "rabin_karp": "Rabin–Karp",
}
CATEGORY_LABELS = {
    "boundary": "Boundary cases",
    "overlap": "Overlapping matches",
    "ordinary": "Ordinary searches",
    "case": "Case sensitivity",
    "adverse": "Adverse repeated-prefix inputs",
    "unicode": "Unicode and special characters",
    "multiline": "Multi-line and whitespace patterns",
    "log": "Log-file searches",
    "collision": "Rabin–Karp hash collisions",
    "random": "Random small-alphabet text",
    "validation": "Invalid input validation",
}


@dataclass(frozen=True)
class Scenario:
    """One complete search test case (text, pattern and optional hash settings)."""

    id: str
    name: str
    category: str
    description: str
    text: str
    pattern: str
    modulus: Optional[int] = None
    base: int = DEFAULT_BASE
    expect_error: Optional[str] = None


def _hand_case_scenarios() -> list[Scenario]:
    """Load the shared hand-checkable cases from tests/hand_checkable_cases.json."""
    raw = json.loads(HAND_CASES_PATH.read_text(encoding="utf-8"))
    categories = {
        "no_match": "ordinary",
        "single_match": "ordinary",
        "pattern_at_start_and_end": "ordinary",
        "overlapping_matches_uniform": "overlap",
        "overlapping_matches_alternating": "overlap",
        "single_char_pattern_m1": "boundary",
        "pattern_equals_text_match": "boundary",
        "pattern_equals_text_mismatch": "boundary",
        "pattern_longer_than_text": "boundary",
        "empty_text": "boundary",
        "case_sensitive_check": "case",
        "adverse_repeated_prefix_no_match": "adverse",
        "adverse_repeated_prefix_end_match": "adverse",
    }
    scenarios: list[Scenario] = []
    for case in raw:
        name = case["name"]
        scenarios.append(
            Scenario(
                id=name,
                name=name.replace("_", " ").capitalize(),
                category=categories.get(name, "ordinary"),
                description=case.get("description", ""),
                text=case["text"],
                pattern=case["pattern"],
            )
        )
    return scenarios


def _builtin_scenarios() -> list[Scenario]:
    """Additional edge cases that cover the rest of the proposal's test plan."""
    sample_log = read_text_exact(SAMPLE_EXCERPT_PATH)

    rng = random.Random(42)
    random_text = "".join(rng.choice("ab") for _ in range(240))
    random_pattern = "abab"

    return [
        Scenario(
            id="single_char_no_match",
            name="Single-character no match",
            category="boundary",
            description="Text and pattern both have length 1 and differ.",
            text="a",
            pattern="b",
        ),
        Scenario(
            id="single_char_exact_match",
            name="Single-character exact match",
            category="boundary",
            description="Text and pattern are the same single character (n = m = 1).",
            text="x",
            pattern="x",
        ),
        Scenario(
            id="self_overlapping_pattern",
            name="Self-overlapping pattern",
            category="overlap",
            description="Every shift of a self-overlapping pattern is reported.",
            text="abababab",
            pattern="abab",
        ),
        Scenario(
            id="pattern_occurs_every_position",
            name="Pattern at every position",
            category="overlap",
            description="Uniform text with a short pattern; every start matches and overlaps.",
            text="aaaaa",
            pattern="aa",
        ),
        Scenario(
            id="unicode_non_ascii",
            name="Non-ASCII letters",
            category="unicode",
            description="Exact matching on accented characters.",
            text="café déjà vu, café",
            pattern="café",
        ),
        Scenario(
            id="unicode_emoji",
            name="Emoji characters",
            category="unicode",
            description="Exact matching on text with emoji code points.",
            text="log😀ERROR😀end",
            pattern="ERROR😀",
        ),
        Scenario(
            id="multiline_pattern",
            name="Pattern spanning two lines",
            category="multiline",
            description="A pattern that contains a newline character.",
            text="line1\nline2\nline3\n",
            pattern="line2\nline3",
        ),
        Scenario(
            id="whitespace_in_pattern",
            name="Pattern with spaces",
            category="multiline",
            description="Patterns can contain exact spaces and punctuation.",
            text="x ERROR y ERROR z ERROR",
            pattern="ERROR y",
        ),
        Scenario(
            id="regex_literal_characters",
            name="Regular-expression characters are literal",
            category="ordinary",
            description="Characters such as . * [ ] are matched literally, not as a regex.",
            text="a.b*c[a-z] a.b*c",
            pattern="b*c[",
        ),
        Scenario(
            id="adverse_repeated_prefix_large",
            name="Adverse repeated prefix (n = 2000)",
            category="adverse",
            description="Naïve search does almost (n - m + 1) * m comparisons; KMP stays linear.",
            text="a" * 2000,
            pattern="a" * 15 + "b",
        ),
        Scenario(
            id="hash_collision_anagram",
            name="Rabin–Karp anagram collision (q = 255)",
            category="collision",
            description="With base 256 and modulus 255, anagrams collide; verification rejects them.",
            text="baab",
            pattern="ab",
            modulus=255,
        ),
        Scenario(
            id="hash_collision_modulus_one",
            name="Rabin–Karp modulus 1 (every window a hash hit)",
            category="collision",
            description="Every window hashes to 0, so every window needs character verification.",
            text="abcab",
            pattern="ab",
            modulus=1,
        ),
        Scenario(
            id="log_failed_password",
            name="Log excerpt: Failed password",
            category="log",
            description="Find failed-login lines in the hand-checked log excerpt (lines 2 and 4).",
            text=sample_log,
            pattern="Failed password",
        ),
        Scenario(
            id="log_error_message",
            name="Log excerpt: ERROR",
            category="log",
            description="Find ERROR lines in the hand-checked log excerpt (lines 3 and 5).",
            text=sample_log,
            pattern="ERROR",
        ),
        Scenario(
            id="log_absent_pattern",
            name="Log excerpt: absent pattern",
            category="log",
            description="Unsuccessful search on the log excerpt.",
            text=sample_log,
            pattern="kernel panic",
        ),
        Scenario(
            id="log_office_ip",
            name="Log excerpt: IP address",
            category="log",
            description="Find a specific IP address in the log excerpt.",
            text=sample_log,
            pattern="10.0.0.5",
        ),
        Scenario(
            id="random_small_alphabet",
            name="Random small-alphabet text (seed 42)",
            category="random",
            description="Deterministic random text over {a, b} with frequent overlapping matches.",
            text=random_text,
            pattern=random_pattern,
        ),
        Scenario(
            id="validation_empty_pattern",
            name="Empty pattern is rejected",
            category="validation",
            description="Every algorithm must raise ValueError when the pattern length is 0.",
            text="abc",
            pattern="",
            expect_error="ValueError",
        ),
    ]


def list_scenarios(category: Optional[str] = None) -> list[Scenario]:
    """Return all scenarios, optionally filtered by category."""
    scenarios = _hand_case_scenarios() + _builtin_scenarios()
    if category is not None:
        scenarios = [scenario for scenario in scenarios if scenario.category == category]
    return scenarios


def get_scenario(scenario_id: str) -> Scenario:
    """Return one scenario by id, or raise KeyError with a helpful message."""
    for scenario in list_scenarios():
        if scenario.id == scenario_id:
            return scenario
    available = ", ".join(scenario.id for scenario in list_scenarios())
    raise KeyError(f"Unknown scenario id '{scenario_id}'. Available: {available}")


def scenario_cli_command(scenario_id: str) -> str:
    """Windows CMD command that runs one scenario with every algorithm."""
    return f"python run_scenarios.py --scenario {scenario_id}"


def scenario_file_command(scenario_id: str, algorithm: str = "kmp") -> str:
    """Windows CMD command that runs one scenario through run_algorithm.py."""
    command = (
        f"python run_algorithm.py --algorithm {algorithm} "
        f"--input data\\edge_cases\\{scenario_id}.json"
    )
    scenario = get_scenario(scenario_id)
    if scenario.modulus is not None:
        command += f" --modulus {scenario.modulus}"
    return command


def scenario_to_dict(scenario: Scenario) -> dict:
    """JSON-friendly metadata for one scenario."""
    return {
        "id": scenario.id,
        "name": scenario.name,
        "category": scenario.category,
        "category_label": CATEGORY_LABELS.get(scenario.category, scenario.category),
        "description": scenario.description,
        "n": len(scenario.text),
        "m": len(scenario.pattern),
        "text_preview": _safe_preview(scenario.text),
        "pattern_preview": _safe_preview(scenario.pattern),
        "modulus": scenario.modulus,
        "base": scenario.base,
        "expect_error": scenario.expect_error,
        "command": scenario_cli_command(scenario.id),
        "file_commands": {
            algorithm: scenario_file_command(scenario.id, algorithm)
            for algorithm in ALGORITHMS
        },
    }


def _safe_preview(value: str, limit: int = 120) -> str:
    """Return a short printable preview with visible newlines and escapes."""
    shown = value.replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t")
    if len(shown) > limit:
        shown = shown[:limit] + " ..."
    return shown


def _line_column_preview(text: str, positions: list[int], limit: int = 20) -> list[dict]:
    """Convert the first few character offsets to 1-based line and column values."""
    entries = []
    for position in positions[:limit]:
        line, column = offset_to_line_column(text, position)
        entries.append({"offset": position, "line": line, "column": column})
    return entries


def evaluate_scenario(
    scenario: Scenario,
    algorithms: Iterable[str] = ALGORITHMS,
    measure_memory: bool = False,
) -> dict:
    """
    Run the requested algorithms on one scenario and compare them with the reference.

    For validation scenarios (`expect_error` is set), the test passes when every
    algorithm raises the expected exception type.
    """
    selected = [name for name in ALGORITHMS if name in set(algorithms)]
    if not selected:
        selected = list(ALGORITHMS)

    result: dict = scenario_to_dict(scenario)
    algorithm_results: dict[str, dict] = {}

    if scenario.expect_error:
        for name in selected:
            fn = {
                "naive": naive_search,
                "kmp": kmp_search,
                "rabin_karp": rabin_karp_search,
            }[name]
            try:
                fn(scenario.text, scenario.pattern)
            except Exception as exc:  # noqa: BLE001 - report the exact failure type
                raised = type(exc).__name__
                algorithm_results[name] = {
                    "algorithm": name,
                    "label": ALGORITHM_LABELS[name],
                    "passed": raised == scenario.expect_error,
                    "error": f"{raised}: {exc}",
                    "positions": [],
                    "count": 0,
                    "comparisons": 0,
                    "spurious_hits": 0,
                    "elapsed_ms": 0.0,
                    "peak_memory_bytes": None,
                    "matches_reference": raised == scenario.expect_error,
                }
            else:
                algorithm_results[name] = {
                    "algorithm": name,
                    "label": ALGORITHM_LABELS[name],
                    "passed": False,
                    "error": f"Expected {scenario.expect_error}, but no error was raised.",
                    "positions": [],
                    "count": 0,
                    "comparisons": 0,
                    "spurious_hits": 0,
                    "elapsed_ms": 0.0,
                    "peak_memory_bytes": None,
                    "matches_reference": False,
                }
        return {
            **result,
            "expected_error": scenario.expect_error,
            "expected_positions": [],
            "expected_count": 0,
            "expected_lines": [],
            "algorithms": algorithm_results,
            "passed": all(entry["passed"] for entry in algorithm_results.values()),
        }

    expected = reference_find_all(scenario.text, scenario.pattern)
    modulus = scenario.modulus if scenario.modulus is not None else DEFAULT_MODULUS
    for name in selected:
        search_result: SearchResult = execute_algorithm(
            name,
            scenario.text,
            scenario.pattern,
            measure_memory=measure_memory,
            base=scenario.base,
            modulus=modulus,
        )
        matches_reference = search_result.positions == expected
        algorithm_results[name] = {
            "algorithm": name,
            "label": ALGORITHM_LABELS[name],
            "passed": matches_reference and search_result.count == len(expected),
            "error": None,
            "positions": search_result.positions,
            "count": search_result.count,
            "comparisons": search_result.comparisons,
            "spurious_hits": search_result.spurious_hits,
            "elapsed_ms": round((search_result.elapsed_seconds or 0.0) * 1000.0, 6),
            "peak_memory_bytes": search_result.peak_memory_bytes,
            "matches_reference": matches_reference,
        }

    return {
        **result,
        "expected_positions": expected,
        "expected_count": len(expected),
        "expected_lines": _line_column_preview(scenario.text, expected),
        "algorithms": algorithm_results,
        "passed": all(entry["passed"] for entry in algorithm_results.values()),
    }


def evaluate_scenarios(
    scenarios: Optional[Iterable[Scenario]] = None,
    algorithms: Iterable[str] = ALGORITHMS,
    measure_memory: bool = False,
) -> dict:
    """Evaluate several scenarios and return results plus a pass/fail summary."""
    chosen = list(scenarios) if scenarios is not None else list_scenarios()
    results = [
        evaluate_scenario(scenario, algorithms=algorithms, measure_memory=measure_memory)
        for scenario in chosen
    ]
    failures = [entry["id"] for entry in results if not entry["passed"]]
    return {
        "summary": {
            "total": len(results),
            "passed": len(results) - len(failures),
            "failed": len(failures),
            "failures": failures,
            "all_passed": not failures,
        },
        "results": results,
    }


def export_edge_case_files(directory: Path = EDGE_CASES_DIR) -> list[Path]:
    """
    Write one JSON input file per scenario under `data/edge_cases/`.

    Each file contains `text` and `pattern`, so `run_algorithm.py --input`
    can run it directly. Extra metadata fields are ignored by the CLI loader.
    """
    directory.mkdir(parents=True, exist_ok=True)
    # Remove old generated files so deleted/renamed scenarios do not stay behind.
    expected_names = {f"{scenario.id}.json" for scenario in list_scenarios()}
    for old in directory.glob("*.json"):
        if old.name not in expected_names:
            old.unlink()

    written: list[Path] = []
    for scenario in list_scenarios():
        payload = {
            "id": scenario.id,
            "name": scenario.name,
            "category": scenario.category,
            "description": scenario.description,
            "text": scenario.text,
            "pattern": scenario.pattern,
        }
        if scenario.modulus is not None:
            payload["base"] = scenario.base
            payload["modulus"] = scenario.modulus
        if scenario.expect_error is not None:
            payload["expect_error"] = scenario.expect_error
        path = directory / f"{scenario.id}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    # Optional helper: `python -m src.scenarios` exports the edge-case JSON files.
    paths = export_edge_case_files()
    print(f"Wrote {len(paths)} scenario files to {EDGE_CASES_DIR}")
