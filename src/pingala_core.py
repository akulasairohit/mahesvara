"""
Pingala Prosody Co-Processor & Combinatorial Compression Core.

Grounded directly in:
  - `pingala/1.txt` (8 3-bit ganas + Guru/Laghu weight rules)
  - `pingala/8.txt` (Prastara, Nasta, Uddista, Sankhya, Meru Prastara)
  - `src/mahesvara_isa.py` (Layer 0 10-bit Mahesvara Phoneme Bus)

Provides:
  1. Pure-Boolean Guru/Laghu syllable weight scanner on the 10-bit Layer 0 bus.
  2. 3-bit Gana slicer (1.1-1.8).
  3. Bijective Nasta / Uddista codec (8.24-8.27) & Sankhya fast 2^n (8.28-8.31).
  4. Meru Prastara (8.34) enumerative compression (rank / unrank).
  5. Lossless Layer 0 6-bit Sanskrit verse bit-packer (benchmarked vs UTF-8 & zlib).
  6. Synthesizable Verilog-2001 generator (`hw/pingala_prosody_core.v`).
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from boolean_gates import BooleanCircuit, GateCounter
from mahesvara_isa import (
    BASE_ANUSVARA,
    BASE_AVAGRAHA,
    BASE_JIHVAMULIYA,
    BASE_NULL,
    BASE_UPADHMANIYA,
    BASE_VEDIC_LLA,
    BASE_VISARGA,
    HALANT,
    INDEPENDENT_VOWELS,
    LEN_LONG,
    LEN_PLUTA,
    LEN_SHORT,
    MahesvaraISA,
)

# Pingala 1.1-1.8: 3-bit Gana lookup table (MSB..LSB = syl0, syl1, syl2; 1=Guru, 0=Laghu)
GANA_MAP: Dict[Tuple[int, int, int], str] = {
    (1, 1, 1): "m",   # 1.1 धीश्रीस्त्री म् (GGG)
    (0, 1, 1): "y",   # 1.2 वरा सा य् (LGG)
    (1, 0, 1): "r",   # 1.3 का गुहा र् (GLG)
    (0, 0, 1): "s",   # 1.4 वसुधा स् (LLG)
    (1, 1, 0): "t",   # 1.5 सा ते क्व त् (GGL)
    (0, 1, 0): "j",   # 1.6 कदा स ज् (LGL)
    (1, 0, 0): "bh",  # 1.7 किं वद भ् (GLL)
    (0, 0, 0): "n",   # 1.8 न हस न् (LLL)
}


def load_pingala_sutras(root: Path | None = None) -> Dict[str, str]:
    if root is None:
        root = Path(__file__).resolve().parent.parent
    c1 = (root / "pingala" / "1.txt").read_text(encoding="utf-8").splitlines()
    c8 = (root / "pingala" / "8.txt").read_text(encoding="utf-8").splitlines()
    return {
        "1.1": c1[0].strip(),
        "1.8": c1[7].strip(),
        "8.24": c8[23].strip(),
        "8.25": c8[24].strip(),
        "8.26": c8[25].strip(),
        "8.27": c8[26].strip(),
        "8.28": c8[27].strip(),
        "8.34": c8[33].strip(),
    }


# ============================================================
# 1. PINGALA CHAPTER 8 COMBINATORIAL ALGORITHMS
# ============================================================

def nasta(index_1based: int, n: int) -> List[int]:
    """Pingala 8.24-8.25 (Nasta): 1-based Prastara index -> n-bit L/G list (0=L, 1=G)."""
    assert 1 <= index_1based <= (1 << n), f"Index {index_1based} out of range 1..{1 << n}"
    bits: List[int] = []
    k = index_1based
    for _ in range(n):
        if k % 2 == 0:
            bits.append(0)  # 8.24 लर्धे (even -> halve, emit Laghu)
            k //= 2
        else:
            bits.append(1)  # 8.25 सैके ग् (odd -> add 1, halve, emit Guru)
            k = (k + 1) // 2
    return bits


def uddista(bits: List[int]) -> int:
    """Pingala 8.26-8.27 (Uddista): n-bit L/G list -> 1-based Prastara index."""
    val = 1
    for b in reversed(bits):
        val = (val << 1) - (1 if b == 1 else 0)
    return val


def sankhya(n: int) -> int:
    """Pingala 8.28-8.31 (Sankhya): fast binary exponentiation computing 2^n."""
    if n == 0:
        return 1
    ops: List[str] = []
    cur = n
    while cur > 0:
        if cur % 2 == 0:
            ops.append("2")  # 8.28 द्विरर्धे
            cur //= 2
        else:
            ops.append("0")  # 8.29 रूपे शून्यम्
            cur -= 1
    acc = 1
    for op in reversed(ops):
        if op == "0":
            acc *= 2         # 8.30 द्विः शून्ये
        else:
            acc *= acc       # 8.31 तावदर्धे तद्गिणितम्
    return acc


def build_meru_prastara(max_n: int) -> List[List[int]]:
    """Pingala 8.34 (परे पूर्णम्): Pascal's Triangle C(n, k)."""
    tri = [[1]]
    for r in range(1, max_n + 1):
        prev = tri[-1]
        row = [1] + [prev[c - 1] + prev[c] for c in range(1, r)] + [1]
        tri.append(row)
    return tri


def meru_rank(bits: List[int], tri: List[List[int]] | None = None) -> Tuple[int, int, int]:
    """
    Enumerative source coding via Meru Prastara.
    Returns (rank, n, k) where 0 <= rank < C(n, k).
    """
    n = len(bits)
    k = sum(bits)
    if tri is None:
        tri = build_meru_prastara(n)
    rank = 0
    rem_k = k
    for i, b in enumerate(bits):
        rem_n = n - 1 - i
        if b == 1:
            if rem_k <= rem_n:
                rank += tri[rem_n][rem_k]
            rem_k -= 1
    return rank, n, k


def meru_unrank(rank: int, n: int, k: int, tri: List[List[int]] | None = None) -> List[int]:
    """Exact inverse of meru_rank: recovers the exact n-bit sequence with k ones."""
    if tri is None:
        tri = build_meru_prastara(n)
    assert 0 <= rank < tri[n][k], f"Rank {rank} out of range for C({n},{k})={tri[n][k]}"
    bits: List[int] = []
    rem_k = k
    r = rank
    for i in range(n):
        rem_n = n - 1 - i
        if rem_k == 0:
            bits.append(0)
        elif rem_k > rem_n:
            bits.append(1)
            rem_k -= 1
        else:
            cnt_if_zero = tri[rem_n][rem_k]
            if r >= cnt_if_zero:
                bits.append(1)
                r -= cnt_if_zero
                rem_k -= 1
            else:
                bits.append(0)
    return bits


# ============================================================
# 2. PURE-BOOLEAN SYLLABLE WEIGHT SCANNER (ON LAYER 0 BUS)
# ============================================================

@dataclass(frozen=True)
class ProsodyScanResult:
    bits: List[int]
    ganas: List[str]
    remainder: List[int]
    gate_counts: GateCounter | None = None


class PingalaProsodyCore:
    """Pure Boolean prosody co-processor reading directly from the 10-bit Mahesvara bus."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        self.pr = self.isa.standard_pratyaharas()
        self.AC_END = self.pr["ac"].end       # 8
        self.HAL_START = self.pr["hal"].start # 9
        self.HAL_END = self.pr["hal"].end     # 42

    def eval_window(
        self, p0: int, p1: int, p2: int, track_gates: bool = False
    ) -> Tuple[int, int, GateCounter | None]:
        """
        Pure-Boolean combinational evaluator on 3 consecutive 10-bit Mahesvara words.
        Returns (is_vowel, is_guru, gate_counts).
        """
        c = BooleanCircuit(track_gates=track_gates)
        w0 = c.int_to_bits(p0, 10)
        w1 = c.int_to_bits(p1, 10)
        w2 = c.int_to_bits(p2, 10)

        b0, len0 = w0[0:6], w0[6:8]
        b1 = w1[0:6]
        b2 = w2[0:6]

        # Layer 0 Pratyahara comparators
        p0_is_vowel = c.LE_CONST(b0, self.AC_END)
        p0_is_diphthong = c.IN_RANGE(b0, 5, 8)
        p0_len_long = c.OR(c.EQ_CONST(len0, LEN_LONG), c.EQ_CONST(len0, LEN_PLUTA))
        p0_long = c.OR(p0_len_long, p0_is_diphthong)

        p1_is_anu_vis = c.OR(c.EQ_CONST(b1, BASE_ANUSVARA), c.EQ_CONST(b1, BASE_VISARGA))
        p1_is_hal = c.OR(c.IN_RANGE(b1, self.HAL_START, self.HAL_END), c.EQ_CONST(b1, BASE_VEDIC_LLA))
        p2_is_hal = c.OR(c.IN_RANGE(b2, self.HAL_START, self.HAL_END), c.EQ_CONST(b2, BASE_VEDIC_LLA))
        p2_is_null = c.EQ_CONST(b2, BASE_NULL)

        # Conjunct (hal + hal) or final halant consonant at pada boundary (hal + NULL)
        p1_closes_syllable = c.AND(p1_is_hal, c.OR(p2_is_hal, p2_is_null))

        is_guru = c.AND(p0_is_vowel, c.OR_ALL([p0_long, p1_is_anu_vis, p1_closes_syllable]))
        return p0_is_vowel, is_guru, (c.counts if track_gates else None)

    def scan_devanagari(self, verse_text: str) -> ProsodyScanResult:
        """
        Scan a Devanagari verse on the Layer 0 bus, resetting conjunct lookahead at
        pada/half-verse boundaries (newlines, dandas ।/॥).
        """
        # Split into padas / half-verses on dandas or newlines
        raw_segments = (
            verse_text.replace("॥", "\n")
            .replace("।", "\n")
            .splitlines()
        )
        null_word = MahesvaraISA.pack(BASE_NULL)
        all_bits: List[int] = []

        for seg in raw_segments:
            # Strip spaces, digits, punctuation inside a segment
            cleaned = "".join(
                ch for ch in seg
                if not ch.isspace() and ch not in "०१२३४५६७८९0123456789.,;:-"
            )
            if not cleaned:
                continue
            words = self.isa.encode_devanagari(cleaned)
            padded = words + [null_word, null_word]
            for i in range(len(words)):
                is_v, is_g, _ = self.eval_window(padded[i], padded[i + 1], padded[i + 2])
                if is_v:
                    all_bits.append(is_g)

        ganas: List[str] = []
        idx = 0
        while idx + 3 <= len(all_bits):
            triplet = (all_bits[idx], all_bits[idx + 1], all_bits[idx + 2])
            ganas.append(GANA_MAP[triplet])
            idx += 3
        rem = all_bits[idx:]
        return ProsodyScanResult(bits=all_bits, ganas=ganas, remainder=rem)

    def emit_verilog(self) -> str:
        """Emit synthesizable pure Verilog-2001 RTL for the Pingala Prosody Core."""
        return f"""// ============================================================================
// Pingala Pure-Boolean Prosody Co-Processor (Synthesizable Verilog-2001)
// Reads directly from the Layer 0 10-bit Mahesvara Phoneme Bus
// Grounded in pingala/1.txt (1.1-1.14) and mahesvara_sutrani.txt
// ============================================================================
`timescale 1ns/1ps

module pingala_prosody_core (
    input  wire [9:0] p0,        // Current 10-bit Mahesvara phoneme
    input  wire [9:0] p1,        // Lookahead +1 phoneme
    input  wire [9:0] p2,        // Lookahead +2 phoneme
    output wire       is_vowel,  // 1 if p0 is a syllable nucleus (ac)
    output wire       is_guru    // 1 = Guru (Heavy), 0 = Laghu (Light)
);
    wire [5:0] b0   = p0[5:0];
    wire [1:0] len0 = p0[7:6];
    wire [5:0] b1   = p1[5:0];
    wire [5:0] b2   = p2[5:0];

    // Layer 0 Pratyahara range comparators
    wire p0_is_ac        = (b0 <= 6'd{self.AC_END});
    wire p0_is_diphthong = (b0 >= 6'd5) && (b0 <= 6'd8);
    wire p0_long         = (len0 == 2'd1) || (len0 == 2'd2) || p0_is_diphthong;

    wire p1_is_anu_vis   = (b1 == 6'd{BASE_ANUSVARA}) || (b1 == 6'd{BASE_VISARGA});
    wire p1_is_hal       = ((b1 >= 6'd{self.HAL_START}) && (b1 <= 6'd{self.HAL_END})) || (b1 == 6'd{BASE_VEDIC_LLA});
    wire p2_is_hal       = ((b2 >= 6'd{self.HAL_START}) && (b2 <= 6'd{self.HAL_END})) || (b2 == 6'd{BASE_VEDIC_LLA});
    wire p2_is_null      = (b2 == 6'd{BASE_NULL});

    // Guru if long vowel, followed by anusvara/visarga, or closed by conjunct/final hal
    assign is_vowel = p0_is_ac;
    assign is_guru  = p0_is_ac && (p0_long || p1_is_anu_vis || (p1_is_hal && (p2_is_hal || p2_is_null)));
endmodule
"""


# ============================================================
# 3. LOSSLESS LAYER 0 6-BIT SANSKRIT VERSE BIT-PACKER
# ============================================================

class Layer0VerseCompressor:
    """
    100% lossless Sanskrit text compressor using a 6-bit Layer 0 Mahesvara alphabet.
    All 42 unique Mahesvara phonemes + 4 long simple vowels + 6 punctuation/markers = 52 symbols
    (fits in 6 bits: 0..63), yielding ~70-75% lossless reduction over 24-bit UTF-8 Devanagari
    even on a single short verse.
    """

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        # Compact 6-bit symbol table (52 symbols total <= 64)
        self.sym_to_id: Dict[Tuple[int, int], int] = {}
        self.id_to_sym: Dict[int, Tuple[int, int]] = {}

        # 0..41: all unique Mahesvara base phonemes (short/default)
        next_id = 0
        for base_idx in sorted(set(self.isa.char_to_base.values())):
            if base_idx <= 42:
                self.sym_to_id[(base_idx, LEN_SHORT)] = next_id
                self.id_to_sym[next_id] = (base_idx, LEN_SHORT)
                next_id += 1
        # Long simple vowels (आ, ई, ऊ, ॠ)
        for v_base in (0, 1, 2, 3):
            self.sym_to_id[(v_base, LEN_LONG)] = next_id
            self.id_to_sym[next_id] = (v_base, LEN_LONG)
            next_id += 1
        # Special markers (anusvara, visarga, avagraha, jihvamuliya, upadhmaniya, vedic lla,
        # space, danda, double-danda, newline, candrabindu, pluta, explicit vowel break,
        # Vedic svara/kampa accents [59..62], and self-framing EOF_PAD [63])
        self.SPECIAL_SPACE = 100
        self.SPECIAL_DANDA = 101
        self.SPECIAL_DDANDA = 102
        self.SPECIAL_NEWLINE = 103
        self.SPECIAL_CANDRA = 104
        self.SPECIAL_PLUTA = 105
        self.SPECIAL_VBREAK = 106
        self.SPECIAL_ANUDATTA = 107  # U+0952 '॒' (slot 59)
        self.SPECIAL_SVARITA = 108   # U+0951 '॑' (slot 60)
        self.SPECIAL_KAMPA1 = 109    # U+0967 '१' (slot 61)
        self.SPECIAL_KAMPA3 = 110    # U+0969 '३' (slot 62)
        self.SPECIAL_EOF_PAD = 111   # Self-framing 6'b111111 terminator (slot 63)
        for sp in (
            BASE_ANUSVARA,
            BASE_VISARGA,
            BASE_AVAGRAHA,
            BASE_JIHVAMULIYA,
            BASE_UPADHMANIYA,
            BASE_VEDIC_LLA,
            self.SPECIAL_SPACE,
            self.SPECIAL_DANDA,
            self.SPECIAL_DDANDA,
            self.SPECIAL_NEWLINE,
            self.SPECIAL_CANDRA,
            self.SPECIAL_PLUTA,
            self.SPECIAL_VBREAK,
            self.SPECIAL_ANUDATTA,
            self.SPECIAL_SVARITA,
            self.SPECIAL_KAMPA1,
            self.SPECIAL_KAMPA3,
            self.SPECIAL_EOF_PAD,
        ):
            self.sym_to_id[(sp, 0)] = next_id
            self.id_to_sym[next_id] = (sp, 0)
            next_id += 1

        assert next_id == 64, f"Expected full 64-symbol 6-bit table (0..63), got {next_id}"
        assert self.sym_to_id[(self.SPECIAL_EOF_PAD, 0)] == 63
        self.EOF_PAD_ID = 63
        self.alphabet_size = next_id

    def compress(self, text: str) -> Tuple[bytes, int]:
        """Losslessly compress a Devanagari verse into packed 6-bit bytes. Returns (bytes, sym_count)."""
        ids: List[int] = []
        buf: List[str] = []

        def flush_buf() -> None:
            if not buf:
                return
            words = self.isa.encode_devanagari("".join(buf))
            for w in words:
                b, l, n, _ = MahesvaraISA.unpack(w)
                key_len = LEN_LONG if (b <= 3 and l in (LEN_LONG, LEN_PLUTA)) else LEN_SHORT
                ids.append(self.sym_to_id[(b, key_len)])
                if l == LEN_PLUTA:
                    ids.append(self.sym_to_id[(self.SPECIAL_PLUTA, 0)])
                if n:
                    ids.append(self.sym_to_id[(self.SPECIAL_CANDRA, 0)])
            buf.clear()

        for idx_ch, ch in enumerate(text):
            if ch == " ":
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_SPACE, 0)])
            elif ch == "।":
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_DANDA, 0)])
            elif ch == "॥":
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_DDANDA, 0)])
            elif ch == "\n":
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_NEWLINE, 0)])
            elif ch == "\u0952":  # Vedic Anudatta '॒'
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_ANUDATTA, 0)])
            elif ch == "\u0951":  # Vedic Svarita '॑'
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_SVARITA, 0)])
            elif ch == "१":       # Vedic Hrasva Kampa U+0967
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_KAMPA1, 0)])
            elif ch == "३":       # Vedic Dirgha Kampa U+0969
                flush_buf()
                ids.append(self.sym_to_id[(self.SPECIAL_KAMPA3, 0)])
            elif ch == "ँ" and not buf:  # Candrabindu after pluta/kampa marker (e.g. विंदती३ँ)
                ids.append(self.sym_to_id[(self.SPECIAL_CANDRA, 0)])
            else:
                # Preserve explicit halant before independent vowel (e.g., र्ऋ vs रृ)
                if ch in INDEPENDENT_VOWELS and buf and buf[-1] == HALANT:
                    flush_buf()
                    ids.append(self.sym_to_id[(self.SPECIAL_VBREAK, 0)])
                buf.append(ch)
        flush_buf()

        # O(N) streaming big-endian 6-bit packer (4 symbols -> 3 bytes)
        # Uses zero-byte-overhead self-framing via EOF_PAD = 63 (6'b111111) in rem == 3!
        n = len(ids)
        out = bytearray((n * 6 + 7) // 8)
        o = 0
        i = 0
        limit = n - (n % 4)
        while i < limit:
            v = ((ids[i] & 0x3F) << 18) | ((ids[i + 1] & 0x3F) << 12) | ((ids[i + 2] & 0x3F) << 6) | (ids[i + 3] & 0x3F)
            out[o] = (v >> 16) & 0xFF
            out[o + 1] = (v >> 8) & 0xFF
            out[o + 2] = v & 0xFF
            i += 4
            o += 3
        rem = n - limit
        if rem == 1:
            out[o] = ((ids[i] & 0x3F) << 2) | 0x03
        elif rem == 2:
            v = ((ids[i] & 0x3F) << 10) | ((ids[i + 1] & 0x3F) << 4) | 0x0F
            out[o] = (v >> 8) & 0xFF
            out[o + 1] = v & 0xFF
        elif rem == 3:
            v = ((ids[i] & 0x3F) << 18) | ((ids[i + 1] & 0x3F) << 12) | ((ids[i + 2] & 0x3F) << 6) | self.EOF_PAD_ID
            out[o] = (v >> 16) & 0xFF
            out[o + 1] = (v >> 8) & 0xFF
            out[o + 2] = v & 0xFF
        return bytes(out), n

    def decompress(self, data: bytes, sym_count: int | None = None) -> str:
        """
        Exact O(N) lossless inverse of compress().
        Self-framing: `sym_count` is completely optional (`None` infers exact symbol count
        from byte length mod 3 and trailing `EOF_PAD = 63` with zero byte overhead).
        """
        if sym_count is None:
            n_bytes = len(data)
            if n_bytes == 0:
                sym_count = 0
            elif n_bytes % 3 == 1:
                sym_count = (n_bytes // 3) * 4 + 1
            elif n_bytes % 3 == 2:
                sym_count = (n_bytes // 3) * 4 + 2
            else:
                last_slot = data[-1] & 0x3F
                sym_count = (n_bytes // 3) * 4 - (1 if last_slot == self.EOF_PAD_ID else 0)

        ids: List[int] = [0] * sym_count
        full_groups = sym_count // 4
        j = 0
        i = 0
        for _ in range(full_groups):
            v = (data[j] << 16) | (data[j + 1] << 8) | data[j + 2]
            ids[i] = (v >> 18) & 0x3F
            ids[i + 1] = (v >> 12) & 0x3F
            ids[i + 2] = (v >> 6) & 0x3F
            ids[i + 3] = v & 0x3F
            j += 3
            i += 4
        rem = sym_count - i
        if rem == 1:
            ids[i] = (data[j] >> 2) & 0x3F
        elif rem == 2:
            v = (data[j] << 8) | data[j + 1]
            ids[i] = (v >> 10) & 0x3F
            ids[i + 1] = (v >> 4) & 0x3F
        elif rem == 3:
            v = (data[j] << 16) | (data[j + 1] << 8) | data[j + 2]
            ids[i] = (v >> 18) & 0x3F
            ids[i + 1] = (v >> 12) & 0x3F
            ids[i + 2] = (v >> 6) & 0x3F

        out_parts: List[str] = []
        word_buf: List[int] = []

        def flush_words() -> None:
            if not word_buf:
                return
            out_parts.append(self.isa.decode_devanagari(word_buf))
            word_buf.clear()

        for sid in ids:
            b, l = self.id_to_sym[sid]
            if b == self.SPECIAL_EOF_PAD:
                break
            elif b == self.SPECIAL_SPACE:
                flush_words()
                out_parts.append(" ")
            elif b == self.SPECIAL_DANDA:
                flush_words()
                out_parts.append("।")
            elif b == self.SPECIAL_DDANDA:
                flush_words()
                out_parts.append("॥")
            elif b == self.SPECIAL_NEWLINE:
                flush_words()
                out_parts.append("\n")
            elif b == self.SPECIAL_ANUDATTA:
                flush_words()
                out_parts.append("\u0952")
            elif b == self.SPECIAL_SVARITA:
                flush_words()
                out_parts.append("\u0951")
            elif b == self.SPECIAL_KAMPA1:
                flush_words()
                out_parts.append("१")
            elif b == self.SPECIAL_KAMPA3:
                flush_words()
                out_parts.append("३")
            elif b == self.SPECIAL_VBREAK:
                flush_words()
            elif b == self.SPECIAL_PLUTA:
                if word_buf:
                    pb, _, pn, pp = MahesvaraISA.unpack(word_buf[-1])
                    word_buf[-1] = MahesvaraISA.pack(pb, LEN_PLUTA, pn, pp)
            elif b == self.SPECIAL_CANDRA:
                if word_buf:
                    pb, pl, _, pp = MahesvaraISA.unpack(word_buf[-1])
                    word_buf[-1] = MahesvaraISA.pack(pb, pl, 1, pp)
                else:
                    out_parts.append("ँ")
            else:
                eff_len = LEN_LONG if (5 <= b <= 8) else l
                word_buf.append(MahesvaraISA.pack(b, eff_len))
        flush_words()
        return "".join(out_parts)


if __name__ == "__main__":
    core = PingalaProsodyCore()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    hw_dir.mkdir(exist_ok=True)
    v_path = hw_dir / "pingala_prosody_core.v"
    v_path.write_text(core.emit_verilog(), encoding="utf-8")
    print(f"Wrote synthesizable Verilog to {v_path}")
