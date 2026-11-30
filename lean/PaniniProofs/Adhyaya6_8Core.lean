/-
  Formal Kernel-Checked Proofs for Adhyayas 6-8 (7.2.35 iT-Augment & 8.3.59 Satva).
  Grounded in `ashtadhyayi/7.2.txt` (7.2.10, 7.2.35) & `8.3.txt` (8.3.57, 8.3.59).
-/

namespace Panini.Adhyaya6_8Core

@[simp] def isVal (b : Nat) : Bool :=
  (11 ≤ b && b ≤ 42) || (b == 9)

@[simp] def insertIt (isArdha : Bool) (sufInit : Nat) (isAnit : Bool) : Bool :=
  isArdha && isVal sufInit && !isAnit

/-- Theorem 37 (7.2.10 Anit Strictly Blocks 7.2.35 iT-Augment):
    An Anit root NEVER receives the 7.2.35 iT-augment. -/
theorem anit_blocks_it_augment (isArdha : Bool) (sufInit : Nat) :
    insertIt isArdha sufInit true = false := by
  simp [insertIt]

@[simp] def isInKu (b : Nat) : Bool :=
  (1 ≤ b && b ≤ 12) || b == 16 || b == 21 || b == 26 || b == 29 || b == 37

@[simp] def applySatva (prev target : Nat) (isPratyaya : Bool) : Nat :=
  if isPratyaya && (target == 41) && isInKu prev then 40 else target

/-- Theorem 38 (8.3.59 Satva Idempotence):
    Applying Satva twice equals applying it once. -/
theorem satva_idempotent (prev target : Nat) (ip : Bool) :
    applySatva prev (applySatva prev target ip) ip = applySatva prev target ip := by
  unfold applySatva
  by_cases h : (ip && (target == 41) && isInKu prev) = true
  · simp only [h, Bool.false_eq_true, ↓reduceIte]
    have h40 : (ip && (40 == 41) && isInKu prev) = false := by simp
    simp only [h40, Bool.false_eq_true, ↓reduceIte]
  · simp only [h, Bool.false_eq_true, ↓reduceIte]

/-- Theorem 39 (8.3.57 Non-Trigger on अ/आ):
    Base vowel `0` (अ/आ) NEVER triggers Satva retroflexion (e.g., रमासु stays स, whereas रामेषु becomes ष). -/
theorem satva_never_after_a (target : Nat) (ip : Bool) :
    applySatva 0 target ip = target := by
  simp [applySatva, isInKu]

end Panini.Adhyaya6_8Core
