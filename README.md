# CS-251 Group 2 — Topic T6: String Matching

This README section documents **Hamza Sultan's assigned contribution only**. The group must independently complete and review all implementation, algorithm analysis, experiments, and final submission content, in line with the course academic-integrity rules.

## Hamza's assigned work

- Define the problem model: text `T`, one pattern `P`, every exact case-sensitive match position, and the total count. Overlapping matches are included.
- Independently implement the naïve string-matching algorithm in `src/`.
- Independently prepare hand-checkable cases in `tests/`, including no match, one match, overlapping matches, one-character pattern, pattern equal to text, longer pattern, and matches at the beginning/end.
- Contribute to proposal/report editing. Each member must independently write and defend the correctness and complexity discussion for the algorithm they implement.

## Planned project layout

- `src/` — group algorithm implementations and command-line entry point
- `tests/` — hand-checkable correctness inputs and checks
- `data/` — permitted case-study input or instructions/source citation for obtaining it
- `results/` — raw experiment output, tables, and figures
- `report/` — final report
- `presentation/` — presentation slides

## Requirements applying to the group

The proposal specifies exact, case-sensitive matching of one pattern against a text, reporting all starting offsets and the count, including overlapping occurrences. The case study is searching server/application logs; offsets should be mapped to line numbers. The group compares naïve search, Rabin–Karp, and KMP on common inputs, validates output against an independent reference, and reports controlled experiments. The course brief requires a reproducible command-line project package, test inputs, raw results, figures, report, and presentation.

## Running the project

The runnable command and required Python version should be added by the group after the command-line interface and dependency choices have been implemented and verified. Run from the project root and use the same input for each algorithm comparison. Record the environment and experimental settings in the final report.

## Individual contribution

Hamza Sultan (458446): problem model, naïve algorithm, hand-checkable test suite, and proposal/report editing.
