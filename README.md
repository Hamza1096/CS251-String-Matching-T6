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

Requires Python 3.9 or newer. Only the graphs need a third-party package. Run everything from the project root.

```sh
python3 run_algorithm.py --algorithm rabin_karp --input data/server_log.txt --pattern "Failed password"
python3 -m unittest discover            # tests

python3 -m src.case_study               # regenerates data/server_log.txt, writes results/case_study*
python3 -m src.case_study --log other.log --pattern "ERROR"

python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m src.plot_results              # reads results/experiments.csv
```

`--algorithm` also accepts `naive` and `kmp` (KMP and the experiment harness are not implemented yet). The CSV columns the graphs expect are documented in `src/plot_results.py`.

## Individual contribution

Hamza Sultan (458446): problem model, naïve algorithm, hand-checkable test suite, and proposal/report editing.

Aqil Ahmad (454880): Rabin–Karp, case-study data and validation, and graphs (see `report/rabin_karp_and_case_study.md`).
