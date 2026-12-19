"""
Rabin–Karp tests: hashing, collisions and counting.

Author: Aqil Ahmad (454880) — Member 3
"""

from __future__ import annotations

import random
import unittest

from src.problem_model import reference_find_all
from src.rabin_karp import rabin_karp_search


class TestRabinKarp(unittest.TestCase):
    def test_modulus_one_makes_every_window_a_hit(self) -> None:
        # Windows of "abcab" for "ab": hits at 0 and 3; "bc" and "ca" are spurious.
        result = rabin_karp_search("abcab", "ab", modulus=1)
        self.assertEqual(result.positions, [0, 3])
        self.assertEqual(result.spurious_hits, 2)
        self.assertEqual(result.comparisons, 6)  # 2 + 1 + 1 + 2

    def test_hand_computed_collision(self) -> None:
        # base 256 mod 255 reduces the hash to the character sum, so anagrams collide.
        result = rabin_karp_search("baab", "ab", modulus=255)
        self.assertEqual(result.positions, [2])
        self.assertEqual(result.spurious_hits, 1)

    def test_no_collisions_with_default_modulus(self) -> None:
        result = rabin_karp_search("abababa", "aba")
        self.assertEqual(result.positions, [0, 2, 4])
        self.assertEqual(result.spurious_hits, 0)
        self.assertEqual(result.comparisons, 9)

    def test_positions_do_not_depend_on_base_or_modulus(self) -> None:
        rng = random.Random(7)
        alphabet = "ab é€😀\n"  # includes non-ASCII code points
        for _ in range(300):
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 40)))
            pattern = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 5)))
            for base, modulus in ((256, 1_000_000_007), (256, 11), (2, 101), (1, 7)):
                result = rabin_karp_search(text, pattern, base=base, modulus=modulus)
                self.assertEqual(result.positions, reference_find_all(text, pattern))

    def test_invalid_parameters(self) -> None:
        for kwargs in ({"modulus": 0}, {"base": 0}):
            with self.assertRaises(ValueError):
                rabin_karp_search("abc", "a", **kwargs)


if __name__ == "__main__":
    unittest.main()
