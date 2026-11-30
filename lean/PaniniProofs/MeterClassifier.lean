/-
  Formal Kernel-Checked Proofs for the Pingala 20-Meter Hardware Classifier ROM.
  Grounded in `pingala/1.txt`, `pingala/6.txt`, and `pingala/7.txt`.

  Proves (with zero `sorry` and zero axioms):
    1. Pairwise Disjointness of all 20 canonical sama-vrtta meters (zero collisions).
    2. Exact 1-bit Hamming distance between Indravajra (6.16) and Upendravajra (6.17),
       explaining Pingala 6.18 (Upajati).
-/

namespace Panini.MeterClassifier

/-- 20 Canonical Sama-Vrtta Meters as (meter_id, pada_length, bitmask). -/
def canonicalMeters : List (Nat × Nat × Nat) := [
  (1,  8,  255),      -- Vidyutmala (6.6)
  (2,  11, 1747),     -- Indravajra (6.16): t-t-j-g-g
  (3,  11, 723),      -- Upendravajra (6.17): j-t-j-g-g
  (4,  11, 1171),     -- Dodhaka (6.19)
  (5,  11, 2003),     -- Salini (6.20)
  (6,  11, 1301),     -- Rathoddhata (6.23)
  (7,  11, 1299),     -- Svagata (6.24)
  (8,  12, 1445),     -- Vamsastha (6.29)
  (9,  12, 3493),     -- Indravamsa (6.30)
  (10, 12, 293),      -- Drutavilambita (6.31)
  (11, 12, 585),      -- Totaka (6.32)
  (12, 12, 1755),     -- Bhujangaprayata (6.38)
  (13, 12, 2925),     -- Sragvini (6.39)
  (14, 14, 13459),    -- Vasantatilaka (7.8)
  (15, 15, 475),      -- Malini (7.14)
  (16, 17, 35133),    -- Prthvi (7.17)
  (17, 17, 122995),   -- Mandakranta (7.19)
  (18, 17, 63633),    -- Sikharini (7.20)
  (19, 19, 469491),   -- Sardulavikridita (7.22)
  (20, 21, 1982939)   -- Sragdhara (7.25)
]

/-- Check that every pair of distinct entries in `canonicalMeters` has distinct (length, bitmask). -/
def allPairwiseDisjoint : Bool :=
  canonicalMeters.all fun (id1, len1, m1) =>
    canonicalMeters.all fun (id2, len2, m2) =>
      (id1 == id2) || (len1 != len2) || (m1 != m2)

/-- Theorem 18 (Strict One-Hot Meter Classification):
    No two distinct canonical Pingala meters ever share the same (length, bitmask). -/
theorem meters_pairwise_disjoint : allPairwiseDisjoint = true := by
  decide

/-- Theorem 19 (Indravajra vs. Upendravajra differ in EXACTLY bit 10 = syllable 0):
    Justifies Pingala 6.18 (Upajati) as a 1-bit relaxation of the first syllable. -/
theorem indravajra_upendravajra_one_bit_diff :
    (1747 ^^^ 723) = (1 <<< 10) := by
  decide

end Panini.MeterClassifier
