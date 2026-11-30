/-
  Formal Kernel-Checked Proofs for Adhyaya 1 Global Type System & It-Lopa Header.
  Grounded in `ashtadhyayi/1.1.txt`, `1.3.txt`, `1.4.txt`.

  Proves (with zero `sorry` and zero custom axioms):
    - Theorem 22: 1.1.1 (Vrddhi) and 1.1.2 (Guna) are strictly disjoint for ALL phonemes.
    - Theorem 23: 1.1.10 (Najjhalau) guarantees no vowel is ever savarna with a consonant.
    - Theorem 24: 1.3.4 (Na vibhaktau tusmah) strictly blocks 1.3.3 (Halantyam) in vibhakti.
    - Theorem 25: 1.4.10-12 partitions every vowel into exact 1-of-2 (Laghu XOR Guru).
-/

namespace Panini.Adhyaya1Core

@[simp] def isVrddhi (b len : Nat) : Bool :=
  (b == 0 && len == 1) || (7 ≤ b && b ≤ 8)

@[simp] def isGuna (b len : Nat) : Bool :=
  (b == 0 && len == 0) || (5 ≤ b && b ≤ 6)

@[simp] def isSavarnaVowel (b0 b1 : Nat) : Bool :=
  (b0 ≤ 8) && (b1 ≤ 8) && (b0 == b1)

@[simp] def isTusma (b : Nat) : Bool :=
  b == 36 || b == 33 || b == 28 || b == 23 || b == 18 || b == 41 || b == 15

@[simp] def it133 (b : Nat) (isVibhakti : Bool) : Bool :=
  (9 ≤ b && b ≤ 42) && !(isVibhakti && isTusma b)

@[simp] def isGuru14 (b len : Nat) : Bool :=
  (b ≤ 8) && ((len == 1) || (len == 2) || (5 ≤ b && b ≤ 8))

@[simp] def isLaghu14 (b len : Nat) : Bool :=
  (b ≤ 8) && !((len == 1) || (len == 2) || (5 ≤ b && b ≤ 8))

/-- Theorem 22 (1.1.1 Vrddhi and 1.1.2 Guna Are Strictly Disjoint):
    No phoneme can simultaneously be both Vrddhi and Guna. -/
theorem vrddhi_guna_disjoint (b len : Nat) :
    ¬(isVrddhi b len = true ∧ isGuna b len = true) := by
  simp only [isVrddhi, isGuna, Bool.or_eq_true, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq]
  omega

/-- Theorem 23 (1.1.10 Najjhalau):
    No vowel (b0 ≤ 8) is ever Savarna with any consonant (9 ≤ b1 ≤ 42). -/
theorem savarna_blocks_vowel_consonant (b0 b1 : Nat) (_hv : b0 ≤ 8) (hc : 9 ≤ b1) :
    isSavarnaVowel b0 b1 = false := by
  simp only [isSavarnaVowel, Bool.and_eq_false_iff, decide_eq_false_iff_not, beq_eq_false_iff_ne]
  omega

/-- Theorem 24 (1.3.4 Apavada Blocks 1.3.3 Halantyam):
    Any final dental, 's', or 'm' in a vibhakti suffix is NEVER deleted by 1.3.3. -/
theorem it_lopa_1_3_4_blocks_1_3_3 (b : Nat) (ht : isTusma b = true) :
    it133 b true = false := by
  simp only [it133, ht, Bool.true_and, Bool.not_true, Bool.and_false]

/-- Theorem 25 (1.4.10-12 Exact Laghu/Guru Partition on Vowels):
    Every vowel (b ≤ 8) is EITHER Laghu OR Guru, and NEVER both. -/
theorem panini_laghu_guru_partition (b len : Nat) (hv : b ≤ 8) :
    (isLaghu14 b len = true ∨ isGuru14 b len = true) ∧
    ¬(isLaghu14 b len = true ∧ isGuru14 b len = true) := by
  simp only [isLaghu14, isGuru14, hv, decide_true, Bool.true_and]
  cases h : ((len == 1) || (len == 2) || (5 ≤ b && b ≤ 8)) <;> simp <;> omega

end Panini.Adhyaya1Core
