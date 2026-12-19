# KMP and Controlled Experiments

**Author:** Zakriya Mansoor (458368)  
**Course:** CS-251 Design and Analysis of Algorithms (Fall 2026, BSCS-13A)  
**Deliverables:** `src/kmp.py`, `src/experiments.py`, `tests/test_kmp.py`, `results/experiments.*`, `results/fig_*.png`

---

## Summary

- KMP preprocesses the pattern into an LPS (failure) array in O(m), then scans the text in O(n) without moving backwards. Total time is O(n + m) on every input; extra space is O(m).
- All 32 unit tests pass. On 112 measured configurations and 7 case-study patterns, KMP returned exactly the same positions as the trusted `str.find` reference.
- On the adverse repeated-prefix input (`n = 200,000`, `m = 16`), KMP made **400,014 comparisons** and took **38.9 ms**. Naïve made **3,199,760 comparisons** and took **262.8 ms** — about 8× fewer comparisons and 6.8× faster.
- On natural, log and random inputs, naïve is already close to O(n), so all three algorithms grow linearly with `n` and their counts are close.

---

## 1. KMP

### 1.1 Idea

KMP searches for a pattern `P` (length `m`) in a text `T` (length `n`). The naïve method starts every new shift from pattern index 0 and re-compares characters it has already seen. KMP avoids this by precomputing the **failure array**, also called the **LPS array** (Longest Proper Prefix-Suffix):

```text
lps[q] = length of the longest proper prefix of P[0..q]
         that is also a suffix of P[0..q]
```

While scanning the text, KMP keeps `j`, the number of pattern characters matched so far. If `text[i] != pattern[j]` and `j > 0`, it sets `j = lps[j - 1]`. The already-matched suffix is reused, so `i` never moves backwards.

### 1.2 Building the LPS array

`compute_lps(pattern)` builds the array in one pass with two indices: `i` walks over the pattern and `length` is the current border length.

| Pattern index `q` | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `P[q]` | a | b | a | b | a | c | a |
| `lps[q]` | 0 | 0 | 1 | 2 | 3 | 0 | 1 |

At `q = 4`, `P[0..4] = ababa` has prefix `aba` and suffix `aba`, so `lps[4] = 3`. When the next character `c` mismatches, the fallback `length = lps[2] = 1` tests the shorter border `a`, not the whole prefix again.

### 1.3 Searching and overlapping matches

The search loop compares `text[i]` with `pattern[j]`:

- **Match:** increment both `i` and `j`.
- **Full match (`j == m`):** record `i - m` and set `j = lps[j - 1]`. This fallback finds overlapping matches, e.g. `P = aba`, `T = abababa` gives positions 0, 2 and 4.
- **Mismatch with `j > 0`:** fall back to `j = lps[j - 1]`. The text character `text[i]` is compared again against the shorter prefix.
- **Mismatch with `j == 0`:** advance `i`.

### 1.4 Why it is correct

At the start of each loop iteration, the invariant is: `P[0..j-1]` equals the suffix of the already-read text ending at `i - 1`, and `j` is the length of the longest such prefix (a border). Consider the three cases:

1. **Match:** `text[i] == pattern[j]` extends the matched suffix by one character. If `j == m`, an occurrence ending at `i` was found, so its start `i - m + 1` (stored as `i - m` after incrementing `i`) is recorded.
2. **Mismatch with `j > 0`:** any new match ending near `i` must start inside the current matched region. Its prefix must therefore be a border of `P[0..j-1]`. The largest such border is `lps[j - 1]`, so no possible match is skipped.
3. **Mismatch with `j == 0`:** no prefix of `P` matches a suffix ending at `i`, so moving to `i + 1` loses nothing.

Overlapping matches are not skipped because after a full match, `j` becomes `lps[m - 1]` and the scan continues at the same `i`. Every start from `0` to `n - m` is covered, and only positions where all `m` characters matched are reported. If `m > n`, no start exists and the result is empty.

### 1.5 Time and space

| Step | Time | Space |
|---|---|---|
| Build LPS array | O(m) | O(m) |
| Scan the text | O(n) | O(1) extra |
| **Total** | **O(n + m)** | **O(m)** for LPS + output list |

During the scan, `i` increases at most `n` times. `j` increases at most `n` times, and each mismatch fallback strictly decreases `j`, so the fallback work is also O(n). The search has the same O(n + m) bound on every input: best, average and worst cases are all linear.

In the implementation, `comparisons` counts every character comparison in **both** phases: while building the LPS array and while scanning the text. Index arithmetic and loop control are not counted. The tests check the linear bound (`comparisons <= 2n + 2m`) on an adverse input.

### 1.6 Implementation notes

- The LPS array uses O(m) extra space. For short and medium patterns this is tiny (for example, `m = 64` adds only a few hundred bytes).
- Python loop overhead matters. On our inputs KMP was slightly faster than the naïve method even when the naïve method was not in its worst case, because KMP skipped redundant prefix comparisons.
- On random text with short patterns, the naïve method is already close to linear, so the gap between naïve and KMP is small.
- The implementation stores `lps` locally to keep the inner loop fast. No recursion is used, so long patterns cannot hit the recursion limit.

---

## 2. Controlled experiments

### 2.1 Method

The harness is `src/experiments.py`. It uses the CSV contract documented in `src/plot_results.py`.

- **Seed:** 42 for every generated input.
- **Families:** `natural` (English-like prose from a fixed word bank), `log` (the seeded server-log generator), `random_small` (alphabet `abcd`), `random_large` (letters, digits and punctuation), and `adverse` (`T = a` repeated, `P = a...ab`).
- **Sizes:** `n = 10,000`, `100,000` and `1,000,000` for the four normal families; `n = 10,000`, `50,000` and `200,000` for the adverse family (to keep the naïve O(n·m) runs practical). Extra cases vary `m` from 1 to 64 and cover frequent, rare and absent patterns.
- **Timing:** one unrecorded warm-up call, then 10 timed calls with `time.perf_counter()`. The reported value is the median in milliseconds. Input generation, reference checking, memory measurement and plotting are outside the timed region.
- **Memory:** one separate pass per configuration with `tracemalloc`, so its overhead does not change the runtime numbers.
- **Validation:** every warm-up result is compared with `reference_find_all`. All 112 rows agreed.
- **Rabin–Karp:** default base 256, with normal modulus 1,000,000,007 and deliberately small modulus 101.
- **Machine:** Intel64 Family 6 Model 158, 8 logical CPUs, Windows 10 (19045), Python 3.14.2. Full details are in `results/experiments_metadata.json`.

Raw results: `results/experiments.csv` (112 rows) and `results/experiments_metadata.json` (environment, method, match counts and all raw per-repetition timings). Graphs are produced by `python -m src.plot_results`.

### 2.2 Runtime against text length

Median runtime in milliseconds, normal Rabin–Karp modulus (base 256, `q = 1,000,000,007`):

| Family (case, m) | n | Naïve | KMP | Rabin–Karp |
|---|---:|---:|---:|---:|
| natural (frequent, m = 3) | 10,000 | 1.05 | 0.96 | 1.81 |
| | 100,000 | 11.75 | 9.94 | 18.49 |
| | 1,000,000 | 111.18 | 98.99 | 187.19 |
| log (frequent, m = 15) | 10,070 | 0.98 | 0.88 | 2.89 |
| | 99,532 | 10.08 | 8.73 | 29.74 |
| | 1,002,040 | 104.28 | 90.90 | 300.68 |
| random_small (frequent, m = 4) | 10,000 | 1.37 | 1.15 | 2.69 |
| | 100,000 | 14.53 | 11.56 | 27.91 |
| | 1,000,000 | 133.12 | 124.98 | 354.32 |
| random_large (rare, m = 8) | 10,000 | 0.96 | 0.86 | 3.00 |
| | 100,000 | 9.87 | 9.27 | 29.83 |
| | 1,000,000 | 101.27 | 90.56 | 301.47 |

All three algorithms grow linearly with `n` on these families. For equal inputs, KMP was the fastest in clock time on every one of these rows. Rabin–Karp does far fewer character comparisons, but its Python-level hash arithmetic (a multiply, add and large-integer `%` at every window) costs more than one simple character comparison, so its wall-clock time is higher on these inputs. This matches the practical note in the Rabin–Karp report.

![Median runtime against text length](../results/fig_runtime_vs_n.png)

### 2.3 Adverse repeated-prefix input

With `T = a` repeated `n` times and `P = a` repeated `m - 1` times followed by `b`, every shift of the naïve method compares almost all `m` characters:

| n | m | Naïve (ms) | KMP (ms) | Rabin–Karp (ms) | Naïve comparisons | KMP comparisons | Rabin–Karp comparisons |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10,000 | 16 | 13.40 | 1.90 | 2.94 | 159,760 | 20,014 | 0 |
| 50,000 | 16 | 65.95 | 9.86 | 14.62 | 799,760 | 100,014 | 0 |
| 200,000 | 16 | 262.85 | 38.86 | 58.61 | 3,199,760 | 400,014 | 0 |

Fix `n = 50,000` and vary `m`:

| m | Naïve (ms) | KMP (ms) | Rabin–Karp (ms) | Naïve comparisons | KMP comparisons |
|---:|---:|---:|---:|---:|---:|
| 4 | 17.66 | 9.69 | 13.52 | 199,988 | 100,002 |
| 16 | 65.95 | 9.86 | 14.62 | 799,760 | 100,014 |
| 64 | 255.29 | 9.40 | 14.52 | 3,195,968 | 100,062 |

The naïve comparison count follows `(n - m + 1) · m` almost exactly. KMP stays at about `2n` comparisons and its runtime is flat as `m` grows. Rabin–Karp makes no verification comparisons when the hash never matches; its `spurious_hits` count was 0 on this family.

![Adverse repeated-prefix input](../results/fig_adverse.png)

### 2.4 Hash collisions (normal vs small modulus)

Every row with the normal modulus had **0 spurious hits**. With `q = 101`, collisions appeared as expected. Example at `n = 1,000,000`:

| Family (case, m, n) | Modulus q | Spurious hits | Verification comparisons | Median ms |
|---|---:|---:|---:|---:|
| random_large (rare, m = 8, n = 1,000,000) | 101 | 9,802 | 9,892 | 188.17 |
| | 1,000,000,007 | 0 | 8 | 301.47 |
| log (frequent, m = 15, n = 1,002,040) | 101 | 5,565 | 22,755 | 181.26 |
| | 1,000,000,007 | 0 | 17,190 | 300.68 |

For uniform random text, about `(n - m + 1) / q` windows are expected to collide. For `random_large`, `m = 8`, this predicts about 9,901 and we observed 9,802. Structured text (natural text and logs) gave fewer collisions than this estimate because its hash values are not uniform. With the small modulus the Python integers stay small, so the hash update itself is faster here; the extra verification comparisons are still visible in the `comparisons` column. The positions returned were identical for both moduli in every case.

![Rabin-Karp collisions by modulus](../results/fig_spurious_hits.png)

### 2.5 Memory

The peak traced memory is dominated by the list of match positions, which all three algorithms must produce. For example, on natural `n = 1,000,000` with the frequent pattern `the`, all three algorithms peak at about 281.5 KB. On rare or absent searches the peak is usually around 1 KB for short patterns (a few rows show a small one-off baseline allocation of about 4 KB), and the KMP LPS array is visible as a small extra cost for long patterns (for example, `m = 64` at `n = 100,000` peaks at 1,344 bytes versus 976 bytes for naïve). KMP uses O(m) auxiliary space; the naïve method uses O(1) and Rabin–Karp O(1) beyond the result list.

![Peak traced memory](../results/fig_memory.png)

### 2.6 Discussion and limitations

- The adverse family shows the theoretical difference clearly: naïve is O(n·m), KMP is O(n + m). On natural and random inputs with short patterns, the naïve method is already near O(n), so all three curves are close.
- Rabin–Karp's expected O(n + m) comparison count is the lowest, but in pure Python its constant factor is the highest because of per-window arithmetic. This is an implementation effect, not a change to its asymptotic analysis.
- Measurements come from one machine and one Python version, and inputs are synthetic. The median of 10 runs reduces noise, but absolute times should not be compared across machines.
- The harness validates every measured configuration against the reference matcher. Any disagreement raises an error instead of writing a result row.

![Character comparisons](../results/fig_comparisons.png)

### 2.7 Integration with the case study

With KMP implemented, `python -m src.case_study` now runs all three algorithms automatically. All seven patterns and the hand-checked excerpt pass for naïve, KMP, Rabin–Karp, `grep` and the generator's planted line numbers (see `results/case_study_summary.md` and `results/case_study.json`).
