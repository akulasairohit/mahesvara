/-
  Formal Kernel-Checked Meta-Theorems for the General Ashtadhyayi Rule Graph.

  Proves (for ANY rule graph, scaling to all 3,983 sutras):
    1. General Apavada Blocking Soundness: if `u` blocks `v`, `u` and `v` can NEVER both win.
    2. Structural Determinism Meta-Theorem: if every pair of co-triggered rules is
       ordered by an Apavada blocking edge, AT MOST ONE rule can EVER win (global uniqueness).
    3. 13-Bit Sutra Address Tripadi Gate Soundness: `(adhyaya = 7 ∧ pada ≠ 0)`
       exactly identifies Adhyaya 8, Padas 2-4 (`8.2.1 purvatrasiddham`).
-/

namespace Panini.RuleGraph

/-- General Boolean Rule Graph Evaluation:
    Given `raw : V → Bool` (raw matcher wires) and `blocks : V → V → Bool`
    (directed APAVADA edges where `blocks u v = true` means exception `u` blocks general `v`),
    rule `v` wins iff `raw v` is true and no raw-active blocker `u` blocks `v`. -/
def ruleWins {V : Type} (nodes : List V) (raw : V → Bool) (blocks : V → V → Bool) (v : V) : Bool :=
  raw v && !(nodes.any fun u => raw u && blocks u v)

/-- Theorem 15 (General Apavada Blocking Soundness for ANY Rule Graph):
    If `u ∈ nodes` and `blocks u v = true` and `raw u = true`, then `ruleWins ... v = false`. -/
theorem apavada_blocks_general {V : Type}
    (nodes : List V) (raw : V → Bool) (blocks : V → V → Bool)
    (u v : V) (hu : u ∈ nodes) (hraw : raw u = true) (hblk : blocks u v = true) :
    ruleWins nodes raw blocks v = false := by
  unfold ruleWins
  have hany : (nodes.any fun x => raw x && blocks x v) = true := by
    rw [List.any_eq_true]
    exact ⟨u, hu, by simp [hraw, hblk]⟩
  simp [hany]

/-- Theorem 16 (Structural Determinism Meta-Theorem for ANY Rule Graph of Any Size):
    If for every distinct pair `u, v ∈ nodes` that can co-trigger (`raw u ∧ raw v`),
    at least one has an Apavada blocking edge to the other (`blocks u v ∨ blocks v u`),
    then ANY two winning rules MUST be identical (at most 1 winner globally). -/
theorem rule_graph_unique_winner {V : Type}
    (nodes : List V) (raw : V → Bool) (blocks : V → V → Bool)
    (hres : ∀ u ∈ nodes, ∀ v ∈ nodes, u ≠ v → raw u = true → raw v = true →
            blocks u v = true ∨ blocks v u = true)
    (u v : V) (hu : u ∈ nodes) (hv : v ∈ nodes)
    (hwu : ruleWins nodes raw blocks u = true)
    (hwv : ruleWins nodes raw blocks v = true) :
    u = v := by
  cases Classical.em (u = v) with
  | inl heq => exact heq
  | inr hne =>
    have hru : raw u = true := by
      unfold ruleWins at hwu
      simp only [Bool.and_eq_true] at hwu
      exact hwu.1
    have hrv : raw v = true := by
      unfold ruleWins at hwv
      simp only [Bool.and_eq_true] at hwv
      exact hwv.1
    rcases hres u hu v hv hne hru hrv with hub | hvb
    · have hfalse := apavada_blocks_general nodes raw blocks u v hu hru hub
      rw [hwv] at hfalse
      contradiction
    · have hfalse := apavada_blocks_general nodes raw blocks v u hv hrv hvb
      rw [hwu] at hfalse
      contradiction

/-- 13-bit Ashtadhyayi Sutra Address: [3b adhyaya (0..7) | 2b pada (0..3) | 8b sutra (1..223)]. -/
def packAddr13 (adh pad sut : Nat) : Nat :=
  (adh - 1) * 1024 + (pad - 1) * 256 + sut

/-- 2-gate hardware Tripadi detector on the 13-bit address. -/
def hwIsTripadi (addr : Nat) : Bool :=
  decide (addr / 1024 = 7 ∧ (addr / 256) % 4 ≠ 0)

/-- Theorem 17 (13-Bit Address Tripadi Gate Exactness):
    For all valid Ashtadhyayi coordinates (1 ≤ adh ≤ 8, 1 ≤ pad ≤ 4, 1 ≤ sut ≤ 255),
    the 2-gate hardware check `hwIsTripadi` is true iff `adh = 8 ∧ pad ≥ 2` (8.2.1). -/
theorem tripadi_addr_gate_exact (adh pad sut : Nat)
    (ha1 : 1 ≤ adh) (ha2 : adh ≤ 8)
    (hp1 : 1 ≤ pad) (hp2 : pad ≤ 4)
    (hs1 : 1 ≤ sut) (hs2 : sut ≤ 255) :
    hwIsTripadi (packAddr13 adh pad sut) = decide (adh = 8 ∧ pad ≥ 2) := by
  unfold hwIsTripadi packAddr13
  by_cases h : adh = 8 ∧ pad ≥ 2
  · have h1 : decide (((adh - 1) * 1024 + (pad - 1) * 256 + sut) / 1024 = 7 ∧
        ((adh - 1) * 1024 + (pad - 1) * 256 + sut) / 256 % 4 ≠ 0) = true := by
      rw [decide_eq_true_iff]; omega
    have h2 : decide (adh = 8 ∧ pad ≥ 2) = true := decide_eq_true h
    rw [h1, h2]
  · have h1 : decide (((adh - 1) * 1024 + (pad - 1) * 256 + sut) / 1024 = 7 ∧
        ((adh - 1) * 1024 + (pad - 1) * 256 + sut) / 256 % 4 ≠ 0) = false := by
      rw [decide_eq_false_iff_not]; omega
    have h2 : decide (adh = 8 ∧ pad ≥ 2) = false := decide_eq_false h
    rw [h1, h2]

end Panini.RuleGraph
