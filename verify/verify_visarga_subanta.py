"""
Verification Suite for Visarga-Sandhi Core + Subanta (a-stem) + Natva (8.4.1-8.4.2).
"""

from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mahesvara_isa import BASE_VISARGA, LEN_SHORT, MahesvaraISA
from subanta_core import SubantaNatvaCore
from visarga_core import BooleanVisargaCore


def main() -> None:
    isa = MahesvaraISA()
    vcore = BooleanVisargaCore(isa)
    score = SubantaNatvaCore(isa)

    print("=== 1. BOOLEAN VISARGA-SANDHI VERIFICATION ===")
    gc = vcore.eval_triple(
        MahesvaraISA.pack(0, LEN_SHORT),
        MahesvaraISA.pack(BASE_VISARGA),
        MahesvaraISA.pack(0, LEN_SHORT),
        track_gates=True,
    ).gate_counts
    assert gc is not None
    print(f"  Visarga Core Gate Count: {gc.summary()}")

    vis_tests = [
        ("रामः", "अयम्", "रामोऽयम्", "6.1.113:utva_avagraha"),
        ("कः", "अपि", "कोऽपि", "6.1.113:utva_avagraha"),
        ("मनः", "रथः", "मनोरथः", "6.1.114:utva_hasi"),
        ("मनः", "हरः", "मनोहरः", "6.1.114:utva_hasi"),
        ("मुनिः", "इति", "मुनिरिति", "8.2.66:rutva"),
        ("गुरुः", "ब्रह्मा", "गुरुर्ब्रह्मा", "8.2.66:rutva"),
        ("रामः", "च", "रामश्च", "8.3.34+8.4.40:satva_palatal"),
        ("कः", "चित्", "कश्चित्", "8.3.34+8.4.40:satva_palatal"),
        ("धनुः", "टङ्कारः", "धनुष्टङ्कारः", "8.3.34+8.4.41:satva_retroflex"),
        ("नमः", "ते", "नमस्ते", "8.3.34:satva_dental"),
        ("मनः", "तापः", "मनस्तापः", "8.3.34:satva_dental"),
    ]
    for w1, w2, exp_out, exp_rule in vis_tests:
        got, rule = vcore.apply_visarga_sandhi(w1, w2)
        assert got == exp_out and rule == exp_rule, f"{w1}+{w2}: got ({got}, {rule}), exp ({exp_out}, {exp_rule})"
        print(f"  [PASS] {w1} + {w2} -> {got} ({rule})")

    print("\n=== 2. SUBANTA (8 CASES x 3 NUMBERS) + NATVA (8.4.1-8.4.2 & 8.4.37) ===")
    deva = score.decline_a_stem("देव", neuter=False)
    rama = score.decline_a_stem("राम", neuter=False)
    vrksa = score.decline_a_stem("वृक्ष", neuter=False)
    phala = score.decline_a_stem("फल", neuter=True)
    mitra = score.decline_a_stem("मित्र", neuter=True)

    # Check Natva contrasts: देव stays न, राम & वृक्ष & मित्र trigger 8.4.1-2 (न -> ण),
    # while word-final रामान् obeys 8.4.37 (padantasya) and stays न्!
    assert deva[2][0] == "देवेन" and deva[5][2] == "देवानाम्"
    assert rama[2][0] == "रामेण" and rama[5][2] == "रामाणाम्" and rama[1][2] == "रामान्"
    assert vrksa[2][0] == "वृक्षेण" and vrksa[5][2] == "वृक्षाणाम्"
    assert phala[0][2] == "फलानि" and phala[2][0] == "फलेन"
    assert mitra[0][2] == "मित्राणि" and mitra[2][0] == "मित्रेण" and mitra[5][2] == "मित्राणाम्"

    print(f"  [PASS] देव  (no trigger): 3.sg={deva[2][0]}, 6.pl={deva[5][2]}")
    print(f"  [PASS] राम  (र् trigger): 3.sg={rama[2][0]}, 6.pl={rama[5][2]}, 2.pl={rama[1][2]} (8.4.37 padanta block)")
    print(f"  [PASS] वृक्ष (ष् trigger): 3.sg={vrksa[2][0]}, 6.pl={vrksa[5][2]}")
    print(f"  [PASS] फल   (neuter):     1.pl={phala[0][2]}, 3.sg={phala[2][0]}")
    print(f"  [PASS] मित्र (neuter+र्):  1.pl={mitra[0][2]}, 3.sg={mitra[2][0]}, 6.pl={mitra[5][2]}")
    print("\nALL VISARGA-SANDHI, SUBANTA & NATVA VERIFICATIONS PASSED.")


if __name__ == "__main__":
    main()
