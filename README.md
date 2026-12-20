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

The project has both a **command-line form** and a **web GUI form**. Every edge case and every proposal scenario can be tested from CMD and from the web interface.

---

## At a glance

- **Correctness:** all 112 measured configurations, all 7 case-study patterns and all 31 edge-case/proposal scenarios match the trusted `str.find` reference. The case study also matches `grep` and the generator's planted lines.
- **KMP worst case:** on the adverse input (`n = 200,000`, `m = 16`), naïve made 3,199,760 comparisons in 262.8 ms; KMP made 400,014 comparisons in 38.9 ms — about **8× fewer comparisons and 6.8× faster**.
- **Tests:** 50 unit tests pass with `python -m unittest discover`.
- **GUI:** `python run_web.py` starts the local web interface at `http://127.0.0.1:5000`.

---

## Project layout

```text
CS251-String-Matching-T6/
├── run_algorithm.py        # root CLI wrapper: one search with one algorithm
├── run_scenarios.py        # root CLI wrapper: edge cases / scenario runner
├── run_web.py              # root wrapper: start the web GUI
├── requirements.txt        # matplotlib and flask
├── README.md
├── data/
│   ├── server_log.txt      # generated case-study log
│   ├── edge_cases/         # one JSON input file per scenario
│   ├── patterns/           # example pattern files for --pattern-file
│   └── README.md
├── src/
│   ├── problem_model.py    # shared SearchResult, validation, reference matcher
│   ├── naive.py            # naïve exact matching (also runnable with python -m src.naive)
│   ├── kmp.py              # KMP: compute_lps, kmp_search (also runnable with python -m src.kmp)
│   ├── rabin_karp.py       # Rabin-Karp with configurable base/modulus (also runnable with python -m src.rabin_karp)
│   ├── log_generator.py    # deterministic seeded server-log generator (seed 42)
│   ├── case_study.py       # log case study and validation
│   ├── experiments.py      # controlled timing and memory harness
│   ├── plot_results.py     # matplotlib graphs from results/experiments.csv
│   ├── scenarios.py        # complete edge-case / proposal scenario catalogue
│   ├── run_scenarios.py    # CLI scenario runner
│   ├── web_app.py          # Flask web GUI and JSON API
│   ├── run_algorithm.py    # CLI implementation
│   └── templates/index.html # web GUI page
├── tests/                  # unit, stress, cross-algorithm, scenario and GUI tests
│   ├── hand_checkable_cases.json
│   ├── sample_log_input.txt
│   └── test_*.py
├── results/                # case-study output, experiment CSV/JSON and figures
├── report/                 # algorithm analyses and experiment write-up
└── presentation/           # presentation materials
```

---

## Start from scratch (Windows Command Prompt / CMD)

All commands in this README are **Windows CMD** commands. Run them from the project root.

### Step 0 — Open CMD and install requirements

```cmd
cd /d "C:\path\to\CS251-String-Matching-T6"
python --version
python -m pip install -r requirements.txt
```

Replace the `cd` path with the folder where you downloaded or cloned the project. Python 3.9 or newer is needed. `requirements.txt` installs `matplotlib` for graphs and `flask` for the web GUI.

---

## Step 1 — Run the main algorithms first

Each algorithm has its own complete CMD command. The `run_algorithm.py` form selects the algorithm with `--algorithm`; the `python -m src.<algorithm>` form runs the algorithm module directly with that algorithm fixed.

### 1.1 Naïve search

```cmd
python run_algorithm.py --algorithm naive --input data\server_log.txt --pattern "Failed password"
python -m src.naive --input data\server_log.txt --pattern "Failed password"
python run_algorithm.py --algorithm naive --input data\edge_cases\overlapping_matches_alternating.json
python run_algorithm.py --algorithm naive --input data\server_log.txt --pattern-file data\patterns\failed_password.txt
```

### 1.2 KMP

```cmd
python run_algorithm.py --algorithm kmp --input data\server_log.txt --pattern "Failed password"
python -m src.kmp --input data\server_log.txt --pattern "Failed password"
python run_algorithm.py --algorithm kmp --input data\edge_cases\overlapping_matches_alternating.json
python run_algorithm.py --algorithm kmp --input data\server_log.txt --pattern-file data\patterns\failed_password.txt
```

### 1.3 Rabin–Karp

```cmd
python run_algorithm.py --algorithm rabin_karp --input data\server_log.txt --pattern "Failed password"
python -m src.rabin_karp --input data\server_log.txt --pattern "Failed password"
python run_algorithm.py --algorithm rabin_karp --input data\server_log.txt --pattern "ERROR" --base 256 --modulus 101 --memory
python run_algorithm.py --algorithm rabin_karp --input data\edge_cases\hash_collision_anagram.json --modulus 255
```

### 1.4 All three algorithms on the same input

```cmd
python run_algorithm.py --algorithm naive --input data\server_log.txt --pattern "ERROR"
python run_algorithm.py --algorithm kmp --input data\server_log.txt --pattern "ERROR"
python run_algorithm.py --algorithm rabin_karp --input data\server_log.txt --pattern "ERROR" --memory
```

Output includes algorithm name, text length `n`, pattern length `m`, match count, positions, comparisons, Rabin–Karp spurious hits (for Rabin–Karp), execution time in ms, and peak memory when `--memory` is used. Use `python run_algorithm.py --help` for all options.

---

## Step 2 — Run the web GUI (GUI form of every test)

Start the web interface from the project root:

```cmd
python run_web.py
```

or with an explicit host and port:

```cmd
python -m src.web_app --host 127.0.0.1 --port 5000
```

Open this address in a browser:

```text
http://127.0.0.1:5000
```

Press `Ctrl+C` in CMD to stop the server.

The GUI has these sections:

1. **Custom search** — enter any text/pattern, choose naïve, KMP, Rabin–Karp or all three, set base/modulus, measure memory, and compare with the `str.find` reference. You can also load `data\server_log.txt`, `tests\sample_log_input.txt`, or a local file.
2. **Edge cases and scenarios** — every scenario from `src/scenarios.py` has its own **Run scenario** button. Each card shows the exact Windows CMD command for that scenario. You can run one scenario, one category, or all scenarios. A button also exports the JSON input files to `data\edge_cases\`.
3. **Log case study** — run the complete server-log case study with custom line count, seed and patterns.
4. **Controlled experiments and figures** — run the quick experiment suite, regenerate the five figures from `results\experiments.csv`, and view the figure gallery.
5. **Unit tests** — run `python -m unittest discover` and view the raw output.
6. **CMD reference** — copyable command-line commands.

Every GUI option has an equivalent CMD command in the sections below, and every scenario card in the GUI shows its own CMD command.

---

## Step 3 — Test every edge case and scenario from CMD

The complete scenario catalogue is in `src/scenarios.py`. Each scenario has an id, category, description, text and pattern.

```cmd
python run_scenarios.py --list
python run_scenarios.py --all
python run_scenarios.py --scenario no_match
python run_scenarios.py --scenario overlapping_matches_alternating
python run_scenarios.py --scenario hash_collision_anagram --memory
python run_scenarios.py --category adverse
python run_scenarios.py --category boundary --algorithm kmp
python run_scenarios.py --scenario adverse_repeated_prefix_large --algorithm kmp
python run_scenarios.py --export
```

`--list` prints every scenario id, description, the scenario command, and the per-algorithm command. `--all` runs all 31 scenarios with all three algorithms and validates them against `reference_find_all`. Exit code is `0` when all pass and `1` when any fails.

### 3.1 Run one edge case with each algorithm directly (JSON input files)

Every scenario is also stored as a JSON file in `data\edge_cases\`. This is the direct per-algorithm command-line form:

```cmd
python run_algorithm.py --algorithm naive --input data\edge_cases\no_match.json
python run_algorithm.py --algorithm kmp --input data\edge_cases\no_match.json
python run_algorithm.py --algorithm rabin_karp --input data\edge_cases\no_match.json
```

For the two collision scenarios, pass the scenario modulus:

```cmd
python run_algorithm.py --algorithm rabin_karp --input data\edge_cases\hash_collision_anagram.json --modulus 255
python run_algorithm.py --algorithm rabin_karp --input data\edge_cases\hash_collision_modulus_one.json --modulus 1
```

Run all edge-case JSON files for one algorithm (interactive CMD uses `%F`; in a `.bat` file use `%%F`):

```cmd
for %F in (data\edge_cases\*.json) do python run_algorithm.py --algorithm naive --input "%F"
for %F in (data\edge_cases\*.json) do python run_algorithm.py --algorithm kmp --input "%F"
for %F in (data\edge_cases\*.json) do python run_algorithm.py --algorithm rabin_karp --input "%F"
```

### 3.2 Complete scenario list and CMD command for each

| Scenario id | Category | What it tests | CMD command (all algorithms) |
|---|---|---|---|
| `no_match` | ordinary | Pattern does not appear | `python run_scenarios.py --scenario no_match` |
| `single_match` | ordinary | Single match in the middle | `python run_scenarios.py --scenario single_match` |
| `pattern_at_start_and_end` | ordinary | Match at index 0 and at n − m | `python run_scenarios.py --scenario pattern_at_start_and_end` |
| `overlapping_matches_uniform` | overlap | Overlaps on repeated character | `python run_scenarios.py --scenario overlapping_matches_uniform` |
| `overlapping_matches_alternating` | overlap | Overlaps in `abababa` | `python run_scenarios.py --scenario overlapping_matches_alternating` |
| `single_char_pattern_m1` | boundary | Pattern length m = 1 | `python run_scenarios.py --scenario single_char_pattern_m1` |
| `pattern_equals_text_match` | boundary | m = n, equal | `python run_scenarios.py --scenario pattern_equals_text_match` |
| `pattern_equals_text_mismatch` | boundary | m = n, mismatch | `python run_scenarios.py --scenario pattern_equals_text_mismatch` |
| `pattern_longer_than_text` | boundary | m > n | `python run_scenarios.py --scenario pattern_longer_than_text` |
| `empty_text` | boundary | Empty text n = 0 | `python run_scenarios.py --scenario empty_text` |
| `case_sensitive_check` | case | Case-sensitive matching | `python run_scenarios.py --scenario case_sensitive_check` |
| `adverse_repeated_prefix_no_match` | adverse | Repeated-prefix worst case | `python run_scenarios.py --scenario adverse_repeated_prefix_no_match` |
| `adverse_repeated_prefix_end_match` | adverse | Match only at final shift | `python run_scenarios.py --scenario adverse_repeated_prefix_end_match` |
| `single_char_no_match` | boundary | n = m = 1, different | `python run_scenarios.py --scenario single_char_no_match` |
| `single_char_exact_match` | boundary | n = m = 1, equal | `python run_scenarios.py --scenario single_char_exact_match` |
| `self_overlapping_pattern` | overlap | Self-overlapping pattern | `python run_scenarios.py --scenario self_overlapping_pattern` |
| `pattern_occurs_every_position` | overlap | Match at every start | `python run_scenarios.py --scenario pattern_occurs_every_position` |
| `unicode_non_ascii` | unicode | Accented characters | `python run_scenarios.py --scenario unicode_non_ascii` |
| `unicode_emoji` | unicode | Emoji code points | `python run_scenarios.py --scenario unicode_emoji` |
| `multiline_pattern` | multiline | Pattern with newline | `python run_scenarios.py --scenario multiline_pattern` |
| `whitespace_in_pattern` | multiline | Pattern with spaces | `python run_scenarios.py --scenario whitespace_in_pattern` |
| `regex_literal_characters` | ordinary | `.*[]` are literal | `python run_scenarios.py --scenario regex_literal_characters` |
| `adverse_repeated_prefix_large` | adverse | n = 2000 worst case | `python run_scenarios.py --scenario adverse_repeated_prefix_large` |
| `hash_collision_anagram` | collision | Rabin–Karp q = 255 collision | `python run_scenarios.py --scenario hash_collision_anagram` |
| `hash_collision_modulus_one` | collision | Rabin–Karp q = 1 | `python run_scenarios.py --scenario hash_collision_modulus_one` |
| `log_failed_password` | log | Log excerpt: Failed password | `python run_scenarios.py --scenario log_failed_password` |
| `log_error_message` | log | Log excerpt: ERROR | `python run_scenarios.py --scenario log_error_message` |
| `log_absent_pattern` | log | Log excerpt: no match | `python run_scenarios.py --scenario log_absent_pattern` |
| `log_office_ip` | log | Log excerpt: IP address | `python run_scenarios.py --scenario log_office_ip` |
| `random_small_alphabet` | random | Seeded `{a, b}` text | `python run_scenarios.py --scenario random_small_alphabet` |
| `validation_empty_pattern` | validation | Empty pattern raises ValueError | `python run_scenarios.py --scenario validation_empty_pattern` |

Per-algorithm command template for any scenario (replace `<algorithm>` with `naive`, `kmp` or `rabin_karp`):

```cmd
python run_algorithm.py --algorithm <algorithm> --input data\edge_cases\<scenario_id>.json
```

---

## Step 4 — Run the test files

Run every test file from CMD. On Windows, use the module form with dots (`tests.test_kmp`), not a slash path.

```cmd
python -m unittest discover
python -m unittest discover -v
python -m unittest tests.test_naive -v
python -m unittest tests.test_kmp -v
python -m unittest tests.test_rabin_karp -v
python -m unittest tests.test_cross_check -v
python -m unittest tests.test_case_study -v
python -m unittest tests.test_scenarios -v
python -m unittest tests.test_web_app -v
```

The suite has 50 tests:

- hand-checkable cases from `tests\hand_checkable_cases.json` (ordinary, overlapping, boundary, case-sensitive and adverse cases);
- KMP LPS array, search, random stress cases and the O(n + m) comparison bound (`tests\test_kmp.py`);
- Rabin–Karp hashing, collision, modulus and parameter tests (`tests\test_rabin_karp.py`);
- cross-algorithm checks that naïve, KMP and Rabin–Karp return the same positions as the `str.find` reference (`tests\test_cross_check.py`);
- case-study, CLI loading and plotting tests (`tests\test_case_study.py`);
- scenario catalogue, edge-case JSON files and scenario CLI tests (`tests\test_scenarios.py`);
- web GUI API tests using Flask's test client (`tests\test_web_app.py`).

---

## Step 5 — Run the log case study

```cmd
python -m src.case_study
python -m src.case_study --lines 1000 --seed 42
python -m src.case_study --log data\server_log.txt --pattern "ERROR" --pattern "Failed password"
```

The log is synthetic: `src\log_generator.py` with seed 42 creates 5,000 lines (380,210 characters), so there are no licence or privacy restrictions. The whole log is one text `T`; each search term is a pattern `P`, and matches are converted to line numbers.

Each pattern is checked against:

1. the Python `str.find` reference loop,
2. `grep -b -o` byte offsets,
3. the generator's planted line numbers,
4. a hand-checked excerpt (`tests\sample_log_input.txt`).

All 7 patterns and the excerpt pass for naïve, KMP, Rabin–Karp, `grep` and the planted-line check. See `results\case_study_summary.md`, `results\case_study.json` and `results\case_study_matches.csv`.

---

## Step 6 — Run the controlled experiments and figures

```cmd
python -m src.experiments --quick
python -m src.experiments
python -m src.experiments --repetitions 5 --seed 42 --output-dir results
python -m src.plot_results
```

`--quick` writes to `results\quick\` by default, so it never overwrites the full results in `results\`. The full suite takes about 2 minutes on the recorded machine.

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
| `results\experiments.csv` | 112 rows, one per configuration, with the columns required by `src\plot_results.py` |
| `results\experiments_metadata.json` | Python/machine details, method settings, match counts and all raw per-repetition timings |
| `results\fig_runtime_vs_n.png` | Median runtime against text length |
| `results\fig_adverse.png` | Adverse repeated-prefix case |
| `results\fig_comparisons.png` | Character comparisons (log scale) |
| `results\fig_memory.png` | Peak traced memory |
| `results\fig_spurious_hits.png` | Rabin–Karp collisions for each modulus |

---

## Data in each relevant directory

| Directory | Relevant data included |
|---|---|
| `data\` | `server_log.txt` (case-study log), `edge_cases\` (one JSON input per scenario), `patterns\` (pattern files for `--pattern-file`), `README.md` |
| `tests\` | `hand_checkable_cases.json`, `sample_log_input.txt`, and all test programs |
| `results\` | Raw experiment CSV/JSON, case-study JSON/CSV/summary, five figures, and `results\quick\` smoke-run data |
| `report\` | Algorithm/experiment Markdown analyses |
| `src\templates\` | Web GUI page |

---

## Key findings

- **Adverse repeated-prefix input:** naïve comparisons follow `(n − m + 1)·m` almost exactly and grow with `m`. KMP stays near `2n` comparisons and its runtime is flat as `m` grows. At `n = 50,000`, `m = 64`: naïve 3,195,968 comparisons / 255.3 ms; KMP 100,062 comparisons / 9.4 ms.
- **Normal inputs:** natural text, logs and random text are easy for naïve, so all three algorithms grow linearly with `n` and their counts are close.
- **Clock time in pure Python:** KMP was fastest on every measured row. Rabin–Karp does the fewest comparisons, but its per-window hash arithmetic costs more than a character comparison.
- **Hash collisions:** the normal modulus produced 0 spurious hits. With `q = 101`, collisions appeared as expected, for example 9,802 spurious hits on random large-alphabet text at `n = 1,000,000`, `m = 8`. Returned positions were identical for both moduli.
- **Memory:** the peak is dominated by the output list of positions. KMP adds O(m) for the LPS array, visible as a small extra cost for long patterns.
- **Edge cases and validation:** all 31 scenarios pass for all three algorithms; an empty pattern raises `ValueError` in every algorithm.

Full analysis: `report/kmp_and_experiments.md` (KMP correctness, complexity and experiments) and `report/rabin_karp_and_case_study.md` (Rabin–Karp and case study).

---

## Reproducibility notes

- Full results in `results/experiments.csv` were measured on Windows 10 (19045), Python 3.14.2, Intel64 Family 6 Model 158, 8 logical CPUs. Full metadata is in `results/experiments_metadata.json`.
- Times come from one machine and are synthetic workloads. The median of 10 runs reduces noise, but absolute times should not be compared across machines.
- The input generator, scenario builder and search algorithms are deterministic for a fixed seed, so comparison counts and match positions repeat exactly.
- `python -m src.scenarios` (or `python run_scenarios.py --export` or the GUI button) regenerates `data\edge_cases\*.json` from `src\scenarios.py`.

---

## Individual contributions

- **Hamza Sultan (458446):** problem model, naïve algorithm, hand-checkable test suite, proposal/report editing.
- **Zakriya Mansoor (458368):** KMP implementation and tests, experiment harness and timing, raw experiment results, README, and KMP/experiment write-up (`report/kmp_and_experiments.md`).
- **Aqil Ahmad (454880):** Rabin–Karp, case-study data and validation, and graphs (`report/rabin_karp_and_case_study.md`).
