/-
  Formal Kernel-Checked Proofs for the Self-Bootstrapping Stem ROM.

  Proves (for ANY stem type `S`, ANY forward verifier `verify : S → Bool`,
  and ANY number of bootstrapping passes `k : Nat`, with zero `sorry` & zero custom axioms):
    - Theorem 42 (Monotonicity): Every verified stem in `L` remains in `bootstrapStep L`.
    - Theorem 43 (Inductive Soundness): If all seed stems satisfy `verify`, then after
      ANY `k` passes, 100% of stems in the ROM satisfy `verify` (zero unverified noise).
    - Theorem 44 (Fixed-Point Stability): Once a pass adds no new stems (`step L = L`),
      further iteration leaves the ROM invariant forever.
-/

namespace Panini.StemBootstrap

/-- One self-bootstrapping pass: keep all existing stems in `L`, and admit only
    candidate stems from `cands` that pass the forward verifier `verify`. -/
def bootstrapStep {S : Type} (verify : S → Bool) (cands : List S) (L : List S) : List S :=
  L ++ cands.filter verify

/-- Iterate bootstrapping for `k` passes. -/
def bootstrapIter {S : Type} (step : List S → List S) : Nat → List S → List S
  | 0, L => L
  | k + 1, L => bootstrapIter step k (step L)

/-- Theorem 42 (Monotonicity of Bootstrapping):
    Every stem already in `L` is preserved by `bootstrapStep`. -/
theorem bootstrap_monotone {S : Type} (verify : S → Bool) (cands L : List S) (s : S)
    (hs : s ∈ L) : s ∈ bootstrapStep verify cands L := by
  unfold bootstrapStep
  exact List.mem_append_left _ hs

/-- Theorem 43 (Inductive Soundness Across ANY Number of Passes):
    If every stem in the initial `seed` passes `verify`, then after `k` passes of
    `bootstrapStep`, EVERY stem in the resulting ROM passes `verify`. -/
theorem bootstrap_step_sound {S : Type} (verify : S → Bool) (cands L : List S)
    (hL : ∀ s ∈ L, verify s = true) :
    ∀ s ∈ bootstrapStep verify cands L, verify s = true := by
  intro s hs
  unfold bootstrapStep at hs
  rw [List.mem_append] at hs
  cases hs with
  | inl h1 => exact hL s h1
  | inr h2 =>
    rw [List.mem_filter] at h2
    exact h2.2

theorem bootstrap_iter_sound {S : Type} (verify : S → Bool) (cands : List S) (k : Nat) :
    ∀ L, (∀ s ∈ L, verify s = true) →
         ∀ s ∈ bootstrapIter (bootstrapStep verify cands) k L, verify s = true := by
  induction k with
  | zero =>
    intro L hL s hs
    exact hL s hs
  | succ k ih =>
    intro L hL s hs
    exact ih (bootstrapStep verify cands L) (bootstrap_step_sound verify cands L hL) s hs

/-- Theorem 44 (Fixed-Point Stability):
    If `step L = L`, then iterating `step` any `k` times yields `L`. -/
theorem bootstrap_fixed_point_stable {S : Type} (step : List S → List S) (L : List S)
    (hfp : step L = L) (k : Nat) :
    bootstrapIter step k L = L := by
  induction k with
  | zero => rfl
  | succ k ih =>
    unfold bootstrapIter
    rw [hfp]
    exact ih

end Panini.StemBootstrap
