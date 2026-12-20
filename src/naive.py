"""
Naïve Exact String-Matching Algorithm.

Author: Hamza Sultan (458446) — Member 1
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Algorithm Overview:
    Slides the pattern P (length m) across every valid alignment i in
    [0, n - m] of text T (length n). At each alignment, compares characters
    left-to-right from j = 0 up to m - 1, stopping early on the first mismatch.
    If all m characters match, i is recorded.

Complexity (tied to this implementation):
    - Worst-case time:  O((n - m + 1) * m) = O(n * m), e.g. T = 'a'*n, P = 'a'*(m-1)+'b'.
    - Best-case time:   O(n - m + 1) = O(n) when T[i] != P[0] at every shift.
    - Auxiliary space:  O(1) extra space beyond the output list of match positions.
"""

from __future__ import annotations

from src.problem_model import SearchResult, validate_inputs


def naive_search(text: str, pattern: str) -> SearchResult:
    """
    Find all exact, case-sensitive occurrences of `pattern` in `text`.

    Overlapping occurrences are included. Counts every character comparison
    (`text[i + j] == pattern[j]`) for experimental evaluation.
    """
    n, m = validate_inputs(text, pattern)
    positions: list[int] = []
    comparisons = 0

    if m > n:
        return SearchResult(
            algorithm="naive",
            text_length=n,
            pattern_length=m,
            positions=positions,
            count=0,
            comparisons=0,
        )

    # Check each valid starting shift i in [0, n - m].
    for i in range(n - m + 1):
        j = 0
        while j < m:
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            positions.append(i)

    return SearchResult(
        algorithm="naive",
        text_length=n,
        pattern_length=m,
        positions=positions,
        count=len(positions),
        comparisons=comparisons,
    )


if __name__ == "__main__":
    from src.run_algorithm import main as _cli_main

    raise SystemExit(_cli_main(default_algorithm="naive"))
