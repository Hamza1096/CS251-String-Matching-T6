"""
Rabin–Karp Exact String-Matching Algorithm (Rolling Hash + Explicit Verification).

Assigned to: Aqil Ahmad (454880) — Member 3
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

TODO (Aqil):
1. Implement `rabin_karp_search(text: str, pattern: str, base: int = 256, modulus: int = 1_000_000_007) -> SearchResult`:
   - Call `validate_inputs(text, pattern)` from `src.problem_model`.
   - Handle `m > n` by returning `SearchResult(algorithm="rabin_karp", text_length=n, pattern_length=m)`.
   - Compute initial hash for `pattern` and first window `text[0:m]` using `ord(ch)`.
   - Slide the window across `text` with O(1) rolling hash updates.
   - Whenever window hash == pattern hash, perform explicit character-by-character
     verification (counting character comparisons).
   - If verification fails, increment `spurious_hits` by 1.
   - Include overlapping occurrences.
   - Return `SearchResult` with `algorithm="rabin_karp"`, `positions`, `count`,
     `comparisons`, and `spurious_hits`.
2. Support configurable `modulus` so the experiment harness can run both:
   - A normal large prime modulus (e.g. 1_000_000_007)
   - A deliberately small modulus (e.g. 11 or 101) to measure hash collisions / spurious hits.
3. Write the correctness reasoning and complexity analysis (O(n + m) expected,
   O(n * m) worst-case under adversarial collisions, O(1) auxiliary space) in the report.
"""

from __future__ import annotations

from src.problem_model import SearchResult, validate_inputs


def rabin_karp_search(
    text: str,
    pattern: str,
    base: int = 256,
    modulus: int = 1_000_000_007,
) -> SearchResult:
    """
    Find all exact, case-sensitive occurrences of `pattern` in `text` using Rabin–Karp.

    TODO (Aqil): Replace NotImplementedError with your implementation.
    """
    validate_inputs(text, pattern)
    raise NotImplementedError(
        "rabin_karp_search is assigned to Aqil Ahmad (Member 3)."
    )
