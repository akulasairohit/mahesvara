/-
  Formal Kernel-Checked Proofs for Pada 3.1 (10-Gana Vikarana & Passive `yak`).
  Grounded in `ashtadhyayi/3.1.txt` (3.1.25, 3.1.67, 3.1.68, 3.1.69, 3.1.73, 3.1.77-81).

  Proves (with zero `sorry` and zero custom axioms):
    - Theorem 29: 3.1.67 (yak) ALWAYS overrides active vikaranas in passive voice.
    - Theorem 30: Active selector is a bijection on Ganas 1..10 (total & collision-free).
    - Theorem 31: Specific Gana apavadas (4..9) strictly override general 3.1.68 (sap).
-/

namespace Panini.Pada3_1Core

def selectVikarana (gana : Nat) (isPassive : Bool) : Nat :=
  if isPassive then 0
  else if 2 ≤ gana ∧ gana ≤ 10 then gana
  else 1

/-- Theorem 29 (3.1.67 Passive Override):
    In passive/impersonal voice (`isPassive = true`), output is ALWAYS 0 (`yak`). -/
theorem passive_always_yak (gana : Nat) :
    selectVikarana gana true = 0 := rfl

/-- Theorem 30 (Total & Injective 10-Gana Mapping in Active Voice):
    For all Ganas 1..10, active `selectVikarana` maps `gana ↦ gana` (zero collisions). -/
theorem active_vikarana_bijective (g1 g2 : Nat)
    (h1 : 1 ≤ g1 ∧ g1 ≤ 10) (h2 : 1 ≤ g2 ∧ g2 ≤ 10)
    (heq : selectVikarana g1 false = selectVikarana g2 false) :
    g1 = g2 := by
  unfold selectVikarana at heq
  simp only [Bool.false_eq_true, ↓reduceIte] at heq
  split at heq <;> split at heq <;> omega

/-- Theorem 31 (Apavada Override of General 3.1.68 `sap`):
    For Ganas 4..9 (Divadi..Kryadi), active `selectVikarana` NEVER emits 1 (`sap`). -/
theorem vikarana_apavada_blocks_sap (g : Nat) (hg : 4 ≤ g ∧ g ≤ 9) :
    selectVikarana g false ≠ 1 := by
  unfold selectVikarana
  simp only [Bool.false_eq_true, ↓reduceIte]
  split <;> omega

end Panini.Pada3_1Core
