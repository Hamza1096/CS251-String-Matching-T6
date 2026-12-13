"""
Result Visualization (Graphs & Tables).

Assigned to: Aqil Ahmad (454880) — Member 3
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

TODO (Aqil):
1. Read raw experimental results produced by `src.experiments` from `results/`.
2. Generate `matplotlib` figures saved to `results/` with:
   - Labelled axes and units (e.g. text length n in characters, median runtime in ms)
   - Clear legends and readable scales
   - Explanatory captions
3. Cover the comparisons required by the proposal:
   - Runtime vs n across input families (natural, log, random small/large alphabet)
   - Adverse repeated-prefix case (Naïve O(nm) blow-up vs KMP/Rabin–Karp)
   - Character comparisons across algorithms
   - Rabin–Karp spurious hits (small modulus vs normal modulus)
   - Peak memory usage comparison
"""

from __future__ import annotations


def generate_plots() -> None:
    """
    Generate matplotlib figures from raw experiment results.

    TODO (Aqil): Implement plotting scripts.
    """
    raise NotImplementedError(
        "Graph generation is assigned to Aqil Ahmad (Member 3)."
    )


if __name__ == "__main__":
    generate_plots()
