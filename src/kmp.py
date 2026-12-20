"""Knuth-Morris-Pratt (KMP) Exact String-Matching Algorithm.

Author: Zakriya Mansoor (458368) — Member 2
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Algorithm Overview:
    KMP preprocesses the pattern P (length m) into a Longest Proper
    Prefix-Suffix (LPS) array, also called the prefix/failure function:

        lps[q] = length of the longest proper prefix of P[0..q]
                 that is also a suffix of P[0..q]

    While scanning the text T (length n) from left to right, KMP keeps the
    state j = number of pattern characters matched so far. On a mismatch
    with j > 0, the LPS array tells us the next state without re-reading
    text characters, so the text index i never moves backwards. On a full
    match (j == m), position i - m is recorded and j falls back to
    lps[m - 1] so overlapping matches are reported.

Complexity (tied to this implementation):
    - Preprocessing (LPS array): O(m) time, O(m) auxiliary space.
    - Search:                   O(n + m) total time, because i increases at
                                most n times and each fallback strictly
                                decreases j, which increases at most once per
                                text character.
    - Auxiliary space:          O(m) for the LPS array beyond the output list.
    - Best / average / worst:   O(n + m) on every input; this is the key
                                advantage over naive O(n * m) worst case.

Counting convention:
    `comparisons` counts every character comparison made both while building
    the LPS array and while scanning the text. Comparisons of integer indices
    and loop arithmetic are not counted.
"""

from __future__ import annotations

from src.problem_model import SearchResult, validate_inputs


def _build_lps(pattern: str) -> tuple[list[int], int]:
    """
    Build the LPS array for `pattern` and return it with its comparison count.

    `length` is the length of the longest prefix of pattern[0..i] that is
    also a suffix ending at i - 1 (the previous state). Each iteration advances
    i or falls back to a shorter candidate border, so the loop runs in O(m)
    time overall.
    """
    m = len(pattern)
    lps = [0] * m
    if m == 0:
        return lps, 0

    comparisons = 0
    length = 0
    i = 1
    while i < m:
        comparisons += 1
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length > 0:
            length = lps[length - 1]
        else:
            # No proper border and pattern[i] != pattern[0].
            lps[i] = 0
            i += 1
    return lps, comparisons


def compute_lps(pattern: str) -> list[int]:
    """
    Build the KMP failure / prefix function (LPS array) for `pattern`.

    For each index q, lps[q] is the length of the longest proper prefix of
    pattern[0..q] that is also a suffix of pattern[0..q]. The array has the
    same length as `pattern`; an empty pattern returns an empty list.

    Examples:
        compute_lps("ababaca") == [0, 0, 1, 2, 3, 0, 1]
        compute_lps("aaaa")    == [0, 1, 2, 3]
    """
    lps, _ = _build_lps(pattern)
    return lps


def kmp_search(text: str, pattern: str) -> SearchResult:
    """
    Find all exact, case-sensitive occurrences of `pattern` in `text` using KMP.

    Overlapping occurrences are included. Returns a SearchResult with
    algorithm="kmp", all ascending match positions, their count, and the
    number of character comparisons made during LPS construction and scanning.

    Raises:
        TypeError: If `text` or `pattern` is not a str.
        ValueError: If `pattern` is empty (m == 0).
    """
    n, m = validate_inputs(text, pattern)
    result = SearchResult(algorithm="kmp", text_length=n, pattern_length=m)
    if m > n:
        return result

    lps, comparisons = _build_lps(pattern)

    # Bind locals for the inner loop; the text index i only moves forward.
    positions = result.positions
    text_local = text
    pattern_local = pattern
    lps_local = lps
    j = 0
    i = 0
    while i < n:
        comparisons += 1
        if text_local[i] == pattern_local[j]:
            i += 1
            j += 1
            if j == m:
                positions.append(i - m)
                # Allow overlapping matches by falling back to the longest border.
                j = lps_local[j - 1]
        elif j > 0:
            # Reuse the already-matched prefix; do not re-read text[i].
            j = lps_local[j - 1]
        else:
            i += 1

    result.count = len(positions)
    result.comparisons = comparisons
    return result


if __name__ == "__main__":
    from src.run_algorithm import main as _cli_main

    raise SystemExit(_cli_main(default_algorithm="kmp"))
