"""
Problem Model for Exact String Matching (Topic T6).

Author: Hamza Sultan (458446) — Member 1
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

Formal Problem Definition:
- Input:
    T : text string of length n >= 0 (read as a character sequence)
    P : non-empty pattern string of length m >= 1
- Output:
    Every 0-based starting index i in [0, n - m] such that
    T[i : i + m] == P, in ascending order, plus the total count.
    Overlapping occurrences are included.
- Constraints:
    Exact, case-sensitive matching; one pattern per run.
    If m > n, the output is an empty list [] with count 0.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SearchResult:
    """Standardized output container shared by all string-matching algorithms."""

    algorithm: str
    text_length: int
    pattern_length: int
    positions: list[int] = field(default_factory=list)
    count: int = 0
    comparisons: int = 0
    spurious_hits: int = 0
    elapsed_seconds: Optional[float] = None
    peak_memory_bytes: Optional[int] = None


def validate_inputs(text: str, pattern: str) -> tuple[int, int]:
    """
    Validate that text and pattern conform to the problem model.

    Returns:
        (n, m) where n = len(text) and m = len(pattern).

    Raises:
        TypeError: If text or pattern is not a str.
        ValueError: If pattern is empty (m == 0).
    """
    if not isinstance(text, str) or not isinstance(pattern, str):
        raise TypeError("Both text and pattern must be strings (str).")
    if len(pattern) == 0:
        raise ValueError("Pattern must be non-empty (m >= 1).")
    return len(text), len(pattern)


def reference_find_all(text: str, pattern: str) -> list[int]:
    """
    Trusted reference matcher using Python's built-in str.find loop.

    Advances by (idx + 1) after each match so overlapping occurrences
    are included, matching the formal problem specification.
    """
    validate_inputs(text, pattern)
    positions: list[int] = []
    start = 0
    while True:
        idx = text.find(pattern, start)
        if idx == -1:
            break
        positions.append(idx)
        start = idx + 1
    return positions


def offset_to_line_column(text: str, offset: int) -> tuple[int, int]:
    """
    Convert a 0-based character offset in text to 1-based (line, column).

    Raises:
        ValueError: If offset is out of [0, len(text)].
    """
    if offset < 0 or offset > len(text):
        raise ValueError(f"Offset {offset} is out of bounds for text of length {len(text)}.")
    line = text.count("\n", 0, offset) + 1
    last_newline = text.rfind("\n", 0, offset)
    column = offset + 1 if last_newline == -1 else offset - last_newline
    return line, column
