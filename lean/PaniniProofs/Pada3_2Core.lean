/-
  Formal Kernel-Checked Proofs for Pada 3.2 (Past/Present Lakara Apavada Selector).
  Grounded in `ashtadhyayi/3.2.txt` (3.2.110 Lun, 3.2.111 Lan, 3.2.115 Lit, 3.2.123 Lat).

  Proves (with zero `sorry` and zero custom axioms):
    - Theorem 32: Exact 1-of-4 one-hot mutual exclusion for ALL (isPast, isAnadyatana, isParoksa).
    - Theorem 33: Apavada hierarchy (Lit blocks Lan & Lun; Lan blocks Lun).
-/

namespace Panini.Pada3_2Core

@[simp] def b2n (b : Bool) : Nat := if b then 1 else 0

@[simp] def winLat (p _a _r : Bool) : Bool := !p
@[simp] def winLit (p a r : Bool)   : Bool := p && a && r
@[simp] def winLan (p a r : Bool)   : Bool := (p && a) && !winLit p a r
@[simp] def winLun (p a r : Bool)   : Bool := p && !winLan p a r && !winLit p a r

@[simp] def activeCount (p a r : Bool) : Nat :=
  b2n (winLat p a r) + b2n (winLun p a r) + b2n (winLan p a r) + b2n (winLit p a r)

/-- Theorem 32 (Strict One-Hot Determinism & Completeness):
    For ALL (isPast, isAnadyatana, isParoksa), EXACTLY ONE tense rule fires. -/
theorem pada3_2_lakara_exact_one (p a r : Bool) :
    activeCount p a r = 1 := by
  cases p <;> cases a <;> cases r <;> rfl

/-- Theorem 33 (Past-Tense Apavada Blocking Soundness):
    3.2.115 (Lit) blocks 3.2.111 (Lan) & 3.2.110 (Lun); 3.2.111 (Lan) blocks 3.2.110 (Lun). -/
theorem pada3_2_apavada_blocks (p a r : Bool) :
    (winLit p a r = true → winLan p a r = false ∧ winLun p a r = false) ∧
    (winLan p a r = true → winLun p a r = false) := by
  cases p <;> cases a <;> cases r <;> decide

end Panini.Pada3_2Core
