"""
Rabin–Karp Exact String-Matching Algorithm (Rolling Hash + Explicit Verification).

Author: Aqil Ahmad (454880) — Member 3
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Algorithm Overview:
    Treats a length-m string as a base-`base` number reduced modulo `modulus`:

        H(s) = (s[0]*base^(m-1) + s[1]*base^(m-2) + ... + s[m-1]) mod modulus

    The hash of each text window follows from the previous one in O(1) by removing
    the outgoing character and appending the incoming one. Equal strings always
    have equal hashes, but unequal strings may collide, so every hash hit is
    verified character by character before it is reported.

Complexity (tied to this implementation):
    - Preprocessing:    O(m) to hash the pattern and the first window.
    - Expected time:    O(n + m + occ*m), where occ is the number of matches and
                        the modulus is large enough that collisions are rare.
    - Worst-case time:  O(n * m), when nearly every window is a hash hit
                        (many true matches, or many collisions).
    - Auxiliary space:  O(1) beyond the output list of match positions.

Counting convention:
    `comparisons` counts character comparisons made during verification only,
    matching the naïve algorithm's unit. Hash arithmetic and integer hash
    comparisons are not counted.
"""

from __future__ import annotations

from src.problem_model import SearchResult, validate_inputs

DEFAULT_BASE = 256
DEFAULT_MODULUS = 1_000_000_007


def rabin_karp_search(
    text: str,
    pattern: str,
    base: int = DEFAULT_BASE,
    modulus: int = DEFAULT_MODULUS,
) -> SearchResult:
    """
    Find all exact, case-sensitive occurrences of `pattern` in `text` using Rabin–Karp.

    Overlapping occurrences are included. A small `modulus` never changes the
    positions returned; it only increases `spurious_hits` and verification work.

    Raises:
        TypeError: If `text` or `pattern` is not a str.
        ValueError: If `pattern` is empty, or `base` or `modulus` is below 1.
    """
    n, m = validate_inputs(text, pattern)
    if base < 1 or modulus < 1:
        raise ValueError("base and modulus must be positive integers.")

    result = SearchResult(algorithm="rabin_karp", text_length=n, pattern_length=m)
    if m > n:
        return result

    # Weight of the window's leading character: base^(m-1) mod modulus.
    leading_weight = pow(base, m - 1, modulus)

    pattern_hash = 0
    window_hash = 0
    for k in range(m):
        pattern_hash = (pattern_hash * base + ord(pattern[k])) % modulus
        window_hash = (window_hash * base + ord(text[k])) % modulus

    last_shift = n - m
    for i in range(last_shift + 1):
        # Invariant: window_hash == H(text[i : i + m]).
        if window_hash == pattern_hash:
            j = 0
            while j < m:
                result.comparisons += 1
                if text[i + j] != pattern[j]:
                    break
                j += 1
            if j == m:
                result.positions.append(i)
            else:
                result.spurious_hits += 1

        if i < last_shift:
            # Drop text[i], shift by one digit, append text[i + m]. Python's %
            # is non-negative for a positive modulus, so no correction is needed.
            window_hash = (
                (window_hash - ord(text[i]) * leading_weight) * base + ord(text[i + m])
            ) % modulus

    result.count = len(result.positions)
    return result


if __name__ == "__main__":
    from src.run_algorithm import main as _cli_main

    raise SystemExit(_cli_main(default_algorithm="rabin_karp"))
