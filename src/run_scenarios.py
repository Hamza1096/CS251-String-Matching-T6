"""
Command-line scenario runner for Topic T6: Exact String Matching.

This program runs the complete edge-case and scenario test catalogue without
needing the web interface. It is the command-line form of the GUI scenario page.

Usage (from the project root, Windows CMD):
    python run_scenarios.py --list
    python run_scenarios.py --all
    python run_scenarios.py --scenario no_match
    python run_scenarios.py --scenario overlapping_matches_alternating --algorithm kmp
    python run_scenarios.py --category adverse
    python run_scenarios.py --scenario hash_collision_anagram --memory
    python run_scenarios.py --export
    python -m src.run_scenarios --all
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from src.scenarios import (
    ALGORITHM_LABELS,
    ALGORITHMS,
    CATEGORY_LABELS,
    EDGE_CASES_DIR,
    Scenario,
    evaluate_scenario,
    evaluate_scenarios,
    export_edge_case_files,
    get_scenario,
    list_scenarios,
    scenario_cli_command,
    scenario_file_command,
)


def _safe_text(value: str, limit: int = 72) -> str:
    shown = value.replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t")
    if len(shown) > limit:
        shown = shown[:limit] + " ..."
    return shown


def _print_list(category: Optional[str]) -> None:
    scenarios = list_scenarios(category)
    if not scenarios:
        print(f"No scenarios in category '{category}'.")
        return
    print(f"{'ID':<38} {'CATEGORY':<12} {'DESCRIPTION'}")
    print("-" * 100)
    for scenario in scenarios:
        print(f"{scenario.id:<38} {scenario.category:<12} {scenario.description}")
    print()
    print("Windows CMD command for every scenario (runs all three algorithms):")
    for scenario in scenarios:
        print(f"  {scenario_cli_command(scenario.id)}")
    print()
    print("Per-algorithm commands use the JSON input files in data\\edge_cases\\:")
    for scenario in scenarios:
        for algorithm in ALGORITHMS:
            print(f"  {scenario_file_command(scenario.id, algorithm)}")


def _print_scenario_result(entry: dict) -> None:
    status = "PASS" if entry["passed"] else "FAIL"
    print(f"[{status}] {entry['id']} — {entry['name']}")
    print(f"  Category    : {entry['category']} ({CATEGORY_LABELS.get(entry['category'], entry['category'])})")
    print(f"  Description : {entry['description']}")
    print(f"  Text (n={entry['n']}): {_safe_text(entry['text_preview'], 100)}")
    print(f"  Pattern (m={entry['m']}): {_safe_text(entry['pattern_preview'], 100)}")
    if entry.get("expect_error"):
        print(f"  Expected error: {entry['expect_error']}")
    else:
        positions = entry["expected_positions"]
        shown = positions if len(positions) <= 20 else positions[:20] + ["..."]
        print(f"  Reference positions ({entry['expected_count']}): {shown}")
        if entry.get("expected_lines"):
            print(f"  First match lines: {entry['expected_lines']}")
    for name in ALGORITHMS:
        data = entry["algorithms"].get(name)
        if data is None:
            continue
        if data.get("error"):
            print(f"  {ALGORITHM_LABELS[name]:<11}: {'OK' if data['passed'] else 'FAIL'} — {data['error']}")
            continue
        positions = data["positions"]
        shown = positions if len(positions) <= 20 else positions[:20] + ["..."]
        line = (
            f"  {ALGORITHM_LABELS[name]:<11}: {'PASS' if data['passed'] else 'FAIL'} | "
            f"count={data['count']} | comparisons={data['comparisons']} | "
            f"spurious={data['spurious_hits']} | time={data['elapsed_ms']:.4f} ms"
        )
        if data.get("peak_memory_bytes") is not None:
            line += f" | peak={data['peak_memory_bytes']} bytes"
        print(line)
        print(f"               positions={shown}")
        print(f"               CLI: {scenario_file_command(entry['id'], name)}")
    print(f"  Scenario CLI: {scenario_cli_command(entry['id'])}")
    print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_scenarios",
        description="Run all edge-case and proposal scenarios (CS-251 Group 2, Topic T6).",
    )
    parser.add_argument("--list", action="store_true", help="List scenario ids and commands.")
    parser.add_argument("--all", action="store_true", help="Run every scenario (default).")
    parser.add_argument(
        "--scenario",
        action="append",
        default=[],
        help="Scenario id to run (repeatable).",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="Run every scenario in one category (use --list to see categories).",
    )
    parser.add_argument(
        "--algorithm",
        choices=("all", *ALGORITHMS),
        default="all",
        help="Limit each scenario to one algorithm (default: all).",
    )
    parser.add_argument(
        "--memory",
        action="store_true",
        help="Also measure peak memory for each algorithm call.",
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help=f"Write one JSON input file per scenario to {EDGE_CASES_DIR} and exit.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the result as JSON (useful for scripts).",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    if args.export:
        paths = export_edge_case_files()
        print(f"Wrote {len(paths)} scenario files to {EDGE_CASES_DIR}")
        return 0

    if args.list:
        _print_list(args.category)
        return 0

    algorithms = ALGORITHMS if args.algorithm == "all" else (args.algorithm,)

    try:
        if args.scenario:
            scenarios = [get_scenario(scenario_id) for scenario_id in args.scenario]
            if args.category:
                scenarios = [s for s in scenarios if s.category == args.category]
            results = [
                evaluate_scenario(scenario, algorithms=algorithms, measure_memory=args.memory)
                for scenario in scenarios
            ]
            payload = {
                "summary": {
                    "total": len(results),
                    "passed": sum(1 for entry in results if entry["passed"]),
                    "failed": sum(1 for entry in results if not entry["passed"]),
                    "failures": [entry["id"] for entry in results if not entry["passed"]],
                    "all_passed": all(entry["passed"] for entry in results),
                },
                "results": results,
            }
        else:
            scenarios = list_scenarios(args.category)
            if not scenarios:
                print(f"[ERROR] No scenarios in category '{args.category}'.", file=sys.stderr)
                return 1
            payload = evaluate_scenarios(
                scenarios,
                algorithms=algorithms,
                measure_memory=args.memory,
            )
    except KeyError as exc:
        print(f"[ERROR] {exc.args[0]}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for entry in payload["results"]:
            _print_scenario_result(entry)
        summary = payload["summary"]
        print(
            f"Summary: {summary['passed']}/{summary['total']} scenarios passed, "
            f"{summary['failed']} failed."
        )
        if summary["failures"]:
            print("Failed scenarios: " + ", ".join(summary["failures"]))
        else:
            print("All scenarios matched the trusted reference.")

    return 0 if payload["summary"]["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
