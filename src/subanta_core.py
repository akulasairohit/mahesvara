"""
Subanta (a-stem Masculine & Neuter Noun Declension, Adhyaya 4.1 + 7.1)
+ Pure-Boolean Natva Retroflexion Core (8.4.1-8.4.2: न -> ण).

Demonstrates:
  - 8 cases x 3 numbers = 24 inflected forms for any a-stem masculine/neuter noun
  - 8.4.1 rasabhyam no nah samanapade + 8.4.2 atkupvangnumvyavaye 'pi:
    automatically retroflexes न (18) -> ण (17) when preceded in the same word by
    र् (12), ऋ (3), or ष् (40) with only allowed intervening phonemes
    (vowels ac [0..8], h/y/v [9..11], velars [16,21,26,29,37], labials [15,20,25,30,38], anusvara [43]).
"""

from __future__ import annotations
from typing import Dict, List, Tuple

from mahesvara_isa import BASE_ANUSVARA, LEN_LONG, LEN_SHORT, MahesvaraISA

# 8.4.2 allowed intervening phonemes (at-ku-pu-ang-num):
# vowels [0..8], ह(9), य(10), व(11), velars (क37,ख29,ग26,घ21,ङ16), labials (प38,फ30,ब25,भ20,म15), anusvara(43)
NATVA_TRANSPARENT = set(range(0, 12)) | {16, 21, 26, 29, 37, 15, 20, 25, 30, 38, BASE_ANUSVARA}
NATVA_TRIGGERS = {3, 12, 40}  # ऋ(3), र्(12), ष्(40)

# a-stem Masculine suP forms (after 4.1.2 + 7.1.12/13/54 + 6.1 Sandhi + 8.2.66/8.3.15 visarga)
# Indexed by [vibhakti 0..7 (1..7 + Sambodhana)][vacana 0..2]
MASC_A_ENDINGS = [
    ["ः",   "औ",     "आः"],     # 1 Prathama
    ["म्",  "औ",     "आन्"],    # 2 Dvitiya
    ["एन",  "आभ्याम्", "ऐः"],    # 3 Trtiya (7.1.12 ina -> ena)
    ["आय",  "आभ्याम्", "एभ्यः"], # 4 Caturthi (7.1.13 ner yah)
    ["आत्", "आभ्याम्", "एभ्यः"], # 5 Pancami (7.1.12)
    ["स्य", "अयोः",  "आनाम्"],  # 6 Sasthi (7.1.12 + 7.1.54 nut)
    ["ए",   "अयोः",  "एषु"],    # 7 Saptami (6.1.87 + 8.3.59 satva)
    ["",    "औ",     "आः"],     # 8 Sambodhana
]

NEUT_A_ENDINGS = [
    ["म्",  "ए",     "आनि"],    # 1 Prathama (7.1.24 + 7.1.20 + 7.1.72 num)
    ["म्",  "ए",     "आनि"],    # 2 Dvitiya
    ["एन",  "आभ्याम्", "ऐः"],    # 3 Trtiya
    ["आय",  "आभ्याम्", "एभ्यः"], # 4 Caturthi
    ["आत्", "आभ्याम्", "एभ्यः"], # 5 Pancami
    ["स्य", "अयोः",  "आनाम्"],  # 6 Sasthi
    ["ए",   "अयोः",  "एषु"],    # 7 Saptami
    ["",    "ए",     "आनि"],    # 8 Sambodhana
]


class SubantaNatvaCore:
    """a-stem Subanta generator + pure finite-state Natva (8.4.1-8.4.2) retroflexion core."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()

    @staticmethod
    def apply_natva_8_4_1_2(words: List[int]) -> Tuple[List[int], bool]:
        """
        1-bit finite-state machine for Panini 8.4.1-8.4.2 + 8.4.37 (padantasya na):
        State `armed` = 1 when a trigger (ऋ 3, र् 12, ष् 40) is seen; stays 1 across
        transparent phonemes (at-ku-pu); resets to 0 on any opaque coronal consonant.
        When `armed == 1` and non-final न (18) is followed by a vowel/y/v/m/n,
        retroflexes न (18) -> ण (17)!
        """
        out = list(words)
        armed = 0
        fired = False
        n = len(out)
        for i in range(n):
            b, l, nas, pad = MahesvaraISA.unpack(out[i])
            if b in NATVA_TRIGGERS:
                armed = 1
            elif b == 18 and armed == 1:
                # 8.4.37 padantasya: do NOT retroflex word-final न् (e.g. रामान् stays रामान्!)
                if i + 1 < n:
                    nb, _, _, _ = MahesvaraISA.unpack(out[i + 1])
                    if nb <= 11 or nb in (15, 18):  # followed by vowel/y/v/m/n
                        out[i] = MahesvaraISA.pack(17, l, nas, pad)
                        fired = True
                armed = 0
            elif b not in NATVA_TRANSPARENT:
                armed = 0
        return out, fired

    def decline_a_stem(self, stem: str, neuter: bool = False) -> List[List[str]]:
        """Decline an a-stem noun across all 8 cases x 3 numbers on the Layer 0 bus."""
        stem_words = self.isa.encode_devanagari(stem)
        # Verify final short 'अ' (base=0, len=0)
        b_last, l_last, _, _ = MahesvaraISA.unpack(stem_words[-1])
        assert b_last == 0 and l_last == LEN_SHORT, f"Expected a-stem ending in short अ: {stem}"
        base_stem = stem_words[:-1]  # strip stem-final 'अ' before vowel-initial endings

        table = NEUT_A_ENDINGS if neuter else MASC_A_ENDINGS
        result: List[List[str]] = []
        for row in table:
            out_row: List[str] = []
            for end in row:
                if end == "":
                    combined = list(stem_words)
                elif end[0] in ("ः", "म", "स"):  # attaches directly to full a-stem (रामः, रामम्, रामस्य)
                    combined = stem_words + self.isa.encode_devanagari(end, padanta_last=True)
                else:  # vowel-initial merged ending replaces stem-final अ (रामेण, रामाय, रामाणाम्)
                    combined = base_stem + self.isa.encode_devanagari(end, padanta_last=True)
                combined, _ = self.apply_natva_8_4_1_2(combined)
                out_row.append(self.isa.decode_devanagari(combined))
            result.append(out_row)
        return result


if __name__ == "__main__":
    core = SubantaNatvaCore()
    for noun, neut in [("देव", False), ("राम", False), ("वृक्ष", False), ("फल", True), ("मित्र", True)]:
        decl = core.decline_a_stem(noun, neuter=neut)
        print(f"{noun} ({'neuter' if neut else 'masc'}): "
              f"1={decl[0]} | 3={decl[2]} | 6={decl[5]}")
