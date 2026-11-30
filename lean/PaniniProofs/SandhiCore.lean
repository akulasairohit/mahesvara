/-
  Formal Kernel-Checked Proofs for the Panini Deterministic Boolean Svara-Sandhi Core.
  Grounded in `mahesvara_sutrani.txt` (6-bit base index 0..42, 43..46 special)
  and `ashtadhyayi/6.1.txt` (6.1.101, 6.1.88, 6.1.87, 6.1.77, 6.1.109, 6.1.78).
-/

namespace Panini.SandhiCore

/-- 10-bit Mahesvara ISA Phoneme Register -/
structure Phoneme where
  base    : Nat   -- 0..42 Mahesvara ISA, 43=anusvara, 44=visarga, 45=avagraha, 46=NULL
  len     : Nat   -- 0=short, 1=long, 2=pluta
  nasal   : Bool
  padanta : Bool
deriving DecidableEq, Repr

-- Special phoneme constants
def PH_NULL     : Phoneme := ⟨46, 0, false, false⟩
def PH_AVAGRAHA : Phoneme := ⟨45, 0, false, false⟩
def PH_A_SHORT  : Phoneme := ⟨0,  0, false, false⟩
def PH_A_LONG   : Phoneme := ⟨0,  1, false, false⟩
def PH_E        : Phoneme := ⟨5,  1, false, false⟩
def PH_O        : Phoneme := ⟨6,  1, false, false⟩
def PH_AI       : Phoneme := ⟨7,  1, false, false⟩
def PH_AU       : Phoneme := ⟨8,  1, false, false⟩
def PH_YA       : Phoneme := ⟨10, 0, false, false⟩
def PH_VA       : Phoneme := ⟨11, 0, false, false⟩
def PH_RA       : Phoneme := ⟨12, 0, false, false⟩
def PH_LA       : Phoneme := ⟨13, 0, false, false⟩

-- Layer 0 Pratyahara range comparators (compiled from mahesvara_sutrani.txt)
@[simp] def inAc  (b : Nat) : Bool := decide (b ≤ 8)
@[simp] def inAk  (b : Nat) : Bool := decide (b ≤ 4)
@[simp] def inIk  (b : Nat) : Bool := decide (1 ≤ b ∧ b ≤ 4)
@[simp] def inEc  (b : Nat) : Bool := decide (5 ≤ b ∧ b ≤ 8)
@[simp] def inEng (b : Nat) : Bool := decide (5 ≤ b ∧ b ≤ 6)

-- Stage 2: Raw Sutra Match Wires (ashtadhyayi/6.1.txt)
@[simp] def raw101 (L R : Phoneme) : Bool :=
  inAk L.base && inAk R.base && decide (L.base = R.base)

@[simp] def raw88 (L R : Phoneme) : Bool :=
  decide (L.base = 0) && inEc R.base

@[simp] def raw87 (L R : Phoneme) : Bool :=
  decide (L.base = 0) && inAc R.base

@[simp] def raw77 (L R : Phoneme) : Bool :=
  inIk L.base && inAc R.base

@[simp] def raw109 (L R : Phoneme) : Bool :=
  inEng L.base && L.padanta && decide (R.base = 0) && decide (R.len = 0)

@[simp] def raw78 (L R : Phoneme) : Bool :=
  inEc L.base && inAc R.base

-- Stage 3: Explicit Apavada Inhibitory Blocking Gates
@[simp] def win101 (L R : Phoneme) : Bool := raw101 L R
@[simp] def win88  (L R : Phoneme) : Bool := raw88 L R
@[simp] def win87  (L R : Phoneme) : Bool := raw87 L R && !win101 L R && !win88 L R
@[simp] def win77  (L R : Phoneme) : Bool := raw77 L R && !win101 L R
@[simp] def win109 (L R : Phoneme) : Bool := raw109 L R
@[simp] def win78  (L R : Phoneme) : Bool := raw78 L R && !win109 L R

@[simp] def b2n (b : Bool) : Nat := if b then 1 else 0

@[simp] def activeCount (L R : Phoneme) : Nat :=
  b2n (win101 L R) + b2n (win88 L R) + b2n (win87 L R) +
  b2n (win77 L R)  + b2n (win109 L R) + b2n (win78 L R)

@[simp] def ruleFired (L R : Phoneme) : Bool :=
  win101 L R || win88 L R || win87 L R || win77 L R || win109 L R || win78 L R

/-- Stage 4: Combinational Rewrite Multiplexer returning the output phoneme list (length 1..3) -/
def evalRewrite (L R : Phoneme) : List Phoneme :=
  if win101 L R then
    [⟨L.base, 1, false, R.padanta⟩]
  else if win88 L R then
    [if R.base = 6 || R.base = 8 then PH_AU else PH_AI]
  else if win87 L R then
    if R.base = 3 then [PH_A_SHORT, PH_RA]
    else if R.base = 4 then [PH_A_SHORT, PH_LA]
    else if R.base = 2 then [PH_O]
    else [PH_E]
  else if win77 L R then
    let y :=
      if L.base = 1 then PH_YA
      else if L.base = 2 then PH_VA
      else if L.base = 3 then PH_RA
      else PH_LA
    [y, R]
  else if win109 L R then
    [⟨L.base, L.len, L.nasal, false⟩, PH_AVAGRAHA]
  else if win78 L R then
    let v := if L.base = 7 || L.base = 8 then PH_A_LONG else PH_A_SHORT
    let s := if L.base = 6 || L.base = 8 then PH_VA else PH_YA
    [v, s, R]
  else
    [L, R]

-- ============================================================================
-- KERNEL-CHECKED THEOREMS (ZERO `sorry`, ZERO CUSTOM AXIOMS)
-- ============================================================================

/-- Theorem 1 (Strict Determinism / Mutual Exclusion):
    For ALL possible phoneme pairs (L, R), at most ONE of the 6 Svara-Sandhi rules can fire. -/
theorem sandhi_mutual_exclusion (L R : Phoneme) : activeCount L R ≤ 1 := by
  cases L with | mk lb ll ln lp =>
  cases R with | mk rb rl rn rp =>
  simp only [activeCount, win101, win88, win87, win77, win109, win78,
    raw101, raw88, raw87, raw77, raw109, raw78, inAc, inAk, inIk, inEc, inEng, b2n]
  by_cases h0 : lb = 0
  · subst h0
    by_cases hr0 : rb = 0 <;> by_cases hr4 : rb ≤ 4 <;> by_cases hr8 : rb ≤ 8 <;>
    simp_all <;> repeat (first | split | omega)
  · by_cases h4 : lb ≤ 4
    · by_cases heq : lb = rb <;> by_cases hr8 : rb ≤ 8 <;>
      simp_all <;> repeat (first | split | omega)
    · by_cases h8 : lb ≤ 8
      · by_cases h6 : lb ≤ 6 <;> by_cases hr0 : rb = 0 <;> by_cases hr8 : rb ≤ 8 <;>
        cases lp <;> by_cases hrl : rl = 0 <;>
        simp_all <;> repeat (first | split | omega)
      · simp_all; repeat (first | split | omega)

/-- Theorem 2 (Complete Vowel-Vowel Coverage):
    For ALL vowel-vowel pairs (L.base ≤ 8 and R.base ≤ 8), EXACTLY ONE rule fires. -/
theorem sandhi_vowel_complete (L R : Phoneme) (hL : L.base ≤ 8) (hR : R.base ≤ 8) :
    activeCount L R = 1 := by
  cases L with | mk lb ll ln lp =>
  cases R with | mk rb rl rn rp =>
  simp only at hL hR
  simp only [activeCount, win101, win88, win87, win77, win109, win78,
    raw101, raw88, raw87, raw77, raw109, raw78, inAc, inAk, inIk, inEc, inEng, b2n]
  by_cases h0 : lb = 0
  · subst h0
    by_cases hr0 : rb = 0 <;> by_cases hr4 : rb ≤ 4 <;>
    simp_all <;> repeat (first | split | omega)
  · by_cases h4 : lb ≤ 4
    · by_cases heq : lb = rb <;>
      simp_all <;> repeat (first | split | omega)
    · by_cases h6 : lb ≤ 6 <;> by_cases hr0 : rb = 0 <;> cases lp <;> by_cases hrl : rl = 0 <;>
      simp_all <;> repeat (first | split | omega)

/-- Theorem 3 (Apavada Blocking Soundness):
    Exception rules strictly suppress their corresponding general (utsarga) rules. -/
theorem sandhi_apavada_blocks (L R : Phoneme) :
    (win101 L R = true → win87 L R = false ∧ win77 L R = false) ∧
    (win88 L R = true → win87 L R = false) ∧
    (win109 L R = true → win78 L R = false) := by
  refine ⟨?_, ?_, ?_⟩
  · intro h; constructor <;> simp only [win87, win77, h, Bool.not_true, Bool.and_false, Bool.false_and]
  · intro h; simp only [win87, h, Bool.not_true, Bool.and_false]
  · intro h; simp only [win78, h, Bool.not_true, Bool.and_false]

/-- Helper: No rule fires if either phoneme is a consonant or avagraha (base ≥ 9). -/
theorem no_rule_if_nonvowel_left (L R : Phoneme) (h : L.base ≥ 9) :
    ruleFired L R = false := by
  cases L with | mk lb ll ln lp =>
  cases R with | mk rb rl rn rp =>
  simp only at h
  simp [ruleFired, win101, win88, win87, win77, win109, win78,
        raw101, raw88, raw87, raw77, raw109, raw78, inAc, inAk, inIk, inEc, inEng]
  omega

theorem no_rule_if_nonvowel_right (L R : Phoneme) (h : R.base ≥ 9) :
    ruleFired L R = false := by
  cases L with | mk lb ll ln lp =>
  cases R with | mk rb rl rn rp =>
  simp only at h
  simp [ruleFired, win101, win88, win87, win77, win109, win78,
        raw101, raw88, raw87, raw77, raw109, raw78, inAc, inAk, inIk, inEc, inEng]
  omega

/-- Adjacent pairs in an output list have no further Sandhi triggers. -/
def noAdjacentTriggers : List Phoneme → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => ruleFired a b = false ∧ noAdjacentTriggers (b :: rest)

/-- Theorem 4 (1-Cycle Fixed-Point Termination):
    Whenever any Svara-Sandhi rule fires, the rewritten output contains ZERO
    adjacent vowel-vowel triggers — guaranteeing convergence in exactly 1 clock cycle. -/
theorem sandhi_one_cycle_termination (L R : Phoneme) (hf : ruleFired L R = true) :
    noAdjacentTriggers (evalRewrite L R) := by
  unfold evalRewrite
  by_cases h101 : win101 L R = true
  · simp only [h101, ↓reduceIte, noAdjacentTriggers]
  · by_cases h88 : win88 L R = true
    · simp only [h101, h88, Bool.false_eq_true, ↓reduceIte, noAdjacentTriggers]
    · by_cases h87 : win87 L R = true
      · simp only [h101, h88, h87, Bool.false_eq_true, ↓reduceIte]
        split
        · exact ⟨no_rule_if_nonvowel_right _ PH_RA (by decide), trivial⟩
        · split
          · exact ⟨no_rule_if_nonvowel_right _ PH_LA (by decide), trivial⟩
          · split <;> trivial
      · by_cases h77 : win77 L R = true
        · simp only [h101, h88, h87, h77, Bool.false_eq_true, ↓reduceIte]
          have hy : (if L.base = 1 then PH_YA else if L.base = 2 then PH_VA
                     else if L.base = 3 then PH_RA else PH_LA).base ≥ 9 := by
            split
            · decide
            · split
              · decide
              · split <;> decide
          exact ⟨no_rule_if_nonvowel_left _ R hy, trivial⟩
        · by_cases h109 : win109 L R = true
          · simp only [h101, h88, h87, h77, h109, Bool.false_eq_true, ↓reduceIte]
            exact ⟨no_rule_if_nonvowel_right _ PH_AVAGRAHA (by decide), trivial⟩
          · by_cases h78 : win78 L R = true
            · simp only [h101, h88, h87, h77, h109, h78, Bool.false_eq_true, ↓reduceIte]
              have hs : (if L.base = 6 || L.base = 8 then PH_VA else PH_YA).base ≥ 9 := by
                split <;> decide
              exact ⟨no_rule_if_nonvowel_right _ _ hs,
                     no_rule_if_nonvowel_left _ R hs, trivial⟩
            · simp only [ruleFired, Bool.or_eq_true] at hf
              rcases hf with (((((h | h) | h) | h) | h) | h) <;> contradiction

end Panini.SandhiCore
