/-
  Formal Kernel-Checked Proofs for Adhyaya 2.3 Karaka -> Vibhakti Hardware Unit.
  Grounded in `ashtadhyayi/2.3.txt` (2.3.1, 2.3.2, 2.3.13, 2.3.18, 2.3.28, 2.3.36, 2.3.46, 2.3.50).

  Proves (with zero `sorry` and zero custom axioms):
    - Theorem 26: Output vibhakti is ALWAYS strictly in 1..7 for ALL inputs.
    - Theorem 27: 2.3.1 (anabhihite): when `abhihita = true`, output is ALWAYS Prathama (1).
    - Theorem 28: Exact Active/Passive voice duality via the single `abhihita` wire.
-/

namespace Panini.Adhyaya2Core

def assignVibhakti (karaka : Nat) (abhihita : Bool) : Nat :=
  if abhihita then 1
  else match karaka with
  | 0 => 3  -- Kartr -> Trtiya
  | 1 => 2  -- Karma -> Dvitiya
  | 2 => 3  -- Karana -> Trtiya
  | 3 => 4  -- Sampradana -> Caturthi
  | 4 => 5  -- Apadana -> Pancami
  | 5 => 7  -- Adhikarana -> Saptami
  | 6 => 6  -- Sesa -> Sasthi
  | _ => 1  -- Pratipadikartha -> Prathama

/-- Theorem 26 (Valid Case Range):
    For ALL karaka codes and `abhihita` states, vibhakti is strictly in 1..7. -/
theorem vibhakti_in_range (k : Nat) (a : Bool) :
    1 ≤ assignVibhakti k a ∧ assignVibhakti k a ≤ 7 := by
  cases a
  · unfold assignVibhakti
    simp only [Bool.false_eq_true, ↓reduceIte]
    split <;> omega
  · simp [assignVibhakti]

/-- Theorem 27 (2.3.1 Anabhihite -> 2.3.46 Prathama Override):
    Whenever a karaka is already expressed (`abhihita = true`), it takes Prathama (1). -/
theorem abhihita_always_prathama (k : Nat) :
    assignVibhakti k true = 1 := rfl

/-- Theorem 28 (Active vs. Passive Voice Duality):
    Flipping the 1-bit `abhihita` wire cleanly switches Active (Kartr=1, Karma=2)
    to Passive (Kartr=3, Karma=1). -/
theorem active_passive_duality :
    (assignVibhakti 0 true = 1 ∧ assignVibhakti 1 false = 2) ∧
    (assignVibhakti 0 false = 3 ∧ assignVibhakti 1 true = 1) := by
  decide

end Panini.Adhyaya2Core
