"""
Knuth–Morris–Pratt (KMP) Exact String-Matching Algorithm.

Assigned to: Zakriya Mansoor (458368) — Member 2
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

TODO (Zakriya):
1. Implement `compute_lps(pattern: str) -> tuple[list[int], int]` (or return just
   `list[int]` and track comparisons) to build the Longest Proper Prefix-Suffix
   (failure) array of length m.
2. Implement `kmp_search(text: str, pattern: str) -> SearchResult`:
   - Call `validate_inputs(text, pattern)` from `src.problem_model`.
   - Handle `m > n` by returning `SearchResult(algorithm="kmp", text_length=n, pattern_length=m)`.
   - Find all exact, case-sensitive starting positions (including overlapping matches:
     when `j == m`, record `i - m`, then set `j = lps[j - 1]`).
   - Count character comparisons in `comparisons` (both during LPS construction and
     text scanning, or document the exact counting convention in the report).
   - Return a `SearchResult` instance.
3. Write the correctness reasoning and worst-case time/space complexity analysis
   (O(n + m) time, O(m) auxiliary space for the LPS array) in the final report.
"""

from __future__ import annotations

from src.problem_model import SearchResult, validate_inputs


def compute_lps(pattern: str) -> list[int]:
    """
    Build the KMP failure / prefix function (LPS array) for `pattern`.

    TODO (Zakriya): Replace NotImplementedError with your implementation.
    """
    raise NotImplementedError(
        "compute_lps is assigned to Zakriya Mansoor (Member 2)."
    )


def kmp_search(text: str, pattern: str) -> SearchResult:
    """
    Find all exact, case-sensitive occurrences of `pattern` in `text` using KMP.

    TODO (Zakriya): Replace NotImplementedError with your implementation.
    Should return SearchResult(algorithm="kmp", text_length=n, pattern_length=m,
    positions=..., count=..., comparisons=...).
    """
    validate_inputs(text, pattern)
    raise NotImplementedError(
        "kmp_search is assigned to Zakriya Mansoor (Member 2)."
    )
