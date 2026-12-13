"""
Case Study: Searching Server/Application Logs.

Assigned to: Aqil Ahmad (454880) — Member 3
Course: CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)

TODO (Aqil):
1. Obtain a permitted public log subset from Loghub (Apache or OpenSSH, with license
   checked and cited) OR generate a realistic seeded log file in `data/` with known
   planted patterns (e.g. "Failed password", specific IP addresses, "ERROR").
2. Load the log file as a single text T and run all three algorithms (`naive_search`,
   `kmp_search`, `rabin_karp_search`) for each pattern P.
3. Convert reported 0-based character offsets to 1-based line numbers using
   `offset_to_line_column` from `src.problem_model`.
4. Validate results against `reference_find_all` (Python `str.find` loop),
   `grep -b -o`, and a hand-checked excerpt / planted pattern positions.
5. Interpret the output in the log-analysis context (e.g. failed login counts per IP,
   repeated error locations) for the final report.
"""

from __future__ import annotations


def run_case_study() -> None:
    """
    Execute the log-searching case study and validate outputs.

    TODO (Aqil): Implement the case study runner and validation.
    """
    raise NotImplementedError(
        "Case study data and validation are assigned to Aqil Ahmad (Member 3)."
    )


if __name__ == "__main__":
    run_case_study()
