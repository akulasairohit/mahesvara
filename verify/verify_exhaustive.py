"""
Exhaustive Finite-Domain Formal Verification & Classical Sanskrit Testbench
for the Panini Deterministic Boolean Svara-Sandhi Core.

Proves (with zero approximation):
  1. Mutual Exclusion / Strict Determinism: sum(win_wires) <= 1 across all states.
  2. Total Vowel-Vowel Coverage: sum(win_wires) == 1 for every (ac, ac) pair.
  3. 1-Cycle Fixed-Point Termination: every adjacent pair emitted by a rewrite
     has rule_fired == 0 (no remaining vowel-vowel hiatus).
  4. Exact Gate Count: counts every 2-input NOT/AND/OR/XOR gate in the circuit.
  5. Classical Sanskrit Ground-Truth Accuracy: 20 canonical Sandhi derivations.
"""

from __future__ import annotations
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mahesvara_isa import LEN_LONG, LEN_PLUTA, LEN_SHORT, MahesvaraISA
from sandhi_core import BooleanSandhiCore, RULE_NAMES


def main() -> None:
    t0 = time.perf_counter()
    isa = MahesvaraISA()
    core = BooleanSandhiCore(isa)

    print("=== 1. GROUND-TRUTH SUTRA CHECK (ashtadhyayi/6.1.txt) ===")
    for sid, text in core.sutras.items():
        print(f"  {sid}: {text}")

    print("\n=== 2. EXACT PRIMITIVE GATE COUNT (Single Evaluation) ===")
    sample = core.eval_pair(
        MahesvaraISA.pack(0, LEN_SHORT, 0, 1),
        MahesvaraISA.pack(2, LEN_SHORT, 0, 0),
        track_gates=True,
    )
    assert sample.gate_counts is not None
    print(f"  Gate Complexity: {sample.gate_counts.summary()}")
    print(f"  (Approx. CMOS transistors @ 4T/2-in gate, 2T/NOT, 8T/XOR: "
          f"{sample.gate_counts.not_gates * 2 + (sample.gate_counts.and_gates + sample.gate_counts.or_gates) * 6 + sample.gate_counts.xor_gates * 8}T)")

    print("\n=== 3. EXHAUSTIVE BOOLEAN FORMAL PROOF ===")
    valid_bases = list(range(47))  # 0..42 Mahesvara + 43..46 special
    valid_lens = [LEN_SHORT, LEN_LONG, LEN_PLUTA]

    total_states = 0
    vowel_vowel_states = 0
    fired_count = 0
    rule_hits = {i: 0 for i in range(7)}

    for lb in valid_bases:
        for ll in valid_lens:
            for lpad in (0, 1):
                l_word = MahesvaraISA.pack(lb, ll, 0, lpad)
                for rb in valid_bases:
                    for rl in valid_lens:
                        r_word = MahesvaraISA.pack(rb, rl, 0, 0)
                        res = core.eval_pair(l_word, r_word)
                        total_states += 1

                        # Theorem 1: Strict Mutual Exclusion (at most 1 rule fires)
                        active_sum = sum(res.win_wires)
                        assert active_sum <= 1, (
                            f"CONFLICT at L=({lb},{ll},{lpad}) R=({rb},{rl}): wins={res.win_wires}"
                        )
                        assert res.rule_fired == active_sum

                        rule_hits[res.rule_id] += 1
                        if res.rule_fired:
                            fired_count += 1

                        # Theorem 2: Completeness on all (ac, ac) vowel-vowel pairs
                        if lb <= 8 and rb <= 8:
                            vowel_vowel_states += 1
                            assert active_sum == 1, (
                                f"UNCOVERED vowel pair L=({lb},{ll},{lpad}) R=({rb},{rl})"
                            )

                        # Theorem 3: 1-Cycle Fixed-Point Termination
                        if res.rule_fired:
                            outs = [res.out0, res.out1, res.out2][: res.out_count]
                            for j in range(len(outs) - 1):
                                next_res = core.eval_pair(outs[j], outs[j + 1])
                                assert next_res.rule_fired == 0, (
                                    f"NON-TERMINATING output at L=({lb},{ll},{lpad}) R=({rb},{rl}): "
                                    f"out pair fired {RULE_NAMES[next_res.rule_id]}"
                                )

    elapsed = time.perf_counter() - t0
    print(f"  [PROVED] Theorem 1 (Determinism / Mutual Exclusion): 0 conflicts across {total_states:,} states")
    print(f"  [PROVED] Theorem 2 (Complete Vowel-Vowel Coverage):  100% ({vowel_vowel_states:,}/{vowel_vowel_states:,} states)")
    print(f"  [PROVED] Theorem 3 (1-Cycle Fixed-Point Termination): 0 re-triggers across {fired_count:,} rewrites")
    print(f"  Rule distribution: " + ", ".join(f"{RULE_NAMES[k]}={v}" for k, v in rule_hits.items() if k > 0))
    print(f"  Verification time: {elapsed:.2f}s")

    print("\n=== 4. CLASSICAL SANSKRIT SANDHI TESTBENCH ===")
    test_cases = [
        # (word1, word2, padanta, expected_result, expected_rule)
        ("हिम", "आलय", True, "हिमालय", "6.1.101"),
        ("रवि", "इन्द्र", True, "रवीन्द्र", "6.1.101"),
        ("भानु", "उदय", True, "भानूदय", "6.1.101"),
        ("पितृ", "ऋण", True, "पितॄण", "6.1.101"),
        ("सूर्य", "उदय", True, "सूर्योदय", "6.1.87"),
        ("उप", "इन्द्र", True, "उपेन्द्र", "6.1.87"),
        ("महा", "ऋषि", True, "महर्षि", "6.1.87"),
        ("तव", "ऌकार", True, "तवल्कार", "6.1.87"),
        ("एक", "एक", True, "एकैक", "6.1.88"),
        ("सदा", "एव", True, "सदैव", "6.1.88"),
        ("महा", "ओषधि", True, "महौषधि", "6.1.88"),
        ("इति", "आदि", True, "इत्यादि", "6.1.77"),
        ("सु", "आगत", True, "स्वागत", "6.1.77"),
        ("पितृ", "आदेश", True, "पित्रादेश", "6.1.77"),
        ("हरे", "अव", True, "हरेऽव", "6.1.109"),
        ("विष्णो", "अव", True, "विष्णोऽव", "6.1.109"),
        ("ने", "अन", False, "नयन", "6.1.78"),
        ("भो", "अन", False, "भवन", "6.1.78"),
        ("नै", "अक", False, "नायक", "6.1.78"),
        ("पौ", "अक", False, "पावक", "6.1.78"),
    ]

    passed = 0
    for w1, w2, pad, exp_out, exp_rule in test_cases:
        got_out, got_rule = core.apply_sandhi(w1, w2, padanta=pad)
        ok = (got_out == exp_out) and (got_rule == exp_rule)
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {w1} + {w2} -> {got_out} (expected {exp_out}) via {got_rule}")
        assert ok, f"Mismatch for {w1} + {w2}: got ({got_out}, {got_rule}), expected ({exp_out}, {exp_rule})"
        passed += 1

    print(f"\nALL {passed}/{len(test_cases)} CLASSICAL SANDHI TESTS PASSED.")


if __name__ == "__main__":
    main()
