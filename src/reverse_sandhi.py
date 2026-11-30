"""
Deterministic Reverse Sandhi Splitter (Verified by Forward Boolean Cores).

Uses our Lean-4-verified forward Boolean cores (Svara-Sandhi 6.1, Tripadi 8.2-8.4,
and Visarga-Sandhi 6.1/8.2-8.4) as exact mathematical oracles:
  1. Proposes candidate phoneme-level splits at any junction in a Sanskrit word.
  2. Runs every candidate forward through the Boolean cores.
  3. Keeps ONLY splits that deterministically reconstruct the EXACT input string.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Set, Tuple

from mahesvara_isa import BASE_AVAGRAHA, BASE_VISARGA, LEN_LONG, LEN_SHORT, MahesvaraISA
from sandhi_core import BooleanSandhiCore, RULE_NAMES
from tripadi_core import TripadiHalSandhiCore
from visarga_core import BooleanVisargaCore, VISARGA_RULES


@dataclass(frozen=True)
class SandhiSplit:
    word1: str
    word2: str
    rule: str
    family: str  # "SVARA", "HAL", "VISARGA"


class DeterministicReverseSandhi:
    """Exact forward-verified Reverse Sandhi splitter on the Layer 0 Mahesvara bus."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        self.svara = BooleanSandhiCore(self.isa)
        self.tripadi = TripadiHalSandhiCore(self.isa)
        self.visarga = BooleanVisargaCore(self.isa)

    def split_verified(self, surface: str, lexicon: Set[str] | None = None) -> List[SandhiSplit]:
        """
        Enumerate candidate phoneme splits and certify each via forward Boolean cores.
        If `lexicon` is provided, filters to splits where both word1 and word2 are in `lexicon`.
        """
        words = self.isa.encode_devanagari(surface)
        found: Set[Tuple[str, str, str, str]] = set()
        n = len(words)

        def accept(w1_vec: List[int], w2_vec: List[int], family: str) -> None:
            if not w1_vec or not w2_vec:
                return
            w1 = self.isa.decode_devanagari(w1_vec)
            w2 = self.isa.decode_devanagari(w2_vec)
            if lexicon is not None and (w1 not in lexicon or w2 not in lexicon):
                return
            # Certify by running our Lean-verified forward Boolean core!
            if family == "SVARA":
                rebuilt, rule = self.svara.apply_sandhi(w1, w2, padanta=True)
                if rebuilt == surface and rule != "NONE":
                    found.add((w1, w2, rule, family))
            elif family == "HAL":
                rebuilt, trace = self.tripadi.apply_hal_sandhi(w1, w2, padanta=True)
                if rebuilt == surface and trace:
                    found.add((w1, w2, "->".join(trace), family))
            elif family == "VISARGA":
                if len(w1_vec) >= 2:
                    rebuilt, rule = self.visarga.apply_visarga_sandhi(w1, w2)
                    if rebuilt == surface and not rule.startswith("8.3.15"):
                        found.add((w1, w2, rule, family))

        for i in range(1, n):
            b, l, _, _ = MahesvaraISA.unpack(words[i])
            prefix = words[:i]
            suffix = words[i + 1 :]

            # 1. Reverse Svara-Sandhi candidates at vowel `words[i]`
            if b <= 8:
                # 6.1.101 Savarna Dirgha (long simple vowel -> 4 combinations of short/long)
                if b <= 3 and l == LEN_LONG:
                    for l1 in (LEN_SHORT, LEN_LONG):
                        for l2 in (LEN_SHORT, LEN_LONG):
                            accept(prefix + [MahesvaraISA.pack(b, l1)], [MahesvaraISA.pack(b, l2)] + suffix, "SVARA")
                # 6.1.87 Guna (e -> a/aa + i/ii; o -> a/aa + u/uu)
                if b in (5, 6):
                    r_b = 1 if b == 5 else 2
                    for l1 in (LEN_SHORT, LEN_LONG):
                        for l2 in (LEN_SHORT, LEN_LONG):
                            accept(prefix + [MahesvaraISA.pack(0, l1)], [MahesvaraISA.pack(r_b, l2)] + suffix, "SVARA")
                # 6.1.88 Vrddhi (ai -> a/aa + e/ai; au -> a/aa + o/au)
                if b in (7, 8):
                    r_bases = (5, 7) if b == 7 else (6, 8)
                    for l1 in (LEN_SHORT, LEN_LONG):
                        for rb in r_bases:
                            accept(prefix + [MahesvaraISA.pack(0, l1)], [MahesvaraISA.pack(rb, LEN_LONG)] + suffix, "SVARA")
                # 6.1.113/114 Visarga Utva (o + avagraha -> aḥ + a; o + has -> aḥ + has)
                if b == 6 and i + 1 < n:
                    nb = MahesvaraISA.unpack(words[i + 1])[0]
                    if nb == BASE_AVAGRAHA:
                        accept(
                            prefix + [MahesvaraISA.pack(0, LEN_SHORT), MahesvaraISA.pack(BASE_VISARGA)],
                            [MahesvaraISA.pack(0, LEN_SHORT)] + words[i + 2 :],
                            "VISARGA",
                        )
                    elif 9 <= nb <= 28:
                        accept(
                            prefix + [MahesvaraISA.pack(0, LEN_SHORT), MahesvaraISA.pack(BASE_VISARGA)],
                            words[i + 1 :],
                            "VISARGA",
                        )

            # 2. Reverse Yan (6.1.77: y/v/r/l + vowel -> i/u/r/l + vowel)
            if 10 <= b <= 13 and i + 1 < n and MahesvaraISA.unpack(words[i + 1])[0] <= 8:
                ik_b = b - 9
                lens = (LEN_SHORT,) if ik_b == 4 else (LEN_SHORT, LEN_LONG)
                for l1 in lens:
                    accept(prefix + [MahesvaraISA.pack(ik_b, l1)], words[i + 1 :], "SVARA")

            # 3. Reverse Tripadi Hal-Sandhi (consonant before vowel or consonant)
            if 9 <= b <= 41 and i + 1 < n:
                for orig_c in (37, 34, 35, 36, 38, 28, 26, 24, 27, 25):
                    accept(prefix + [MahesvaraISA.pack(orig_c, LEN_SHORT)], words[i + 1 :], "HAL")

            # 4. Reverse Visarga Satva / Rutva (र्/श्/ष्/स् -> ः)
            if b in (12, 39, 40, 41) and i + 1 < n:
                accept(prefix + [MahesvaraISA.pack(BASE_VISARGA)], words[i + 1 :], "VISARGA")

        return [SandhiSplit(*x) for x in sorted(found)]
