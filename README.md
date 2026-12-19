# CS-251 Group 2 — Topic T6: String Matching

**Course:** CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)  
**Group 2:** Zakriya Mansoor (458368, coordinator), Hamza Sultan (458446), Aqil Ahmad (454880)

This project implements, validates and compares three exact string-matching algorithms on a generated server-log case study:

| Algorithm | Idea | Time | Extra space |
|---|---|---|---|
| **Naïve search** | Try every alignment, compare characters one by one | O(n·m) worst case | O(1) |
| **Knuth–Morris–Pratt (KMP)** | Build a Longest Proper Prefix-Suffix (LPS) failure array, then scan the text without moving backwards | O(n + m) on every input | O(m) |
| **Rabin–Karp** | Rolling hash with explicit character verification of every hash hit | O(n + m) expected, O(n·m) worst case | O(1) |

The input is one non-empty pattern `P` (length `m`) and one text `T` (length `n`). Every exact, case-sensitive starting position is reported, including overlapping matches, together with the total count. If `m > n`, the result is empty.

---

## At a glance

- **Correctness:** all 112 measured configurations and all 7 case-study patterns match the trusted `str.find` reference. The case study also matches `grep` and the generator's planted lines.
- **KMP worst case:** on the adverse input (`n = 200,000`, `m = 16`), naïve made 3,199,760 comparisons in 262.8 ms; KMP made 400,014 comparisons in 38.9 ms — about **8× fewer comparisons and 6.8× faster**.
- **Tests:** 32 unit tests pass with `python -m unittest discover`.

---

## Project layout

```text
CS251-String-Matching-T6/
├── run_algorithm.py        # CLI entry point for one search
├── src/
│   ├── problem_model.py    # shared SearchResult, validation, reference matcher
│   ├── naive.py            # naïve exact matching
│   ├── kmp.py              # KMP (compute_lps, kmp_search)
│   ├── rabin_karp.py       # Rabin–Karp with configurable base/modulus
│   ├── log_generator.py    # deterministic seeded server-log generator (seed 42)
│   ├── case_study.py       # log case study and validation
│   ├── experiments.py      # controlled timing and memory harness
│   ├── plot_results.py     # matplotlib graphs from results/experiments.csv
│   └── run_algorithm.py    # CLI implementation
├── tests/                  # unit, stress, cross-algorithm and case-study tests
├── data/                   # generated case-study log
├── results/                # case-study output, experiment CSV/JSON and figures
├── report/                 # algorithm analyses and experiment write-up
└── presentation/           # presentation materials
```

---

## Requirements and setup

Python 3.9 or newer. Only plotting needs a third-party package.

```sh
python -m pip install -r requirements.txt
```

Run all commands from the project root. On Windows, use `python` as shown.

---

## Quick start

```sh
# 1. Check the code
python -m unittest discover -v

# 2. Search the sample log with KMP
python run_algorithm.py --algorithm kmp --input data/server_log.txt --pattern "Failed password"

# 3. Regenerate and validate the case study
python -m src.case_study

# 4. Run a fast experiment smoke test (about 10 seconds)
python -m src.experiments --quick

# 5. Run the full experiment suite (about 2 minutes), then draw the figures
python -m src.experiments
python -m src.plot_results
```

`--quick` writes to `results/quick/` by default, so it never overwrites the full results in `results/`.

---

## Command reference

### Search one file

```sh
python run_algorithm.py --algorithm naive --input data/server_log.txt --pattern "ERROR"
python run_algorithm.py --algorithm kmp --input data/server_log.txt --pattern "Failed password"
python run_algorithm.py --algorithm rabin_karp --input data/server_log.txt --pattern "ERROR" --memory
```

Use `--help` for all options.

### Run the tests

```sh
python -m unittest discover
python -m unittest discover -v
python -m unittest tests/test_kmp.py -v
```

The suite has 32 tests:

- hand-checkable cases from `tests/hand_checkable_cases.json`;
- KMP LPS and search tests, random stress cases and the O(n + m) bound (`tests/test_kmp.py`);
- Rabin–Karp hashing, collision and modulus tests;
- cross-algorithm checks that naïve, KMP and Rabin–Karp return the same positions as the `str.find` reference;
- case-study, CLI loading and plotting tests.

### Case study

```sh
python -m src.case_study
python -m src.case_study --log other.log --pattern "ERROR"
```

The log is synthetic: `src/log_generator.py` with seed 42 creates 5,000 lines (380,210 characters), so there are no licence or privacy restrictions. The whole log is one text `T`; each search term is a pattern `P`, and matches are converted to line numbers.

Each pattern is checked against:

1. the Python `str.find` reference loop,
2. `grep -b -o` byte offsets,
3. the generator's planted line numbers,
4. a hand-checked excerpt (`tests/sample_log_input.txt`).

All 7 patterns and the excerpt pass for naïve, KMP, Rabin–Karp, `grep` and the planted-line check. See `results/case_study_summary.md`, `results/case_study.json` and `results/case_study_matches.csv`.

### Controlled experiments

```sh
python -m src.experiments                       # full suite
python -m src.experiments --quick               # smoke run in results/quick/
python -m src.experiments --repetitions 5 --seed 42 --output-dir results
python -m src.plot_results                      # regenerate figures
```

The harness follows the proposal's experiment plan:

- **Seed:** 42 for every generated input.
- **Families:** natural English-like text, generated server logs, random small-alphabet (`abcd`) text, random large-alphabet (printable ASCII) text, and adverse repeated-prefix text.
- **Patterns:** frequent, rare and absent; `m` from 1 to 64.
- **Sizes:** `n` from 10,000 to 1,000,000 for the normal families; 10,000 to 200,000 for the adverse family.
- **Timing:** one unrecorded warm-up run, then 10 timed repetitions per configuration with `time.perf_counter()`, reporting the median.
- **Memory:** measured in a separate pass with `tracemalloc`, so its overhead does not touch the timing.
- **Validation:** every warm-up result is compared with `reference_find_all`; any mismatch stops the run.
- **Rabin–Karp:** run with the normal modulus (1,000,000,007) and a small modulus (101) to study spurious hits.

Outputs:

| File | Contents |
|---|---|
| `results/experiments.csv` | 112 rows, one per configuration, with the columns required by `src/plot_results.py` |
| `results/experiments_metadata.json` | Python/machine details, method settings, match counts and all raw per-repetition timings |
| `results/fig_runtime_vs_n.png` | Median runtime against text length |
| `results/fig_adverse.png` | Adverse repeated-prefix case |
| `results/fig_comparisons.png` | Character comparisons (log scale) |
| `results/fig_memory.png` | Peak traced memory |
| `results/fig_spurious_hits.png` | Rabin–Karp collisions for each modulus |

---

## Key findings

- **Adverse repeated-prefix input:** naïve comparisons follow (n − m + 1)·m almost exactly and grow with `m`. KMP stays near 2n comparisons and its runtime is flat as `m` grows. At `n = 50,000`, `m = 64`: naïve 3,195,968 comparisons / 255.3 ms; KMP 100,062 comparisons / 9.4 ms.
- **Normal inputs:** natural text, logs and random text are easy for naïve, so all three algorithms grow linearly with `n` and their counts are close.
- **Clock time in pure Python:** KMP was fastest on every measured row. Rabin–Karp does the fewest comparisons, but its per-window hash arithmetic costs more than a character comparison.
- **Hash collisions:** the normal modulus produced 0 spurious hits. With `q = 101`, collisions appeared as expected, for example 9,802 spurious hits on random large-alphabet text at `n = 1,000,000`, `m = 8`. Returned positions were identical for both moduli.
- **Memory:** the peak is dominated by the output list of positions. KMP adds O(m) for the LPS array, visible as a small extra cost for long patterns.

Full analysis: `report/kmp_and_experiments.md` (KMP correctness, complexity and experiments) and `report/rabin_karp_and_case_study.md` (Rabin–Karp and case study).

---

## Reproducibility notes

- Full results in `results/experiments.csv` were measured on Windows 10 (19045), Python 3.14.2, Intel64 Family 6 Model 158, 8 logical CPUs. Full metadata is in `results/experiments_metadata.json`.
- Times come from one machine and are synthetic workloads. The median of 10 runs reduces noise, but absolute times should not be compared across machines.
- The input generator, scenario builder and search algorithms are deterministic for a fixed seed, so comparison counts and match positions repeat exactly.

---

## Individual contributions

- **Hamza Sultan (458446):** problem model, naïve algorithm, hand-checkable test suite, proposal/report editing.
- **Zakriya Mansoor (458368):** KMP implementation and tests, experiment harness and timing, raw experiment results, README, and KMP/experiment write-up (`report/kmp_and_experiments.md`).
- **Aqil Ahmad (454880):** Rabin–Karp, case-study data and validation, and graphs (`report/rabin_karp_and_case_study.md`).
