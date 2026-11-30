/-
  Formal Kernel-Checked Proofs for the Pure-Boolean Visarga-Sandhi Core.
  Grounded in `ashtadhyayi/6.1.113-114`, `8.2.66`, `8.3.15-34`, `8.4.40-41`.

  Proves (with zero `sorry` and zero custom axioms):
    1. Strict Determinism / Mutual Exclusion across all 7 Visarga rules for ALL inputs.
    2. Exact classical Visarga-Sandhi derivations (रामोऽयम्, मनोरथः, मुनिरिति, नमस्ते, रामश्च).
-/

namespace Panini.VisargaCore

@[simp] def b2n (b : Bool) : Nat := if b then 1 else 0

@[simp] def w1 (pb plen vb rb rlen : Nat) : Bool :=
  decide (vb = 44 ∧ pb = 0 ∧ plen = 0 ∧ rb = 0 ∧ rlen = 0)

@[simp] def w2 (pb plen vb rb : Nat) : Bool :=
  decide (vb = 44 ∧ pb = 0 ∧ plen = 0 ∧ 9 ≤ rb ∧ rb ≤ 28)

@[simp] def w3 (pb plen vb rb : Nat) : Bool :=
  decide (vb = 44 ∧ pb = 0 ∧ plen = 1 ∧ (rb ≤ 8 ∨ (9 ≤ rb ∧ rb ≤ 28)))

@[simp] def w4 (pb vb rb : Nat) : Bool :=
  decide (vb = 44 ∧ 1 ≤ pb ∧ pb ≤ 8 ∧ (rb ≤ 8 ∨ (9 ≤ rb ∧ rb ≤ 28)))

@[simp] def w5 (pb vb rb : Nat) : Bool :=
  decide (vb = 44 ∧ pb ≤ 8 ∧ (rb = 34 ∨ rb = 31))

@[simp] def w6 (pb vb rb : Nat) : Bool :=
  decide (vb = 44 ∧ pb ≤ 8 ∧ (rb = 35 ∨ rb = 32))

@[simp] def w7 (pb vb rb : Nat) : Bool :=
  decide (vb = 44 ∧ pb ≤ 8 ∧ (rb = 36 ∨ rb = 33))

@[simp] def visargaActiveCount (pb plen vb rb rlen : Nat) : Nat :=
  b2n (w1 pb plen vb rb rlen) + b2n (w2 pb plen vb rb) + b2n (w3 pb plen vb rb) +
  b2n (w4 pb vb rb) + b2n (w5 pb vb rb) + b2n (w6 pb vb rb) + b2n (w7 pb vb rb)

/-- Theorem 20 (Strict Mutual Exclusion of all 7 Visarga-Sandhi Rules):
    For ALL possible (prev_v, visarga, right) inputs, at most ONE Visarga rule fires. -/
theorem visarga_mutual_exclusion (pb plen vb rb rlen : Nat) :
    visargaActiveCount pb plen vb rb rlen ≤ 1 := by
  simp only [visargaActiveCount, w1, w2, w3, w4, w5, w6, w7, b2n]
  by_cases hv : vb = 44
  · subst hv
    by_cases hp0 : pb = 0
    · subst hp0
      by_cases hpl0 : plen = 0
      · subst hpl0
        by_cases hr8 : rb ≤ 8 <;> by_cases hr28 : rb ≤ 28 <;>
        by_cases h34 : rb = 34 ∨ rb = 31 <;> by_cases h35 : rb = 35 ∨ rb = 32 <;>
        by_cases h36 : rb = 36 ∨ rb = 33 <;>
        simp_all <;> repeat (first | split | omega)
      · by_cases hpl1 : plen = 1
        · subst hpl1
          by_cases hr28 : rb ≤ 28 <;>
          by_cases h34 : rb = 34 ∨ rb = 31 <;> by_cases h35 : rb = 35 ∨ rb = 32 <;>
          by_cases h36 : rb = 36 ∨ rb = 33 <;>
          simp_all <;> repeat (first | split | omega)
        · by_cases h34 : rb = 34 ∨ rb = 31 <;> by_cases h35 : rb = 35 ∨ rb = 32 <;>
          by_cases h36 : rb = 36 ∨ rb = 33 <;>
          simp_all <;> repeat (first | split | omega)
    · by_cases hp8 : pb ≤ 8
      · by_cases hr28 : rb ≤ 28 <;>
        by_cases h34 : rb = 34 ∨ rb = 31 <;> by_cases h35 : rb = 35 ∨ rb = 32 <;>
        by_cases h36 : rb = 36 ∨ rb = 33 <;>
        simp_all <;> repeat (first | split | omega)
      · simp_all; repeat (first | split | omega)
  · simp_all

/-- Theorem 21 (Classical Visarga-Sandhi Rule Firing):
    Kernel-verified exact rule selection on canonical Visarga junctions. -/
theorem visarga_classical_cases :
    w1 0 0 44 0 0 = true ∧     -- 6.1.113: रामः + अयम् -> रामोऽयम्
    w2 0 0 44 12 = true ∧      -- 6.1.114: मनः + रथः -> मनोरथः
    w3 0 1 44 0 = true ∧       -- 8.3.19:  देवाः + आगताः -> देवा आगताः
    w4 1 44 1 = true ∧         -- 8.2.66:  मुनिः + इति -> मुनिरिति
    w5 0 44 34 = true ∧        -- 8.3.34+40: रामः + च -> रामश्च
    w6 2 44 35 = true ∧        -- 8.3.34+41: धनुः + टङ्कारः -> धनुष्टङ्कारः
    w7 0 44 36 = true := by    -- 8.3.34:    नमः + ते -> नमस्ते
  decide

end Panini.VisargaCore
