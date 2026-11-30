"""
Pure-Boolean Visarga-Sandhi Core (Adhyaya 6.1.113-114 & 8.2-8.4).

Grounded directly in `mahesvara_sutrani.txt`, `ashtadhyayi/6.1.txt`, `8.2.txt`, `8.3.txt`, `8.4.txt`:
  - 6.1.113 ato ror aplutad aplute:  अः + अ -> ओऽ       (रामः + अयम् -> रामोऽयम्)
  - 6.1.114 hasi ca:                 अः + has -> ओ       (मनः + रथः -> मनोरथः)
  - 8.3.17/19 lopa:                  आः + voiced/ac -> आ (देवाः + आगताः -> देवा आगताः)
  - 8.2.66 rutva:                    non-a/aa ः + voiced/ac -> र् (मुनिः + इति -> मुनिरिति)
  - 8.3.34 + 8.4.40/41 satva:        ः + च/छ -> श्, ः + ट/ठ -> ष्, ः + त/थ -> स्
  - 8.3.15/36 default:               ः stays ः before क/ख/प/फ/श/ष/स/pause
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from boolean_gates import BooleanCircuit, GateCounter
from mahesvara_isa import (
    BASE_AVAGRAHA,
    BASE_NULL,
    BASE_VISARGA,
    LEN_LONG,
    LEN_SHORT,
    MahesvaraISA,
)

VISARGA_RULES: Dict[int, str] = {
    0: "8.3.15:visarga_keep",
    1: "6.1.113:utva_avagraha",
    2: "6.1.114:utva_hasi",
    3: "8.3.19:aa_visarga_lopa",
    4: "8.2.66:rutva",
    5: "8.3.34+8.4.40:satva_palatal",
    6: "8.3.34+8.4.41:satva_retroflex",
    7: "8.3.34:satva_dental",
}


@dataclass(frozen=True)
class VisargaResult:
    rule_id: int
    out_count: int
    out0: int
    out1: int
    out2: int
    win_wires: Tuple[int, int, int, int, int, int, int]
    gate_counts: GateCounter | None = None


class BooleanVisargaCore:
    """Pure Boolean combinational core for Classical Sanskrit Visarga-Sandhi."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()

    @staticmethod
    def _in_set(c: BooleanCircuit, vec: List[int], vals: Tuple[int, ...]) -> int:
        return c.OR_ALL([c.EQ_CONST(vec, v) for v in vals])

    def eval_triple(
        self, prev_vowel: int, visarga_word: int, right_word: int, track_gates: bool = False
    ) -> VisargaResult:
        """
        Evaluate (prev_vowel, visarga, right_word) using strictly 2-input Boolean gates.
        """
        c = BooleanCircuit(track_gates=track_gates)
        P = c.int_to_bits(prev_vowel, 10)
        V = c.int_to_bits(visarga_word, 10)
        R = c.int_to_bits(right_word, 10)

        pb, plen = P[0:6], P[6:8]
        vb = V[0:6]
        rb, rlen = R[0:6], R[6:8]

        is_vis = c.EQ_CONST(vb, BASE_VISARGA)
        p_is_vowel = c.LE_CONST(pb, 8)
        p_is_a_short = c.AND(c.EQ_CONST(pb, 0), c.EQ_CONST(plen, LEN_SHORT))
        p_is_a_long = c.AND(c.EQ_CONST(pb, 0), c.EQ_CONST(plen, LEN_LONG))
        p_is_other_v = c.AND(p_is_vowel, c.NOT(c.EQ_CONST(pb, 0)))

        # Mahesvara Pratyahara ranges for right phoneme:
        # ac = [0..8], has (voiced consonants) = [9..28]
        r_is_a_short = c.AND(c.EQ_CONST(rb, 0), c.EQ_CONST(rlen, LEN_SHORT))
        r_in_ac = c.LE_CONST(rb, 8)
        r_in_has = c.IN_RANGE(rb, 9, 28)
        r_voiced_or_v = c.OR(r_in_ac, r_in_has)

        r_pal_unv = self._in_set(c, rb, (34, 31))  # च(34), छ(31)
        r_ret_unv = self._in_set(c, rb, (35, 32))  # ट(35), ठ(32)
        r_den_unv = self._in_set(c, rb, (36, 33))  # त(36), थ(33)

        # Strictly mutually exclusive winning wires (one-hot)
        w1 = c.AND_ALL([is_vis, p_is_a_short, r_is_a_short])            # 6.1.113: अः + अ -> ओऽ
        w2 = c.AND_ALL([is_vis, p_is_a_short, r_in_has])                # 6.1.114: अः + has -> ओ + R
        w3 = c.AND_ALL([is_vis, p_is_a_long, r_voiced_or_v])            # 8.3.19:  आः + voiced/ac -> आ + R
        w4 = c.AND_ALL([is_vis, p_is_other_v, r_voiced_or_v])           # 8.2.66:  इः/उः.. + voiced/ac -> P + र् + R
        w5 = c.AND_ALL([is_vis, p_is_vowel, r_pal_unv])                 # 8.3.34+40: ः + च/छ -> P + श् + R
        w6 = c.AND_ALL([is_vis, p_is_vowel, r_ret_unv])                 # 8.3.34+41: ः + ट/ठ -> P + ष् + R
        w7 = c.AND_ALL([is_vis, p_is_vowel, r_den_unv])                 # 8.3.34:    ः + त/थ -> P + स् + R

        id_b0 = c.OR_ALL([w1, w3, w5, w7])
        id_b1 = c.OR_ALL([w2, w3, w6, w7])
        id_b2 = c.OR_ALL([w4, w5, w6, w7])
        rule_id = c.bits_to_int([id_b0, id_b1, id_b2])

        # Output MUXes (default: keep P, V, R)
        null_b = c.int_to_bits(MahesvaraISA.pack(BASE_NULL), 10)
        o_b = c.int_to_bits(MahesvaraISA.pack(6, LEN_LONG), 10)         # ओ
        avag_b = c.int_to_bits(MahesvaraISA.pack(BASE_AVAGRAHA), 10)    # ऽ
        ra_b = c.int_to_bits(MahesvaraISA.pack(12, LEN_SHORT), 10)      # र्
        sha_b = c.int_to_bits(MahesvaraISA.pack(39, LEN_SHORT), 10)     # श्
        ssa_b = c.int_to_bits(MahesvaraISA.pack(40, LEN_SHORT), 10)     # ष्
        sa_b = c.int_to_bits(MahesvaraISA.pack(41, LEN_SHORT), 10)      # स्

        cnt = c.int_to_bits(3, 2)
        o0, o1, o2 = P, V, R

        # w1 (6.1.113): ओ + ऽ (cnt=2)
        cnt = c.MUX_N(w1, cnt, c.int_to_bits(2, 2))
        o0 = c.MUX_N(w1, o0, o_b)
        o1 = c.MUX_N(w1, o1, avag_b)
        o2 = c.MUX_N(w1, o2, null_b)

        # w2 (6.1.114): ओ + R (cnt=2)
        cnt = c.MUX_N(w2, cnt, c.int_to_bits(2, 2))
        o0 = c.MUX_N(w2, o0, o_b)
        o1 = c.MUX_N(w2, o1, R)
        o2 = c.MUX_N(w2, o2, null_b)

        # w3 (8.3.19): आ + R (cnt=2)
        cnt = c.MUX_N(w3, cnt, c.int_to_bits(2, 2))
        o0 = c.MUX_N(w3, o0, P)
        o1 = c.MUX_N(w3, o1, R)
        o2 = c.MUX_N(w3, o2, null_b)

        # w4 (8.2.66): P + र् + R (cnt=3)
        o1 = c.MUX_N(w4, o1, ra_b)

        # w5 (8.3.34+40): P + श् + R (cnt=3)
        o1 = c.MUX_N(w5, o1, sha_b)

        # w6 (8.3.34+41): P + ष् + R (cnt=3)
        o1 = c.MUX_N(w6, o1, ssa_b)

        # w7 (8.3.34): P + स् + R (cnt=3)
        o1 = c.MUX_N(w7, o1, sa_b)

        return VisargaResult(
            rule_id=rule_id,
            out_count=c.bits_to_int(cnt),
            out0=c.bits_to_int(o0),
            out1=c.bits_to_int(o1),
            out2=c.bits_to_int(o2),
            win_wires=(w1, w2, w3, w4, w5, w6, w7),
            gate_counts=c.counts if track_gates else None,
        )

    def apply_visarga_sandhi(self, word1: str, word2: str) -> Tuple[str, str]:
        w1 = self.isa.encode_devanagari(word1, padanta_last=True)
        w2 = self.isa.encode_devanagari(word2, padanta_last=False)
        assert len(w1) >= 2
        res = self.eval_triple(w1[-2], w1[-1], w2[0])
        mid = [res.out0, res.out1, res.out2][: res.out_count]
        combined = w1[:-2] + mid + w2[1:]
        return self.isa.decode_devanagari(combined), VISARGA_RULES[res.rule_id]

    def emit_verilog(self) -> str:
        return """// ============================================================================
// Pure-Boolean Visarga-Sandhi Core (6.1.113-114, 8.2.66, 8.3.15-34, 8.4.40-41)
// Strictly one-hot combinational core (pairwise disjointness Lean 4 verified).
// ============================================================================
`timescale 1ns/1ps

module panini_visarga_core (
    input  wire [9:0] prev_v,
    input  wire [9:0] vis_in,
    input  wire [9:0] right_in,
    output wire [2:0] rule_id,
    output reg  [1:0] out_count,
    output reg  [9:0] out0,
    output reg  [9:0] out1,
    output reg  [9:0] out2
);
    wire [5:0] pb = prev_v[5:0];   wire [1:0] plen = prev_v[7:6];
    wire [5:0] vb = vis_in[5:0];
    wire [5:0] rb = right_in[5:0]; wire [1:0] rlen = right_in[7:6];

    wire is_vis        = (vb == 6'd44);
    wire p_is_v        = (pb <= 6'd8);
    wire p_a_short     = (pb == 6'd0) && (plen == 2'd0);
    wire p_a_long      = (pb == 6'd0) && (plen == 2'd1);
    wire p_other_v     = p_is_v && (pb != 6'd0);

    wire r_a_short     = (rb == 6'd0) && (rlen == 2'd0);
    wire r_in_ac       = (rb <= 6'd8);
    wire r_in_has      = (rb >= 6'd9) && (rb <= 6'd28);
    wire r_voiced_or_v = r_in_ac || r_in_has;

    wire r_pal_unv     = (rb == 6'd34) || (rb == 6'd31);
    wire r_ret_unv     = (rb == 6'd35) || (rb == 6'd32);
    wire r_den_unv     = (rb == 6'd36) || (rb == 6'd33);

    wire w1 = is_vis && p_a_short && r_a_short;
    wire w2 = is_vis && p_a_short && r_in_has;
    wire w3 = is_vis && p_a_long  && r_voiced_or_v;
    wire w4 = is_vis && p_other_v && r_voiced_or_v;
    wire w5 = is_vis && p_is_v    && r_pal_unv;
    wire w6 = is_vis && p_is_v    && r_ret_unv;
    wire w7 = is_vis && p_is_v    && r_den_unv;

    assign rule_id[0] = w1 | w3 | w5 | w7;
    assign rule_id[1] = w2 | w3 | w6 | w7;
    assign rule_id[2] = w4 | w5 | w6 | w7;

    always @(*) begin
        out_count = 2'd3; out0 = prev_v; out1 = vis_in; out2 = right_in;
        if      (w1) begin out_count = 2'd2; out0 = 10'd70; out1 = 10'd45; out2 = 10'd46; end
        else if (w2) begin out_count = 2'd2; out0 = 10'd70; out1 = right_in; out2 = 10'd46; end
        else if (w3) begin out_count = 2'd2; out0 = prev_v; out1 = right_in; out2 = 10'd46; end
        else if (w4) begin out1 = 10'd12; end
        else if (w5) begin out1 = 10'd39; end
        else if (w6) begin out1 = 10'd40; end
        else if (w7) begin out1 = 10'd41; end
    end
endmodule
"""


if __name__ == "__main__":
    core = BooleanVisargaCore()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_visarga_core.v"
    v_path.write_text(core.emit_verilog(), encoding="utf-8")
    print(f"Wrote synthesizable Verilog to {v_path}")
