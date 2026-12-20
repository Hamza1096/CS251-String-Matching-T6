"""
Web GUI for Topic T6: Exact String Matching (CS-251 Group 2).

Run from the project root (Windows CMD):
    python run_web.py
    python -m src.web_app --port 5000

Then open http://127.0.0.1:5000 in a browser.

The GUI is the graphical version of the project. It offers:
    * custom text/pattern search with every algorithm and Rabin-Karp modulus,
    * every edge-case and proposal scenario from src/scenarios.py,
    * the server-log case study,
    * quick controlled experiments and figure regeneration,
    * the unit-test suite.

Every scenario card also shows the exact Windows CMD command, so each test can
be run both in the GUI and from the command line.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from flask import Flask, jsonify, render_template, request, send_from_directory

from src.case_study import LineIndex, run_case_study
from src.experiments import DEFAULT_SEED, run_experiment_suite
from src.log_generator import DEFAULT_LINES
from src.plot_results import generate_plots
from src.problem_model import reference_find_all
from src.rabin_karp import DEFAULT_BASE, DEFAULT_MODULUS
from src.run_algorithm import read_text_exact
from src.scenarios import (
    ALGORITHM_LABELS,
    ALGORITHMS,
    CATEGORY_LABELS,
    evaluate_scenario,
    evaluate_scenarios,
    get_scenario,
    list_scenarios,
    scenario_to_dict,
)
from src.scenarios import export_edge_case_files

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
DATA_DIR = ROOT / "data"
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

# Files that the GUI can load into the custom-search text box.
SAMPLE_FILES = {
    "server_log": DATA_DIR / "server_log.txt",
    "log_excerpt": ROOT / "tests" / "sample_log_input.txt",
}
SAMPLE_LABELS = {
    "server_log": "data\\server_log.txt (generated case-study log, 5000 lines)",
    "log_excerpt": "tests\\sample_log_input.txt (hand-checked 5-line excerpt)",
}


def _positions_preview(positions: list[int], limit: int = 100) -> tuple[list[int], bool]:
    return positions[:limit], len(positions) > limit


def _line_preview(text: str, positions: list[int], limit: int = 20) -> list[dict]:
    if not positions:
        return []
    index = LineIndex(text)
    entries = []
    for position in positions[:limit]:
        line, column = index.locate(position)
        entries.append({"offset": position, "line": line, "column": column})
    return entries


def _search_response(payload: dict) -> dict:
    text = payload.get("text")
    pattern = payload.get("pattern")
    if not isinstance(text, str) or not isinstance(pattern, str):
        raise TypeError("Both text and pattern must be strings.")

    algorithm = str(payload.get("algorithm", "all"))
    if algorithm not in ("all", *ALGORITHMS):
        raise ValueError(f"Unknown algorithm '{algorithm}'.")

    try:
        base = int(payload.get("base", DEFAULT_BASE))
        modulus = int(payload.get("modulus", DEFAULT_MODULUS))
    except (TypeError, ValueError):
        raise ValueError("Base and modulus must be integers.") from None
    if base < 1 or modulus < 1:
        raise ValueError("Base and modulus must be positive integers.")
    measure_memory = bool(payload.get("measure_memory", False))
    selected = list(ALGORITHMS) if algorithm == "all" else [algorithm]

    expected = reference_find_all(text, pattern)
    preview, truncated = _positions_preview(expected)

    results: dict[str, dict] = {}
    for name in selected:
        if name == "rabin_karp":
            from src.rabin_karp import rabin_karp_search

            fn = rabin_karp_search
        elif name == "kmp":
            from src.kmp import kmp_search

            fn = kmp_search
        else:
            from src.naive import naive_search

            fn = naive_search

        def invoke():
            if name == "rabin_karp":
                return fn(text, pattern, base=base, modulus=modulus)
            return fn(text, pattern)

        start = time.perf_counter()
        search_result = invoke()
        elapsed = time.perf_counter() - start

        peak = None
        if measure_memory:
            import tracemalloc

            tracemalloc.start()
            try:
                invoke()
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()

        positions_preview, positions_truncated = _positions_preview(search_result.positions)
        results[name] = {
            "algorithm": name,
            "label": ALGORITHM_LABELS[name],
            "positions_preview": positions_preview,
            "positions_truncated": positions_truncated,
            "count": search_result.count,
            "comparisons": search_result.comparisons,
            "spurious_hits": search_result.spurious_hits,
            "elapsed_ms": round(elapsed * 1000.0, 6),
            "peak_memory_bytes": peak,
            "matches_reference": search_result.positions == expected,
            "passed": search_result.positions == expected and search_result.count == len(expected),
        }

    return {
        "ok": True,
        "algorithm": algorithm,
        "n": len(text),
        "m": len(pattern),
        "base": base,
        "modulus": modulus,
        "reference": {
            "positions_preview": preview,
            "positions_truncated": truncated,
            "count": len(expected),
            "lines_preview": _line_preview(text, expected),
        },
        "results": results,
        "all_match_reference": all(item["matches_reference"] for item in results.values()),
    }


def create_app() -> Flask:
    app = Flask(__name__, template_folder=str(TEMPLATE_DIR))
    app.json.ensure_ascii = False

    @app.get("/")
    def index():
        scenarios = [scenario_to_dict(scenario) for scenario in list_scenarios()]
        categories = [
            {"id": category, "label": CATEGORY_LABELS.get(category, category)}
            for category in dict.fromkeys(scenario["category"] for scenario in scenarios)
        ]
        figures = sorted(
            path.name for path in RESULTS_DIR.glob("fig_*.png")
        )
        return render_template(
            "index.html",
            scenarios=scenarios,
            categories=categories,
            algorithms=ALGORITHMS,
            algorithm_labels=ALGORITHM_LABELS,
            sample_labels=SAMPLE_LABELS,
            figures=figures,
            results_dir="results",
        )

    @app.get("/api/scenarios")
    def api_scenarios():
        category = request.args.get("category")
        scenarios = [scenario_to_dict(scenario) for scenario in list_scenarios(category)]
        return jsonify({"ok": True, "scenarios": scenarios, "categories": CATEGORY_LABELS})

    @app.get("/api/sample")
    def api_sample():
        name = request.args.get("name", "log_excerpt")
        if name not in SAMPLE_FILES:
            return jsonify({"ok": False, "error": f"Unknown sample file '{name}'."}), 404
        path = SAMPLE_FILES[name]
        try:
            text = read_text_exact(path)
        except OSError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500
        return jsonify(
            {
                "ok": True,
                "name": name,
                "label": SAMPLE_LABELS.get(name, path.name),
                "path": str(path.relative_to(ROOT)),
                "length": len(text),
                "text": text,
            }
        )

    @app.post("/api/search")
    def api_search():
        payload = request.get_json(silent=True) or {}
        try:
            return jsonify(_search_response(payload))
        except (ValueError, TypeError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @app.post("/api/scenario")
    def api_scenario():
        payload = request.get_json(silent=True) or {}
        scenario_id = payload.get("id") or payload.get("scenario")
        if not scenario_id:
            return jsonify({"ok": False, "error": "Provide a scenario id."}), 400
        algorithm = str(payload.get("algorithm", "all"))
        if algorithm not in ("all", *ALGORITHMS):
            return jsonify({"ok": False, "error": f"Unknown algorithm '{algorithm}'."}), 400
        selected = ALGORITHMS if algorithm == "all" else (algorithm,)
        try:
            entry = evaluate_scenario(
                get_scenario(str(scenario_id)),
                algorithms=selected,
                measure_memory=bool(payload.get("measure_memory", False)),
            )
        except KeyError as exc:
            return jsonify({"ok": False, "error": str(exc.args[0])}), 404
        except (ValueError, TypeError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify(entry)

    @app.post("/api/scenarios/run-all")
    def api_scenarios_run_all():
        payload = request.get_json(silent=True) or {}
        category = payload.get("category") or None
        algorithm = str(payload.get("algorithm", "all"))
        if algorithm not in ("all", *ALGORITHMS):
            return jsonify({"ok": False, "error": f"Unknown algorithm '{algorithm}'."}), 400
        selected = ALGORITHMS if algorithm == "all" else (algorithm,)
        scenarios = list_scenarios(category)
        if not scenarios:
            return jsonify({"ok": False, "error": f"No scenarios in category '{category}'."}), 400
        result = evaluate_scenarios(
            scenarios,
            algorithms=selected,
            measure_memory=bool(payload.get("measure_memory", False)),
        )
        return jsonify({"ok": True, **result})

    @app.post("/api/case-study")
    def api_case_study():
        payload = request.get_json(silent=True) or {}
        try:
            lines = int(payload.get("lines", DEFAULT_LINES))
            seed = int(payload.get("seed", DEFAULT_SEED))
            if lines < 1 or lines > 20000:
                raise ValueError("lines must be between 1 and 20000.")
            raw_patterns = payload.get("patterns", "")
            if isinstance(raw_patterns, str):
                patterns = [p.strip() for p in re.split(r"[,\n]", raw_patterns) if p.strip()]
            elif isinstance(raw_patterns, list):
                patterns = [str(p).strip() for p in raw_patterns if str(p).strip()]
            else:
                raise ValueError("patterns must be text or a list of strings.")
            passed = run_case_study(
                patterns=patterns or None,
                output_dir=RESULTS_DIR,
                lines=lines,
                seed=seed,
            )
        except (ValueError, TypeError, OSError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        summary_path = RESULTS_DIR / "case_study_summary.md"
        summary = summary_path.read_text(encoding="utf-8") if summary_path.is_file() else ""
        return jsonify(
            {
                "ok": True,
                "passed": passed,
                "summary": summary,
                "lines": lines,
                "seed": seed,
                "patterns": patterns or "default case-study patterns",
            }
        )

    @app.post("/api/experiments/quick")
    def api_quick_experiments():
        payload = request.get_json(silent=True) or {}
        try:
            seed = int(payload.get("seed", DEFAULT_SEED))
            repetitions = int(payload.get("repetitions", 2))
            if repetitions < 1 or repetitions > 10:
                raise ValueError("repetitions must be between 1 and 10.")
        except (ValueError, TypeError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

        output_dir = RESULTS_DIR / "quick"
        start = time.perf_counter()
        try:
            rows = run_experiment_suite(
                output_dir=output_dir,
                seed=seed,
                repetitions=repetitions,
                sizes=(2_000, 10_000),
                adverse_sizes=(1_000, 4_000, 10_000),
            )
        except (OSError, ValueError, AssertionError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500
        elapsed = time.perf_counter() - start
        table = [
            {
                "family": row.family,
                "case": row.case,
                "algorithm": row.algorithm,
                "n": row.n,
                "m": row.m,
                "modulus": row.modulus,
                "median_ms": round(row.median_ms, 6),
                "comparisons": row.comparisons,
                "spurious_hits": row.spurious_hits,
                "peak_memory_bytes": row.peak_memory_bytes,
                "match_count": row.match_count,
            }
            for row in rows
        ]
        return jsonify(
            {
                "ok": True,
                "seed": seed,
                "repetitions": repetitions,
                "row_count": len(table),
                "elapsed_seconds": round(elapsed, 2),
                "output_dir": str(output_dir.relative_to(ROOT)).replace("\\", "/"),
                "rows": table,
            }
        )

    @app.post("/api/plots")
    def api_plots():
        try:
            written = generate_plots(RESULTS_DIR / "experiments.csv", RESULTS_DIR)
        except ImportError:
            return jsonify(
                {"ok": False, "error": "matplotlib is not installed. Run: python -m pip install -r requirements.txt"}
            ), 500
        except (OSError, ValueError) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify(
            {
                "ok": True,
                "files": sorted(path.name for path in written),
                "figures": sorted(path.name for path in RESULTS_DIR.glob("fig_*.png")),
            }
        )

    @app.post("/api/tests")
    def api_tests():
        try:
            completed = subprocess.run(
                [sys.executable, "-m", "unittest", "discover"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500
        output = (completed.stdout or "") + (completed.stderr or "")
        return jsonify(
            {
                "ok": True,
                "passed": completed.returncode == 0,
                "returncode": completed.returncode,
                "output": output[-20000:],
            }
        )

    @app.get("/results/<path:filename>")
    def result_file(filename: str):
        return send_from_directory(str(RESULTS_DIR), filename)

    @app.post("/api/export-edge-cases")
    def api_export_edge_cases():
        try:
            paths = export_edge_case_files()
        except OSError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500
        return jsonify(
            {
                "ok": True,
                "count": len(paths),
                "directory": str(paths[0].parent.relative_to(ROOT)).replace("\\", "/") if paths else "data/edge_cases",
            }
        )

    return app


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the web GUI for CS-251 Group 2, Topic T6.")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=5000, help="Port to bind (default: 5000).")
    parser.add_argument("--debug", action="store_true", help="Enable Flask debug mode.")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    app = create_app()
    print(f"Starting string-matching web GUI at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
