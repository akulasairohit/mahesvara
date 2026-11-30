"""
Symbolic SMT Formal Verification Script (Z3) for `panini_sandhi_core`.

Run with:
    pip install z3-solver
    python3 verify/verify_z3.py

Symbolically proves over the entire 20-bit input space (1,048,576 states):
  1. Strict Mutual Exclusion: no two rules can ever fire simultaneously.
  2. Complete Vowel-Vowel Coverage: every (ac, ac) pair triggers exactly 1 rule.
"""

from __future__ import annotations
import sys

try:
    from z3 import And, BitVec, BitVecVal, Extract, If, Not, Or, Solver, UGE, ULE, unsat
except ImportError:
    print("z3-solver is not installed. Run: pip install z3-solver")
    sys.exit(1)


def main() -> None:
    L = BitVec("left_in", 10)
    R = BitVec("right_in", 10)

    l_base = Extract(5, 0, L)
    l_padanta = Extract(9, 9, L) == BitVecVal(1, 1)
    r_base = Extract(5, 0, R)
    r_len = Extract(7, 6, R)

    # Pratyahara range predicates (from mahesvara_sutrani.txt)
    l_in_ak = ULE(l_base, BitVecVal(4, 6))
    r_in_ak = ULE(r_base, BitVecVal(4, 6))
    l_in_ik = And(UGE(l_base, BitVecVal(1, 6)), ULE(l_base, BitVecVal(4, 6)))
    r_in_ac = ULE(r_base, BitVecVal(8, 6))
    l_in_ec = And(UGE(l_base, BitVecVal(5, 6)), ULE(l_base, BitVecVal(8, 6)))
    r_in_ec = And(UGE(r_base, BitVecVal(5, 6)), ULE(r_base, BitVecVal(8, 6)))
    l_in_eng = And(UGE(l_base, BitVecVal(5, 6)), ULE(l_base, BitVecVal(6, 6)))

    # Raw sutra matches
    raw_101 = And(l_in_ak, r_in_ak, l_base == r_base)
    raw_88 = And(l_base == BitVecVal(0, 6), r_in_ec)
    raw_87 = And(l_base == BitVecVal(0, 6), r_in_ac)
    raw_77 = And(l_in_ik, r_in_ac)
    raw_109 = And(l_in_eng, l_padanta, r_base == BitVecVal(0, 6), r_len == BitVecVal(0, 2))
    raw_78 = And(l_in_ec, r_in_ac)

    # Apavada inhibitory blocking
    win_101 = raw_101
    win_88 = raw_88
    win_87 = And(raw_87, Not(win_101), Not(win_88))
    win_77 = And(raw_77, Not(win_101))
    win_109 = raw_109
    win_78 = And(raw_78, Not(win_109))

    wins = [win_101, win_88, win_87, win_77, win_109, win_78]
    active_count = sum(If(w, BitVecVal(1, 4), BitVecVal(0, 4)) for w in wins)

    # Proof 1: Mutual exclusion over ALL 2^20 bit patterns
    s1 = Solver()
    s1.add(UGE(active_count, BitVecVal(2, 4)))
    assert s1.check() == unsat, f"Mutual exclusion violated: {s1.model()}"
    print("[Z3 PROVED] Theorem 1: Strict Mutual Exclusion across all 2^20 inputs (UNSAT)")

    # Proof 2: Complete coverage on all vowel-vowel (ac, ac) pairs
    s2 = Solver()
    s2.add(ULE(l_base, BitVecVal(8, 6)), ULE(r_base, BitVecVal(8, 6)))
    s2.add(active_count != BitVecVal(1, 4))
    assert s2.check() == unsat, f"Coverage gap found: {s2.model()}"
    print("[Z3 PROVED] Theorem 2: Exact 1-of-6 Coverage on all (ac, ac) pairs (UNSAT)")


if __name__ == "__main__":
    main()
