"""
Result Visualization (Graphs).

Author: Aqil Ahmad (454880) — Member 3
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Usage (from the project root; needs `pip install -r requirements.txt`):
    python -m src.plot_results [--input results/experiments.csv] [--output-dir results]

Input contract — one CSV row per configuration, written by `src.experiments`:

    family             input family; the adverse repeated-prefix family is "adverse"
    algorithm          naive | kmp | rabin_karp
    n, m               text and pattern lengths
    case               search type, e.g. frequent | rare | absent
    modulus            Rabin–Karp modulus; empty for the other algorithms
    median_ms          median runtime in milliseconds
    comparisons        character comparisons
    spurious_hits      Rabin–Karp spurious hits (0 otherwise)
    peak_memory_bytes  tracemalloc peak

A runtime-vs-n curve needs several values of n at a fixed (family, case, m).
Figures use the largest Rabin–Karp modulus, except the spurious-hit figure, which
compares all of them. A figure without enough data is skipped with a message.
No numbers are produced or estimated here: only the rows in the CSV are drawn.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = ROOT / "results" / "experiments.csv"
DEFAULT_OUTPUT_DIR = ROOT / "results"
ADVERSE_FAMILY = "adverse"

# Colour and marker belong to the algorithm, so they match across all figures.
# The distinct markers keep series identifiable in greyscale print.
STYLES = {
    "naive": ("Naïve", "#257de0", "o"),
    "kmp": ("KMP", "#f47230", "s"),
    "rabin_karp": ("Rabin–Karp", "#00b894", "^"),
}
MODULUS_COLOURS = ("#6a4ce2", "#00b894", "#f2a600", "#ee7fac")

REQUIRED_COLUMNS = (
    "family", "algorithm", "n", "m", "case", "modulus",
    "median_ms", "comparisons", "spurious_hits", "peak_memory_bytes",
)


@dataclass(frozen=True)
class Row:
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


def load_rows(path: Path) -> list[Row]:
    """Read and type-check the experiment CSV."""
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
        rows = []
        for record in reader:
            if record["algorithm"] not in STYLES:
                raise ValueError(f"Unknown algorithm '{record['algorithm']}' in {path.name}")
            rows.append(Row(
                family=record["family"],
                algorithm=record["algorithm"],
                n=int(record["n"]),
                m=int(record["m"]),
                case=record["case"],
                modulus=int(record["modulus"]) if record["modulus"] else None,
                median_ms=float(record["median_ms"]),
                comparisons=int(record["comparisons"]),
                spurious_hits=int(record["spurious_hits"]),
                peak_memory_bytes=int(record["peak_memory_bytes"]),
            ))
    if not rows:
        raise ValueError(f"{path.name} has no data rows.")

    keys = [(r.family, r.algorithm, r.n, r.m, r.case, r.modulus) for r in rows]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{path.name} has duplicate configurations.")
    return rows


def primary_rows(rows: list[Row]) -> list[Row]:
    """Drop Rabin–Karp rows run with a deliberately small modulus."""
    normal = max((r.modulus for r in rows if r.modulus is not None), default=None)
    return [r for r in rows if r.modulus is None or r.modulus == normal]


def size_series(rows: list[Row], family: str) -> tuple[list[Row], str, int]:
    """
    Pick the (case, m) of `family` measured at the most values of n.

    Mixing pattern lengths or search types in one curve would be meaningless.
    """
    groups: dict[tuple[str, int], list[Row]] = defaultdict(list)
    for row in rows:
        if row.family == family:
            groups[(row.case, row.m)].append(row)
    if not groups:
        return [], "", 0
    (case, m), chosen = max(
        sorted(groups.items()), key=lambda item: len({r.n for r in item[1]})
    )
    return sorted(chosen, key=lambda r: r.n), case, m


def largest_common_setting(rows: list[Row], family: str) -> list[Row]:
    """Rows for the largest (n, m, case) of `family` covering the most algorithms."""
    groups: dict[tuple[int, int, str], list[Row]] = defaultdict(list)
    for row in rows:
        if row.family == family:
            groups[(row.n, row.m, row.case)].append(row)
    if not groups:
        return []
    return max(sorted(groups.items()), key=lambda item: (len(item[1]), item[0][0]))[1]


def _draw_size_lines(axes, series: list[Row]) -> None:
    for algorithm, (label, colour, marker) in STYLES.items():
        points = [r for r in series if r.algorithm == algorithm]
        if points:
            axes.plot([r.n for r in points], [r.median_ms for r in points],
                      color=colour, marker=marker, linewidth=2, markersize=7, label=label)
    axes.set_xscale("log")
    axes.set_yscale("log")
    axes.set_xlabel("Text length n (characters)")
    axes.set_ylabel("Median runtime (ms)")
    axes.grid(True, which="major", color="#e5e5e5", linewidth=0.8)


def _save(plt, figure, path: Path, caption: str) -> Path:
    figure.text(0.5, -0.02, caption, ha="center", va="top", fontsize=9, color="#666666", wrap=True)
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    return path


def plot_runtime_vs_n(plt, rows: list[Row], output_dir: Path) -> Optional[Path]:
    """One log-log panel per non-adverse input family."""
    panels = []
    for family in sorted({r.family for r in rows} - {ADVERSE_FAMILY}):
        series, case, m = size_series(rows, family)
        if len({r.n for r in series}) >= 2:
            panels.append((family, series, case, m))
    if not panels:
        return None

    columns = min(2, len(panels))
    grid_rows = (len(panels) + columns - 1) // columns
    figure, grid = plt.subplots(grid_rows, columns, figsize=(5.5 * columns, 4 * grid_rows),
                                squeeze=False, layout="constrained")
    for axes, (family, series, case, m) in zip(grid.flat, panels):
        _draw_size_lines(axes, series)
        axes.set_title(f"{family} ({case}, m = {m})")
        axes.legend(frameon=False)
    for axes in grid.flat[len(panels):]:
        axes.set_visible(False)
    return _save(plt, figure, output_dir / "fig_runtime_vs_n.png",
                 "Median runtime against text length for each input family (log–log scales).")


def plot_adverse(plt, rows: list[Row], output_dir: Path) -> Optional[Path]:
    """Repeated-prefix worst case for the naïve algorithm."""
    series, case, m = size_series(rows, ADVERSE_FAMILY)
    if len({r.n for r in series}) < 2:
        return None
    figure, axes = plt.subplots(figsize=(7, 4.5), layout="constrained")
    _draw_size_lines(axes, series)
    axes.set_title(f"Adverse repeated-prefix input ({case}, m = {m})")
    axes.legend(frameon=False)
    return _save(plt, figure, output_dir / "fig_adverse.png",
                 "Repeated-prefix input: the naïve method re-compares almost the whole "
                 "pattern at every shift.")


def plot_grouped_bars(plt, rows: list[Row], output_dir: Path, *, field: str,
                      ylabel: str, title: str, filename: str, caption: str,
                      log_scale: bool = False) -> Optional[Path]:
    """Compare one measure across algorithms at each family's largest setting."""
    families, settings = [], {}
    for family in sorted({r.family for r in rows}):
        chosen = largest_common_setting(rows, family)
        if chosen:
            families.append(family)
            settings[family] = {r.algorithm: r for r in chosen}
    present = [a for a in STYLES if any(a in s for s in settings.values())]
    if not present:
        return None

    width = 0.8 / len(present)
    figure, axes = plt.subplots(figsize=(max(7, 2.2 * len(families)), 4.5), layout="constrained")
    for slot, algorithm in enumerate(present):
        label, colour, _ = STYLES[algorithm]
        points = [(i + (slot - (len(present) - 1) / 2) * width,
                   getattr(settings[f][algorithm], field))
                  for i, f in enumerate(families) if algorithm in settings[f]]
        bars = axes.bar([x for x, _ in points], [v for _, v in points],
                        width=width * 0.92, color=colour, label=label)
        axes.bar_label(bars, labels=[f"{v:,.3g}" if v < 1000 else f"{v / 1000:,.0f}k"
                                     for _, v in points], fontsize=8, padding=2)
    ticks = [f"{f}\nn={next(iter(settings[f].values())).n:,}, "
             f"m={next(iter(settings[f].values())).m}" for f in families]
    axes.set_xticks(range(len(families)), ticks)
    tallest = max(1, max(getattr(r, field) for s in settings.values() for r in s.values()))
    if log_scale:
        axes.set_yscale("symlog", linthresh=1)  # symlog keeps zero-valued bars valid
    axes.set_ylim(bottom=0, top=tallest * (4 if log_scale else 1.2))
    axes.set_ylabel(ylabel)
    axes.set_title(title)
    axes.legend(frameon=False, ncol=len(present))
    return _save(plt, figure, output_dir / filename, caption)


def plot_spurious_hits(plt, rows: list[Row], output_dir: Path) -> Optional[Path]:
    """Rabin–Karp false hash matches for each modulus, per input family."""
    rk_rows = [r for r in rows if r.algorithm == "rabin_karp" and r.modulus is not None]
    moduli = sorted({r.modulus for r in rk_rows})
    if len(moduli) < 2:
        return None

    groups: dict[tuple[str, int, int, str], dict[int, Row]] = defaultdict(dict)
    for row in rk_rows:
        groups[(row.family, row.n, row.m, row.case)][row.modulus] = row
    # For each family, the largest setting measured with the most moduli.
    chosen: dict[str, dict[int, Row]] = {}
    for key, by_modulus in sorted(groups.items()):
        best = chosen.get(key[0])
        if best is None or (len(by_modulus), key[1]) > (len(best), next(iter(best.values())).n):
            chosen[key[0]] = by_modulus

    families = sorted(chosen)
    width = 0.8 / len(moduli)
    figure, axes = plt.subplots(figsize=(max(7, 2.2 * len(families)), 4.5), layout="constrained")
    for slot, modulus in enumerate(moduli):
        points = [(i + (slot - (len(moduli) - 1) / 2) * width, chosen[f][modulus].spurious_hits)
                  for i, f in enumerate(families) if modulus in chosen[f]]
        bars = axes.bar([x for x, _ in points], [v for _, v in points], width=width * 0.92,
                        color=MODULUS_COLOURS[slot % len(MODULUS_COLOURS)],
                        label=f"q = {modulus:,}")
        axes.bar_label(bars, labels=[f"{v:,}" for _, v in points], fontsize=8, padding=2)
    ticks = [f"{f}\nn={next(iter(chosen[f].values())).n:,}, "
             f"m={next(iter(chosen[f].values())).m}" for f in families]
    axes.set_xticks(range(len(families)), ticks)
    axes.set_yscale("symlog", linthresh=1)
    axes.set_ylim(bottom=0, top=max(1, max(r.spurious_hits for r in rk_rows)) * 4)
    axes.set_ylabel("Spurious hash hits (count)")
    axes.set_title("Rabin–Karp collisions by modulus")
    axes.legend(frameon=False)
    return _save(plt, figure, output_dir / "fig_spurious_hits.png",
                 "Windows whose hash equalled the pattern hash but failed verification.")


def generate_plots(input_path: Path = DEFAULT_INPUT,
                   output_dir: Path = DEFAULT_OUTPUT_DIR) -> list[Path]:
    """
    Generate matplotlib figures from raw experiment results.

    Returns:
        Paths of the figures written.
    """
    import matplotlib

    matplotlib.use("Agg")  # file output only; no display needed
    import matplotlib.pyplot as plt

    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "axes.axisbelow": True})

    all_rows = load_rows(input_path)
    rows = primary_rows(all_rows)
    output_dir.mkdir(parents=True, exist_ok=True)

    figures = {
        "runtime vs n": plot_runtime_vs_n(plt, rows, output_dir),
        "adverse case": plot_adverse(plt, rows, output_dir),
        "comparisons": plot_grouped_bars(
            plt, rows, output_dir, field="comparisons",
            ylabel="Character comparisons (log scale)", title="Character comparisons",
            filename="fig_comparisons.png", log_scale=True,
            caption="Rabin–Karp counts verification comparisons only; hash work is not included."),
        "peak memory": plot_grouped_bars(
            plt, rows, output_dir, field="peak_memory_bytes",
            ylabel="Peak traced memory (bytes)", title="Peak memory during search",
            filename="fig_memory.png",
            caption="tracemalloc peak during the search, including the list of match positions."),
        "spurious hits": plot_spurious_hits(plt, all_rows, output_dir),
    }
    for name, path in figures.items():
        if path is None:
            print(f"Skipped {name}: not enough data in {input_path.name}.")
    return [path for path in figures.values() if path is not None]


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Plot the experiment results.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args(argv)

    try:
        written = generate_plots(args.input, args.output_dir)
    except ImportError:
        print("[ERROR] matplotlib is required: pip install -r requirements.txt", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    for path in written:
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
