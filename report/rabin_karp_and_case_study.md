# Rabin–Karp and the log-search case study

Aqil Ahmad (454880)

## 1. Rabin–Karp

### 1.1 Idea

We search for a pattern P (length m) in a text T (length n). The naïve method compares characters at every position. Rabin–Karp first compares one number, called a **hash**, and compares characters only when the numbers are equal.

The hash of a string treats it as a number in base b, then keeps the remainder after dividing by q:

H(s) = (s[0]·b^(m−1) + s[1]·b^(m−2) + … + s[m−1]) mod q

We use b = 256 and q = 1,000,000,007 by default. Each character's value is its code (`a` = 97, `b` = 98, `c` = 99).

### 1.2 Rolling hash

A "window" is the m characters of the text currently being checked. When the window moves one step, we do not recompute its hash. We update it in constant time:

new hash = ((old hash − outgoing·b^(m−1)) · b + incoming) mod q

**Example** (small q = 101 to keep numbers short). Text `abcab`, pattern `ab`, so m = 2.

- H("ab") = (97·256 + 98) mod 101 = 84. This is the pattern hash and also the first window's hash.
- b^(m−1) mod q = 256 mod 101 = 54.
- Move from `ab` to `bc`: remove `a` (97), add `c` (99).
  ((84 − 97·54)·256 + 99) mod 101 = 38, which equals H("bc").

38 is not 84, so `bc` is skipped without comparing any characters. The search finds matches at positions 0 and 3.

### 1.3 Collisions and verification

Two different strings can have the same hash. This is a **collision**. So when the hashes are equal, we still compare the characters. A false alarm is counted as a **spurious hit**.

**Example.** With q = 255 and b = 256, the hash is just the sum of the character codes mod 255, because 256 leaves remainder 1. So `ab` and `ba` both hash to 195. Searching `ab` in `baab`:

| Position | Window | Hash | Result |
|---:|---|---:|---|
| 0 | `ba` | 195 | hash equal, characters differ: spurious hit |
| 1 | `aa` | 194 | skipped |
| 2 | `ab` | 195 | hash equal, characters equal: match |

The answer is position 2, with 1 spurious hit.

### 1.4 Why it is correct

At every position i, the stored value equals the hash of the window starting at i. This is true for the first window, which is computed directly. The update removes the first character and adds the next one, so it stays true after every step.

- **No match is missed.** If the window equals the pattern, their hashes are equal, so the window is checked.
- **No false match is reported.** A position is saved only after all m characters are equal.
- **All positions are checked**, from 0 to n − m, so overlapping matches are found. For example, `aa` in `aaaa` gives positions 0, 1 and 2.

The choice of b and q changes only the speed, never the answer. If m > n, the answer is empty.

### 1.5 Time and space

| Step | Time |
|---|---|
| Compute b^(m−1) mod q | O(log m) |
| Hash the pattern and first window | O(m) |
| Move the window across the text | O(n − m + 1) |
| Verify each hash hit | O(m) per hit |

With h hash hits, the total is O(n + m + h·m).

- **Expected:** O(n + m + occ·m), where occ is the number of real matches. This assumes a wrong window collides with probability about 1/q. A fixed q does not guarantee this for text designed to cause collisions.
- **Worst case:** O(n·m), when almost every window is a hit. Example: searching `aaaa` in a long run of `a`.
- **Extra space:** O(1), apart from the list of positions.

### 1.6 Practical notes

- In Python, `%` never returns a negative number for a positive q, so the subtraction needs no fix. In C++ or Java it would.
- `comparisons` counts only the character checks during verification, not the hash arithmetic.
- In Python, one hash update costs more than one character comparison. So Rabin–Karp can be slower than the naïve method on random text, even though its expected bound is better. It does better when the naïve method keeps matching long prefixes, such as `aaab` in `aaaaaaa…`.
- With a small q there are about (n − m + 1)/q spurious hits, which slows the search.

## 2. Case study: searching server logs

### 2.1 Goal

A system administrator wants to find events in a large log: failed logins, errors, and activity from one IP address. The whole log file is the text T, and each search term is a pattern P. Positions are converted to line numbers.

### 2.2 Data

We generate the log with `src/log_generator.py` (seed 42): 5,000 lines, 380,210 characters. The same seed always gives the same file, and there are no licence or privacy problems. A sample line:

```
2026-10-12 08:15:14 WARN AuthService Failed password for admin from 10.0.0.5
```

The log contains logins, web requests, errors, failed passwords, and a deliberate burst of failed logins from the address 203.0.113.45.

### 2.3 How results are checked

Each result is compared with four references:

1. Python's `str.find`, repeated to include overlapping matches.
2. The `grep -b -o` command. It skips overlapping matches, so it is not used for patterns that can overlap themselves.
3. The line numbers recorded by the generator while writing the log.
4. A five-line excerpt (`tests/sample_log_input.txt`) whose line numbers are read directly from the file:

| Pattern | Lines |
|---|---|
| `Failed password` | 2, 4 |
| `10.0.0.5` | 2, 4 |
| `ERROR` | 3, 5 |
| `kernel panic` | none |

All checks pass for the naïve method and Rabin–Karp.

### 2.4 Results

| Pattern | Matching lines |
|---|---:|
| `Failed password` | 441 |
| `Failed password for root` | 175 |
| `203.0.113.45` | 168 |
| `10.0.0.5` | 1841 |
| `ERROR` | 258 |
| `ERROR DiskMonitor` | 148 |
| `kernel panic` | 0 |

Each pattern appears at most once per line, so the number of matches equals the number of lines.

### 2.5 What the results mean

- **Possible password attack.** All 168 lines with 203.0.113.45 are between lines 2001 and 2249, and 119 of them are in the 09:00 hour. Many failed logins from one address in a short time is a warning sign.
- **Repeating disk fault.** 148 of the 258 errors come from the disk monitor, spread from line 22 to line 4999. The problem keeps coming back.
- **A limit of exact matching.** `10.0.0.5` matches 1,841 lines, but only 916 belong to that machine. The rest contain `10.0.0.50`, which includes `10.0.0.5`. To avoid this, the pattern should include the character that follows the address.

### 2.6 Limitations

- The log is artificial, so its counts say nothing about real systems.
- KMP is not yet included in the checks. It will be included automatically once it is implemented.
