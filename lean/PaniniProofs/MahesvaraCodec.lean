/-
  Formal Kernel-Checked Bijection & Self-Framing Proofs for the Māheśvara-10 & Māheśvara-6 Spec.

  Proves (with zero `sorry` and zero custom axioms):
    1. `mahesvara10_bounds`       : 10-bit register packing fits strictly in `0..1023`.
    2. `mahesvara10_unpack_pack`  : `unpack10 (pack10 b l n p) = (b, l, n, p)` for all valid fields.
    3. `mahesvara10_pack_unpack`  : `pack10 (unpack10 w) = w` for all 10-bit words `w < 1024`.
    4. `mahesvara6_bytes_bounds`  : 4-to-3 byte block packing emits valid bytes `< 256`.
    5. `mahesvara6_quad_roundtrip`: `unpack6Quad (pack6Quad a b c d) = (a, b, c, d)` for all 6-bit symbols.
    6. `mahesvara6_bytes_bijective`: `pack6Quad (unpack6Quad (b0, b1, b2)) = (b0, b1, b2)` (`64^4 = 256^3`).
    7. `self_framing_tail_exact`  : Zero-overhead `EOF_PAD = 63` tail framing uniquely recovers
                                    1-, 2-, 3-, and 4-symbol tails from raw bytes alone (without `sym_count`).
-/

namespace Panini.MahesvaraCodec

-- ============================================================================
-- 1. MĀHEŚVARA-10 HARDWARE REGISTER BIJECTION ([9] pad | [8] nasal | [7:6] len | [5:0] base)
-- ============================================================================

def pack10 (base len nasal pad : Nat) : Nat :=
  base + len * 64 + nasal * 256 + pad * 512

def unpack10 (w : Nat) : Nat × Nat × Nat × Nat :=
  (w % 64, (w / 64) % 4, (w / 256) % 2, (w / 512) % 2)

/-- Theorem 43: Every packed Māheśvara-10 phoneme fits strictly in 10 bits (`< 1024`). -/
theorem mahesvara10_bounds (b l n p : Nat)
    (hb : b < 64) (hl : l < 4) (hn : n < 2) (hp : p < 2) :
    pack10 b l n p < 1024 := by
  unfold pack10; omega

/-- Theorem 44: Unpacking a packed Māheśvara-10 phoneme recovers all 4 bitfields identically. -/
theorem mahesvara10_unpack_pack (b l n p : Nat)
    (hb : b < 64) (hl : l < 4) (hn : n < 2) (hp : p < 2) :
    unpack10 (pack10 b l n p) = (b, l, n, p) := by
  unfold unpack10 pack10
  ext <;> simp <;> omega

/-- Theorem 45: Repacking any 10-bit register word `w < 1024` recovers `w` identically. -/
theorem mahesvara10_pack_unpack (w : Nat) (hw : w < 1024) :
    let (b, l, n, p) := unpack10 w
    pack10 b l n p = w := by
  unfold unpack10 pack10
  simp only
  omega

-- ============================================================================
-- 2. MĀHEŚVARA-6 WIRE CODEC: 4 SYMBOLS (4 × 6b = 24b) ↔ 3 BYTES (3 × 8b = 24b)
-- ============================================================================

def pack6Quad (s0 s1 s2 s3 : Nat) : Nat × Nat × Nat :=
  let v := s0 * 262144 + s1 * 4096 + s2 * 64 + s3
  ((v / 65536) % 256, (v / 256) % 256, v % 256)

def unpack6Quad (bytes : Nat × Nat × Nat) : Nat × Nat × Nat × Nat :=
  let (b0, b1, b2) := bytes
  let v := b0 * 65536 + b1 * 256 + b2
  ((v / 262144) % 64, (v / 4096) % 64, (v / 64) % 64, v % 64)

/-- Theorem 46: Every 4-symbol Māheśvara-6 block emits 3 valid octets (`< 256`). -/
theorem mahesvara6_bytes_bounds (s0 s1 s2 s3 : Nat)
    (_h0 : s0 < 64) (_h1 : s1 < 64) (_h2 : s2 < 64) (_h3 : s3 < 64) :
    let (b0, b1, b2) := pack6Quad s0 s1 s2 s3
    b0 < 256 ∧ b1 < 256 ∧ b2 < 256 := by
  unfold pack6Quad; simp only; omega

/-- Theorem 47: `unpack6Quad ∘ pack6Quad = id` across all $64^4 = 16,777,216$ 4-symbol blocks. -/
theorem mahesvara6_quad_roundtrip (s0 s1 s2 s3 : Nat)
    (h0 : s0 < 64) (h1 : s1 < 64) (h2 : s2 < 64) (h3 : s3 < 64) :
    unpack6Quad (pack6Quad s0 s1 s2 s3) = (s0, s1, s2, s3) := by
  unfold unpack6Quad pack6Quad
  simp only
  have hv : s0 * 262144 + s1 * 4096 + s2 * 64 + s3 < 16777216 := by omega
  have hre : ((s0 * 262144 + s1 * 4096 + s2 * 64 + s3) / 65536 % 256) * 65536 +
             ((s0 * 262144 + s1 * 4096 + s2 * 64 + s3) / 256 % 256) * 256 +
             ((s0 * 262144 + s1 * 4096 + s2 * 64 + s3) % 256) =
             s0 * 262144 + s1 * 4096 + s2 * 64 + s3 := by omega
  rw [hre]
  ext <;> simp <;> omega

/-- Theorem 48: `pack6Quad ∘ unpack6Quad = id` across all $256^3 = 16,777,216$ 3-byte triples. -/
theorem mahesvara6_bytes_bijective (b0 b1 b2 : Nat)
    (hb0 : b0 < 256) (hb1 : b1 < 256) (hb2 : b2 < 256) :
    let (s0, s1, s2, s3) := unpack6Quad (b0, b1, b2)
    pack6Quad s0 s1 s2 s3 = (b0, b1, b2) := by
  unfold unpack6Quad pack6Quad
  simp only
  have hre : ((b0 * 65536 + b1 * 256 + b2) / 262144 % 64) * 262144 +
             ((b0 * 65536 + b1 * 256 + b2) / 4096 % 64) * 4096 +
             ((b0 * 65536 + b1 * 256 + b2) / 64 % 64) * 64 +
             ((b0 * 65536 + b1 * 256 + b2) % 64) =
             b0 * 65536 + b1 * 256 + b2 := by omega
  rw [hre]
  ext <;> simp <;> omega

-- ============================================================================
-- 3. ZERO-OVERHEAD SELF-FRAMING VIA `EOF_PAD = 63` (SLOTS 0..62 = PAYLOAD, 63 = EOF)
-- ============================================================================

def EOF_PAD : Nat := 63

/-- Pack a final 1..4 payload symbol tail (`∀ s < 63`) into 1..3 bytes with zero extra byte overhead. -/
def packTail1 (s0 : Nat) : List Nat :=
  [s0 * 4 + 3]

def packTail2 (s0 s1 : Nat) : List Nat :=
  let v := s0 * 1024 + s1 * 16 + 15
  [v / 256, v % 256]

def packTail3 (s0 s1 s2 : Nat) : List Nat :=
  let (b0, b1, b2) := pack6Quad s0 s1 s2 EOF_PAD
  [b0, b1, b2]

def packTail4 (s0 s1 s2 s3 : Nat) : List Nat :=
  let (b0, b1, b2) := pack6Quad s0 s1 s2 s3
  [b0, b1, b2]

/-- Self-framing decoder recovering exact tail symbols solely from the 1..3 tail bytes! -/
def unpackTail (bytes : List Nat) : List Nat :=
  match bytes with
  | [b0] => [b0 / 4]
  | [b0, b1] =>
      let v := b0 * 256 + b1
      [(v / 1024) % 64, (v / 16) % 64]
  | [b0, b1, b2] =>
      let (s0, s1, s2, s3) := unpack6Quad (b0, b1, b2)
      if s3 = EOF_PAD then [s0, s1, s2] else [s0, s1, s2, s3]
  | _ => []

/-- Theorem 49: Self-framing tail decoder recovers all 4 remainder cases (`r = 1, 2, 3, 4`)
    with ZERO external length metadata whenever payload symbols are in `0..62` (incl. Vedic Svara 59..62). -/
theorem self_framing_tail_exact (s0 s1 s2 s3 : Nat)
    (h0 : s0 < 63) (h1 : s1 < 63) (h2 : s2 < 63) (h3 : s3 < 63) :
    unpackTail (packTail1 s0) = [s0] ∧
    unpackTail (packTail2 s0 s1) = [s0, s1] ∧
    unpackTail (packTail3 s0 s1 s2) = [s0, s1, s2] ∧
    unpackTail (packTail4 s0 s1 s2 s3) = [s0, s1, s2, s3] := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · unfold unpackTail packTail1; simp; omega
  · unfold unpackTail packTail2
    simp only
    have hv : (s0 * 1024 + s1 * 16 + 15) / 256 * 256 + (s0 * 1024 + s1 * 16 + 15) % 256 =
              s0 * 1024 + s1 * 16 + 15 := by omega
    rw [hv]; simp; omega
  · unfold unpackTail packTail3
    have hq := mahesvara6_quad_roundtrip s0 s1 s2 EOF_PAD (by omega) (by omega) (by omega) (by decide)
    simp only [hq, ↓reduceIte]
  · unfold unpackTail packTail4
    have hq := mahesvara6_quad_roundtrip s0 s1 s2 s3 (by omega) (by omega) (by omega) (by omega)
    have hne : s3 ≠ EOF_PAD := by unfold EOF_PAD; omega
    simp only [hq, hne, ↓reduceIte]

end Panini.MahesvaraCodec
