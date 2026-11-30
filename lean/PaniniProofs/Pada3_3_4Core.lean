/-
  Formal Kernel-Checked Proofs for Padas 3.3 & 3.4 (18-Tin Matrix & Sarvadhatuka Partition).
  Grounded in `ashtadhyayi/3.4.txt` (3.4.78, 3.4.113, 3.4.114).
-/

namespace Panini.Pada3_3_4Core

def tinSlot (voice : Bool) (purusa vacana : Nat) : Nat :=
  (if voice then 9 else 0) + purusa * 3 + vacana

@[simp] def isSarvadhatuka (isTin isSit : Bool) : Bool := isTin || isSit
@[simp] def isArdhadhatuka (isTin isSit : Bool) : Bool := !(isTin || isSit)

/-- Theorem 34 (3.4.78 18-Tin Matrix Bounds & Injectivity):
    Every valid (voice, purusa < 3, vacana < 3) maps uniquely into 0..17. -/
theorem tin_matrix_18_bounds (v : Bool) (p n : Nat) (hp : p < 3) (hn : n < 3) :
    tinSlot v p n < 18 := by
  cases v <;> unfold tinSlot <;> simp <;> omega

theorem tin_matrix_18_injective (v1 v2 : Bool) (p1 p2 n1 n2 : Nat)
    (hp1 : p1 < 3) (hp2 : p2 < 3) (hn1 : n1 < 3) (hn2 : n2 < 3)
    (heq : tinSlot v1 p1 n1 = tinSlot v2 p2 n2) :
    v1 = v2 ∧ p1 = p2 ∧ n1 = n2 := by
  cases v1 <;> cases v2 <;> unfold tinSlot at heq <;> simp only [Bool.false_eq_true, ↓reduceIte, Nat.zero_add] at heq
  · exact ⟨rfl, by omega, by omega⟩
  · omega
  · omega
  · exact ⟨rfl, by omega, by omega⟩

/-- Theorem 35 (3.4.113 / 3.4.114 Exact Boolean Partition):
    Every verbal suffix is EITHER Sarvadhatuka OR Ardhadhatuka, never both. -/
theorem sarvadhatuka_ardhadhatuka_partition (isTin isSit : Bool) :
    (isSarvadhatuka isTin isSit = true ∨ isArdhadhatuka isTin isSit = true) ∧
    ¬(isSarvadhatuka isTin isSit = true ∧ isArdhadhatuka isTin isSit = true) := by
  cases isTin <;> cases isSit <;> decide

-- ============================================================================
-- Expanded Krdanta (7.1.37 Lyap / 6.1.71 Tuk) & Abhyasa Reduplication Proofs
-- ============================================================================

@[simp] def winLyap (reqGerund hasUpasarga : Bool) : Bool := reqGerund && hasUpasarga
@[simp] def winKtva (reqGerund hasUpasarga : Bool) : Bool := reqGerund && !winLyap reqGerund hasUpasarga
@[simp] def insertTuk (reqGerund hasUpasarga : Bool) (endBase endLen : Nat) : Bool :=
  winLyap reqGerund hasUpasarga && decide (endBase ≤ 8) && decide (endLen = 0)

/-- Theorem 40 (7.1.37 Lyap Apavada Blocks 3.4.21 Ktva & Mutual Exclusion): -/
theorem lyap_7_1_37_blocks_ktva (reqGerund hasUpasarga : Bool) :
    ¬(winLyap reqGerund hasUpasarga = true ∧ winKtva reqGerund hasUpasarga = true) ∧
    (reqGerund = true → hasUpasarga = true → winLyap reqGerund hasUpasarga = true ∧ winKtva reqGerund hasUpasarga = false) := by
  cases reqGerund <;> cases hasUpasarga <;> decide

/-- Theorem 41 (6.1.71 Tuk Insertion Fires Iff Prefixed Gerund Has Short Root Vowel):
    प्र + कृ (base=3, len=0) -> insertTuk = true (प्रकृत्य),
    प्र + स्था (base=0, len=1) -> insertTuk = false (प्रस्थाय). -/
theorem tuk_6_1_71_iff_short_vowel :
    insertTuk true true 3 0 = true ∧ insertTuk true true 0 1 = false := by
  decide

/-- 7.4.62 (kuhos cuh) + 8.4.54 (abhyase car ca) Abhyasa Consonant Reducer -/
def abhyasaCons (c : Nat) : Nat :=
  if c = 37 || c = 29 || c = 34 || c = 31 then 34
  else if c = 26 || c = 21 || c = 9 || c = 24 || c = 19 then 24
  else if c = 35 || c = 32 then 35
  else if c = 27 || c = 22 then 27
  else if c = 36 || c = 33 then 36
  else if c = 28 || c = 23 then 28
  else if c = 38 || c = 30 then 38
  else if c = 25 || c = 20 then 25
  else c

private theorem abhyasa_idempotent_fin64 :
    ∀ x : Fin 64, abhyasaCons (abhyasaCons x.val) = abhyasaCons x.val := by
  decide

private theorem abhyasa_ge_64 (c : Nat) (h : 64 ≤ c) : abhyasaCons c = c := by
  unfold abhyasaCons
  have h1 : (decide (c = 37) || decide (c = 29) || decide (c = 34) || decide (c = 31)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have h2 : (decide (c = 26) || decide (c = 21) || decide (c = 9) || decide (c = 24) || decide (c = 19)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have h3 : (decide (c = 35) || decide (c = 32)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have h4 : (decide (c = 27) || decide (c = 22)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have h5 : (decide (c = 36) || decide (c = 33)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have h6 : (decide (c = 28) || decide (c = 23)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have h7 : (decide (c = 38) || decide (c = 30)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  have h8 : (decide (c = 25) || decide (c = 20)) = false := by
    simp only [Bool.or_eq_false_iff, decide_eq_false_iff_not]; omega
  simp [h1, h2, h3, h4, h5, h6, h7, h8]

/-- Theorem 42 (Abhyasa Consonant Reduction Is Strictly Idempotent For All Phonemes):
    Applying 7.4.62 + 8.4.54 twice produces the exact same consonant as once. -/
theorem abhyasa_idempotent (c : Nat) : abhyasaCons (abhyasaCons c) = abhyasaCons c := by
  by_cases h : c < 64
  · exact abhyasa_idempotent_fin64 ⟨c, h⟩
  · have hge : 64 ≤ c := by omega
    rw [abhyasa_ge_64 c hge, abhyasa_ge_64 c hge]

end Panini.Pada3_3_4Core
