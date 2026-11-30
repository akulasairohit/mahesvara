/-
  Formal Kernel-Checked Proofs for Stage 2: Panini Tripadi (8.2-8.4) Hal-Sandhi Pipeline.
  Enforces 8.2.1 (Purvatrasiddham) as a strictly ordered 4-stage acyclic pipeline:
    8.2.39 (jhalam jaso 'nte) -> 8.4.40 (stoh scuna scuh)
      -> 8.4.41 (stuna stuh) -> 8.4.55 (khari ca).
-/

namespace Panini.TripadiCore

/-- 8.2.39 jhalam jaso 'nte: padanta jhal stops -> jas (26=ग, 24=ज, 27=ड, 28=द, 25=ब). -/
def stage8239 (lPad : Bool) (lb : Nat) : Nat :=
  if !lPad then lb
  else match lb with
  | 37 | 29 | 26 | 21 => 26
  | 34 | 31 | 24 | 19 => 24
  | 35 | 32 | 27 | 22 => 27
  | 36 | 33 | 28 | 23 => 28
  | 38 | 30 | 25 | 20 => 25
  | x => x

/-- Palatal trigger set for 8.4.40 (श, च, छ, ज, झ, ञ). -/
def isPalatal (b : Nat) : Bool :=
  b == 39 || b == 34 || b == 31 || b == 24 || b == 19 || b == 14

/-- 8.4.40 stoh scuna scuh: dental -> palatal before palatal. -/
def stage8440 (lb rb : Nat) : Nat :=
  if !isPalatal rb then lb
  else match lb with
  | 41 => 39
  | 36 => 34
  | 33 => 31
  | 28 => 24
  | 23 => 19
  | 18 => 14
  | x => x

/-- Retroflex trigger set for 8.4.41 (ष, ट, ठ, ड, ढ, ण). -/
def isRetroflex (b : Nat) : Bool :=
  b == 40 || b == 35 || b == 32 || b == 27 || b == 22 || b == 17

/-- 8.4.41 stuna stuh: dental -> retroflex before retroflex. -/
def stage8441 (lb rb : Nat) : Nat :=
  if !isRetroflex rb then lb
  else match lb with
  | 41 => 40
  | 36 => 35
  | 33 => 32
  | 28 => 27
  | 23 => 22
  | 18 => 17
  | x => x

/-- 8.4.55 khari ca: jhal stop before khar [29..41] -> unvoiced unaspirated car. -/
def stage8455 (lb rb : Nat) : Nat :=
  if !(29 ≤ rb && rb ≤ 41) then lb
  else match lb with
  | 37 | 29 | 26 | 21 => 37
  | 34 | 31 | 24 | 19 => 34
  | 35 | 32 | 27 | 22 => 35
  | 36 | 33 | 28 | 23 => 36
  | 38 | 30 | 25 | 20 => 38
  | x => x

/-- Full 4-stage acyclic Tripadi pipeline (strictly ordered per 8.2.1). -/
def tripadiPipeline (lPad : Bool) (lb rb : Nat) : Nat :=
  let b1 := stage8239 lPad lb
  let b2 := stage8440 b1 rb
  let b3 := stage8441 b2 rb
  stage8455 b3 rb

-- ============================================================================
-- KERNEL-CHECKED THEOREMS (ZERO `sorry`, ZERO CUSTOM AXIOMS)
-- ============================================================================

/-- Theorem 9 (Stage Idempotence — 8.2.39): applying 8.2.39 twice equals applying it once. -/
theorem stage8239_idempotent (lPad : Bool) (lb : Nat) :
    stage8239 lPad (stage8239 lPad lb) = stage8239 lPad lb := by
  by_cases hlt : lb < 42
  · revert lPad lb; decide
  · have hx : stage8239 lPad lb = lb := by
      cases lPad
      · rfl
      · unfold stage8239; simp only [Bool.not_true, Bool.false_eq_true, ↓reduceIte]
        split <;> omega
    rw [hx, hx]

/-- Theorem 10 (Stage Idempotence — 8.4.40): applying 8.4.40 twice equals applying it once. -/
theorem stage8440_idempotent (lb rb : Nat) :
    stage8440 (stage8440 lb rb) rb = stage8440 lb rb := by
  cases h : isPalatal rb
  · simp [stage8440, h]
  · by_cases hlt : lb < 42
    · have hmap : ∀ x < 42, (match (match x with | 41 => 39 | 36 => 34 | 33 => 31 | 28 => 24 | 23 => 19 | 18 => 14 | y => y) with
          | 41 => 39 | 36 => 34 | 33 => 31 | 28 => 24 | 23 => 19 | 18 => 14 | y => y) =
          (match x with | 41 => 39 | 36 => 34 | 33 => 31 | 28 => 24 | 23 => 19 | 18 => 14 | y => y) := by decide
      simpa [stage8440, h] using hmap lb hlt
    · have hx : stage8440 lb rb = lb := by
        unfold stage8440; simp only [h, Bool.not_true, Bool.false_eq_true, ↓reduceIte]
        split <;> omega
      rw [hx, hx]

/-- Theorem 11 (Stage Idempotence — 8.4.41): applying 8.4.41 twice equals applying it once. -/
theorem stage8441_idempotent (lb rb : Nat) :
    stage8441 (stage8441 lb rb) rb = stage8441 lb rb := by
  cases h : isRetroflex rb
  · simp [stage8441, h]
  · by_cases hlt : lb < 42
    · have hmap : ∀ x < 42, (match (match x with | 41 => 40 | 36 => 35 | 33 => 32 | 28 => 27 | 23 => 22 | 18 => 17 | y => y) with
          | 41 => 40 | 36 => 35 | 33 => 32 | 28 => 27 | 23 => 22 | 18 => 17 | y => y) =
          (match x with | 41 => 40 | 36 => 35 | 33 => 32 | 28 => 27 | 23 => 22 | 18 => 17 | y => y) := by decide
      simpa [stage8441, h] using hmap lb hlt
    · have hx : stage8441 lb rb = lb := by
        unfold stage8441; simp only [h, Bool.not_true, Bool.false_eq_true, ↓reduceIte]
        split <;> omega
      rw [hx, hx]

/-- Theorem 12 (Stage Idempotence — 8.4.55): applying 8.4.55 twice equals applying it once. -/
theorem stage8455_idempotent (lb rb : Nat) :
    stage8455 (stage8455 lb rb) rb = stage8455 lb rb := by
  by_cases h : (29 ≤ rb && rb ≤ 41) = true
  · by_cases hlt : lb < 42
    · have hmap : ∀ x < 42, stage8455 (stage8455 x 29) 29 = stage8455 x 29 := by decide
      simpa [stage8455, h] using hmap lb hlt
    · have hx : stage8455 lb rb = lb := by
        unfold stage8455; simp only [h, Bool.not_true, Bool.false_eq_true, ↓reduceIte]
        split <;> omega
      rw [hx, hx]
  · simp [stage8455, h]

/-- Theorem 13 (Palatal & Retroflex Triggers Are Mutually Disjoint):
    8.4.40 and 8.4.41 can NEVER both be triggered by the same right phoneme. -/
theorem scutva_stutva_disjoint (rb : Nat) :
    ¬(isPalatal rb = true ∧ isRetroflex rb = true) := by
  unfold isPalatal isRetroflex
  intro ⟨h1, h2⟩
  simp only [Bool.or_eq_true, beq_iff_eq] at h1 h2
  rcases h1 with (((((rfl | rfl) | rfl) | rfl) | rfl) | rfl) <;>
  rcases h2 with (((((h | h) | h) | h) | h) | h) <;>
  omega

/-- Theorem 14 (Exact Classical Hal-Sandhi Derivations):
    Kernel-verified end-to-end execution of the 4-stage Tripadi pipeline. -/
theorem tripadi_classical_derivations :
    -- वाक् + ईशः (क 37, ई 1) -> ग (26) via 8.2.39
    tripadiPipeline true 37 1 = 26 ∧
    -- जगत् + ईशः (त 36, ई 1) -> द (28) via 8.2.39
    tripadiPipeline true 36 1 = 28 ∧
    -- सत् + चित् (त 36, च 34) -> च (34) via 8.2.39 -> 8.4.40 -> 8.4.55
    tripadiPipeline true 36 34 = 34 ∧
    -- तत् + टीका (त 36, ट 35) -> ट (35) via 8.2.39 -> 8.4.41 -> 8.4.55
    tripadiPipeline true 36 35 = 35 ∧
    -- उद् + पन्नः (द 28, प 38) -> त (36) via 8.4.55
    tripadiPipeline true 28 38 = 36 := by
  decide

end Panini.TripadiCore
