"""
Deterministic Pure-Boolean Svara-Sandhi Core (Panini 6.1).

Grounded directly in:
  - `mahesvara_sutrani.txt` (6-bit phoneme ISA + Pratyahara ranges)
  - `ashtadhyayi/6.1.txt` (exact sutra text for 6.1.77, 6.1.78, 6.1.87, 6.1.88, 6.1.101, 6.1.109)

Evaluates all match predicates, Apavada inhibitory blocks, and output MUXes
strictly through `BooleanCircuit` (2-input NOT/AND/OR/XOR gates) and emits
synthesizable Verilog-2001 RTL (`hw/panini_sandhi_core.v`).
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from mahesvara_isa import (
    BASE_AVAGRAHA,
    BASE_NULL,
    LEN_LONG,
    LEN_SHORT,
    MahesvaraISA,
)
from boolean_gates import BooleanCircuit, GateCounter

RULE_NAMES: Dict[int, str] = {
    0: "NONE",
    1: "6.1.101",
    2: "6.1.88",
    3: "6.1.87",
    4: "6.1.77",
    5: "6.1.109",
    6: "6.1.78",
}


def load_ground_truth_sutras(root: Path | None = None) -> Dict[str, str]:
    """Load exact sutra text from ashtadhyayi/6.1.txt by 1-based line number."""
    if root is None:
        root = Path(__file__).resolve().parent.parent
    lines = (root / "ashtadhyayi" / "6.1.txt").read_text(encoding="utf-8").splitlines()
    needed = [77, 78, 87, 88, 101, 109]
    return {f"6.1.{n}": lines[n - 1].strip() for n in needed}


@dataclass(frozen=True)
class SandhiResult:
    rule_fired: int
    rule_id: int
    out_count: int
    out0: int
    out1: int
    out2: int
    win_wires: Tuple[int, int, int, int, int, int]  # (101, 88, 87, 77, 109, 78)
    gate_counts: GateCounter | None = None


class BooleanSandhiCore:
    """Pure Boolean gate-level combinational core for Panini Svara-Sandhi."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        self.pr = self.isa.standard_pratyaharas()
        self.sutras = load_ground_truth_sutras()

        # Precompute Pratyahara intervals directly from mahesvara_sutrani.txt
        self.AC = (self.pr["ac"].start, self.pr["ac"].end)      # [0, 8]
        self.AK = (self.pr["ak"].start, self.pr["ak"].end)      # [0, 4]
        self.IK = (self.pr["ik"].start, self.pr["ik"].end)      # [1, 4]
        self.EC = (self.pr["ec"].start, self.pr["ec"].end)      # [5, 8]
        self.ENG = (self.pr["eng"].start, self.pr["eng"].end)   # [5, 6]

    def eval_pair(self, left_word: int, right_word: int, track_gates: bool = False) -> SandhiResult:
        """Evaluate a 10-bit (left, right) phoneme pair using pure Boolean gates."""
        c = BooleanCircuit(track_gates=track_gates)

        L = c.int_to_bits(left_word, 10)
        R = c.int_to_bits(right_word, 10)
        L_base = L[0:6]
        R_base = R[0:6]
        R_len = R[6:8]
        L_padanta = L[9]

        # --- Stage 1: Pratyahara range comparators (from Mahesvara ISA) ---
        L_in_ak = c.IN_RANGE(L_base, *self.AK)
        R_in_ak = c.IN_RANGE(R_base, *self.AK)
        L_in_ik = c.IN_RANGE(L_base, *self.IK)
        R_in_ac = c.IN_RANGE(R_base, *self.AC)
        L_in_ec = c.IN_RANGE(L_base, *self.EC)
        R_in_ec = c.IN_RANGE(R_base, *self.EC)
        L_in_eng = c.IN_RANGE(L_base, *self.ENG)

        L_is_a = c.EQ_CONST(L_base, 0)
        R_is_a = c.EQ_CONST(R_base, 0)
        R_is_short = c.EQ_CONST(R_len, LEN_SHORT)
        LR_same_base = c.EQ_N(L_base, R_base)

        # --- Stage 2: Raw Sutra Match Wires ---
        # 6.1.101 akah savarne dirghah
        raw_101 = c.AND_ALL([L_in_ak, R_in_ak, LR_same_base])
        # 6.1.88 vrddhireci
        raw_88 = c.AND(L_is_a, R_in_ec)
        # 6.1.87 ad gunah (general rule: a/aa + any vowel)
        raw_87 = c.AND(L_is_a, R_in_ac)
        # 6.1.77 iko yan aci (general rule: ik + any vowel)
        raw_77 = c.AND(L_in_ik, R_in_ac)
        # 6.1.109 engah padantad ati
        raw_109 = c.AND_ALL([L_in_eng, L_padanta, R_is_a, R_is_short])
        # 6.1.78 eco 'yavayavah (general rule: ec + any vowel)
        raw_78 = c.AND(L_in_ec, R_in_ac)

        # --- Stage 3: Apavada Inhibitory Blocking Gates ---
        win_101 = raw_101
        win_88 = raw_88
        win_87 = c.AND_ALL([raw_87, c.NOT(win_101), c.NOT(win_88)])
        win_77 = c.AND(raw_77, c.NOT(win_101))
        win_109 = raw_109
        win_78 = c.AND(raw_78, c.NOT(win_109))

        rule_fired = c.OR_ALL([win_101, win_88, win_87, win_77, win_109, win_78])

        # 3-bit Rule ID encoder (one-hot -> binary 1..6)
        id_b0 = c.OR_ALL([win_101, win_87, win_109])  # 1, 3, 5
        id_b1 = c.OR_ALL([win_88, win_87, win_78])    # 2, 3, 6
        id_b2 = c.OR_ALL([win_77, win_109, win_78])   # 4, 5, 6
        rule_id = c.bits_to_int([id_b0, id_b1, id_b2])

        # --- Stage 4: Rewrite Multiplexers ---
        null_bits = c.int_to_bits(MahesvaraISA.pack(BASE_NULL), 10)
        avagraha_bits = c.int_to_bits(MahesvaraISA.pack(BASE_AVAGRAHA), 10)
        a_short_bits = c.int_to_bits(MahesvaraISA.pack(0, LEN_SHORT), 10)
        a_long_bits = c.int_to_bits(MahesvaraISA.pack(0, LEN_LONG), 10)
        e_bits = c.int_to_bits(MahesvaraISA.pack(5, LEN_LONG), 10)
        o_bits = c.int_to_bits(MahesvaraISA.pack(6, LEN_LONG), 10)
        ai_bits = c.int_to_bits(MahesvaraISA.pack(7, LEN_LONG), 10)
        au_bits = c.int_to_bits(MahesvaraISA.pack(8, LEN_LONG), 10)
        ya_bits = c.int_to_bits(MahesvaraISA.pack(10, LEN_SHORT), 10)
        va_bits = c.int_to_bits(MahesvaraISA.pack(11, LEN_SHORT), 10)
        ra_bits = c.int_to_bits(MahesvaraISA.pack(12, LEN_SHORT), 10)
        la_bits = c.int_to_bits(MahesvaraISA.pack(13, LEN_SHORT), 10)

        # Default (pass-through): out_count=2, out0=L, out1=R, out2=NULL
        cnt = c.int_to_bits(2, 2)
        out0 = L
        out1 = R
        out2 = null_bits

        # 6.1.101 Savarna Dirgha: out_count=1, out0={L_base, LONG, 0, R_padanta}
        dirgha_out0 = L_base + c.int_to_bits(LEN_LONG, 2) + [0, R[9]]
        cnt = c.MUX_N(win_101, cnt, c.int_to_bits(1, 2))
        out0 = c.MUX_N(win_101, out0, dirgha_out0)
        out1 = c.MUX_N(win_101, out1, null_bits)

        # 6.1.88 Vrddhi: R in {5,7}->ai(7), R in {6,8}->au(8)
        r_is_6_or_8 = c.OR(c.EQ_CONST(R_base, 6), c.EQ_CONST(R_base, 8))
        vrddhi_out0 = c.MUX_N(r_is_6_or_8, ai_bits, au_bits)
        cnt = c.MUX_N(win_88, cnt, c.int_to_bits(1, 2))
        out0 = c.MUX_N(win_88, out0, vrddhi_out0)
        out1 = c.MUX_N(win_88, out1, null_bits)

        # 6.1.87 Guna: R=1->e, R=2->o, R=3->a+r, R=4->a+l
        r_is_2 = c.EQ_CONST(R_base, 2)
        r_is_3 = c.EQ_CONST(R_base, 3)
        r_is_4 = c.EQ_CONST(R_base, 4)
        r_is_3_or_4 = c.OR(r_is_3, r_is_4)
        guna_out0 = c.MUX_N(r_is_3_or_4, c.MUX_N(r_is_2, e_bits, o_bits), a_short_bits)
        guna_out1 = c.MUX_N(r_is_3_or_4, null_bits, c.MUX_N(r_is_4, ra_bits, la_bits))
        guna_cnt = c.MUX_N(r_is_3_or_4, c.int_to_bits(1, 2), c.int_to_bits(2, 2))
        cnt = c.MUX_N(win_87, cnt, guna_cnt)
        out0 = c.MUX_N(win_87, out0, guna_out0)
        out1 = c.MUX_N(win_87, out1, guna_out1)

        # 6.1.77 Yan: L=1->y, L=2->v, L=3->r, L=4->l; out1=R
        l_is_2 = c.EQ_CONST(L_base, 2)
        l_is_3 = c.EQ_CONST(L_base, 3)
        l_is_4 = c.EQ_CONST(L_base, 4)
        yan_out0 = c.MUX_N(
            c.OR(l_is_3, l_is_4),
            c.MUX_N(l_is_2, ya_bits, va_bits),
            c.MUX_N(l_is_4, ra_bits, la_bits),
        )
        cnt = c.MUX_N(win_77, cnt, c.int_to_bits(2, 2))
        out0 = c.MUX_N(win_77, out0, yan_out0)
        out1 = c.MUX_N(win_77, out1, R)

        # 6.1.109 Purvarupa: out_count=2, out0=L(padanta=0), out1=avagraha
        l_nopad = L[0:9] + [0]
        cnt = c.MUX_N(win_109, cnt, c.int_to_bits(2, 2))
        out0 = c.MUX_N(win_109, out0, l_nopad)
        out1 = c.MUX_N(win_109, out1, avagraha_bits)

        # 6.1.78 Ayadi: L=5->a+y+R, L=6->a+v+R, L=7->aa+y+R, L=8->aa+v+R
        l_is_7_or_8 = c.OR(c.EQ_CONST(L_base, 7), c.EQ_CONST(L_base, 8))
        l_is_6_or_8 = c.OR(c.EQ_CONST(L_base, 6), c.EQ_CONST(L_base, 8))
        ayadi_out0 = c.MUX_N(l_is_7_or_8, a_short_bits, a_long_bits)
        ayadi_out1 = c.MUX_N(l_is_6_or_8, ya_bits, va_bits)
        cnt = c.MUX_N(win_78, cnt, c.int_to_bits(3, 2))
        out0 = c.MUX_N(win_78, out0, ayadi_out0)
        out1 = c.MUX_N(win_78, out1, ayadi_out1)
        out2 = c.MUX_N(win_78, out2, R)

        return SandhiResult(
            rule_fired=rule_fired,
            rule_id=rule_id,
            out_count=c.bits_to_int(cnt),
            out0=c.bits_to_int(out0),
            out1=c.bits_to_int(out1),
            out2=c.bits_to_int(out2),
            win_wires=(win_101, win_88, win_87, win_77, win_109, win_78),
            gate_counts=c.counts if track_gates else None,
        )

    def apply_sandhi(self, word1: str, word2: str, padanta: bool = True) -> Tuple[str, str]:
        """Run two Devanagari words through the Boolean Sandhi core at their junction."""
        w1 = self.isa.encode_devanagari(word1, padanta_last=padanta)
        w2 = self.isa.encode_devanagari(word2, padanta_last=False)
        res = self.eval_pair(w1[-1], w2[0])
        mid = [res.out0, res.out1, res.out2][: res.out_count]
        combined = w1[:-1] + mid + w2[1:]
        return self.isa.decode_devanagari(combined), RULE_NAMES[res.rule_id]

    def emit_verilog(self) -> str:
        """Emit synthesizable pure Verilog-2001 RTL for the Boolean Sandhi Core."""
        ac_l, ac_r = self.AC
        ak_l, ak_r = self.AK
        ik_l, ik_r = self.IK
        ec_l, ec_r = self.EC
        eng_l, eng_r = self.ENG
        return f"""// ============================================================================
// Panini Deterministic Boolean Svara-Sandhi Core (Synthesizable Verilog-2001)
// Auto-generated from mahesvara_sutrani.txt and ashtadhyayi/6.1.txt
//
// 10-bit Phoneme Register Format:
//   [5:0] base    (0..41 Mahesvara ISA index, 44=avagraha, 45=NULL)
//   [7:6] len     (0=short, 1=long, 2=pluta)
//   [8]   nasal   (1=anunasika)
//   [9]   padanta (1=word boundary)
// ============================================================================
`timescale 1ns/1ps

module panini_sandhi_core (
    input  wire [9:0] left_in,
    input  wire [9:0] right_in,
    output wire       rule_fired,
    output wire [2:0] rule_id,
    output reg  [1:0] out_count,
    output reg  [9:0] out0,
    output reg  [9:0] out1,
    output reg  [9:0] out2
);
    // Unpack 10-bit Mahesvara ISA registers
    wire [5:0] l_base    = left_in[5:0];
    wire       l_padanta = left_in[9];
    wire [5:0] r_base    = right_in[5:0];
    wire [1:0] r_len     = right_in[7:6];
    wire       r_padanta = right_in[9];

    // Constants (10-bit packed phonemes)
    localparam [9:0] PH_NULL     = 10'd{MahesvaraISA.pack(BASE_NULL)};
    localparam [9:0] PH_AVAGRAHA = 10'd{MahesvaraISA.pack(BASE_AVAGRAHA)};
    localparam [9:0] PH_A_SHORT  = 10'd{MahesvaraISA.pack(0, LEN_SHORT)};
    localparam [9:0] PH_A_LONG   = 10'd{MahesvaraISA.pack(0, LEN_LONG)};
    localparam [9:0] PH_E        = 10'd{MahesvaraISA.pack(5, LEN_LONG)};
    localparam [9:0] PH_O        = 10'd{MahesvaraISA.pack(6, LEN_LONG)};
    localparam [9:0] PH_AI       = 10'd{MahesvaraISA.pack(7, LEN_LONG)};
    localparam [9:0] PH_AU       = 10'd{MahesvaraISA.pack(8, LEN_LONG)};
    localparam [9:0] PH_YA       = 10'd{MahesvaraISA.pack(10, LEN_SHORT)};
    localparam [9:0] PH_VA       = 10'd{MahesvaraISA.pack(11, LEN_SHORT)};
    localparam [9:0] PH_RA       = 10'd{MahesvaraISA.pack(12, LEN_SHORT)};
    localparam [9:0] PH_LA       = 10'd{MahesvaraISA.pack(13, LEN_SHORT)};

    // Stage 1: Pratyahara range comparators (compiled from mahesvara_sutrani.txt)
    wire l_in_ak  = (l_base <= 6'd{ak_r});
    wire r_in_ak  = (r_base <= 6'd{ak_r});
    wire l_in_ik  = (l_base >= 6'd{ik_l}) && (l_base <= 6'd{ik_r});
    wire r_in_ac  = (r_base <= 6'd{ac_r});
    wire l_in_ec  = (l_base >= 6'd{ec_l}) && (l_base <= 6'd{ec_r});
    wire r_in_ec  = (r_base >= 6'd{ec_l}) && (r_base <= 6'd{ec_r});
    wire l_in_eng = (l_base >= 6'd{eng_l}) && (l_base <= 6'd{eng_r});

    // Stage 2: Raw Sutra match wires
    wire raw_101 = l_in_ak && r_in_ak && (l_base == r_base);              // 6.1.101
    wire raw_88  = (l_base == 6'd0) && r_in_ec;                           // 6.1.88
    wire raw_87  = (l_base == 6'd0) && r_in_ac;                           // 6.1.87
    wire raw_77  = l_in_ik && r_in_ac;                                    // 6.1.77
    wire raw_109 = l_in_eng && l_padanta && (r_base == 6'd0) && (r_len == 2'd0); // 6.1.109
    wire raw_78  = l_in_ec && r_in_ac;                                    // 6.1.78

    // Stage 3: Explicit Apavada inhibitory blocking gates (strictly one-hot)
    wire win_101 = raw_101;
    wire win_88  = raw_88;
    wire win_87  = raw_87 && !win_101 && !win_88;
    wire win_77  = raw_77 && !win_101;
    wire win_109 = raw_109;
    wire win_78  = raw_78 && !win_109;

    assign rule_fired = win_101 | win_88 | win_87 | win_77 | win_109 | win_78;
    assign rule_id[0] = win_101 | win_87 | win_109;
    assign rule_id[1] = win_88  | win_87 | win_78;
    assign rule_id[2] = win_77  | win_109 | win_78;

    // Stage 4: Combinational rewrite multiplexers
    always @(*) begin
        // Default pass-through
        out_count = 2'd2;
        out0      = left_in;
        out1      = right_in;
        out2      = PH_NULL;

        if (win_101) begin
            out_count = 2'd1;
            out0      = {{r_padanta, 1'b0, 2'd1, l_base}};
            out1      = PH_NULL;
        end else if (win_88) begin
            out_count = 2'd1;
            out0      = ((r_base == 6'd6) || (r_base == 6'd8)) ? PH_AU : PH_AI;
            out1      = PH_NULL;
        end else if (win_87) begin
            if ((r_base == 6'd3) || (r_base == 6'd4)) begin
                out_count = 2'd2;
                out0      = PH_A_SHORT;
                out1      = (r_base == 6'd4) ? PH_LA : PH_RA;
            end else begin
                out_count = 2'd1;
                out0      = (r_base == 6'd2) ? PH_O : PH_E;
                out1      = PH_NULL;
            end
        end else if (win_77) begin
            out_count = 2'd2;
            case (l_base)
                6'd1:    out0 = PH_YA;
                6'd2:    out0 = PH_VA;
                6'd3:    out0 = PH_RA;
                default: out0 = PH_LA;
            endcase
            out1 = right_in;
        end else if (win_109) begin
            out_count = 2'd2;
            out0      = {{1'b0, left_in[8:0]}};
            out1      = PH_AVAGRAHA;
        end else if (win_78) begin
            out_count = 2'd3;
            out0      = ((l_base == 6'd7) || (l_base == 6'd8)) ? PH_A_LONG : PH_A_SHORT;
            out1      = ((l_base == 6'd6) || (l_base == 6'd8)) ? PH_VA : PH_YA;
            out2      = right_in;
        end
    end
endmodule
"""


if __name__ == "__main__":
    core = BooleanSandhiCore()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    hw_dir.mkdir(exist_ok=True)
    v_path = hw_dir / "panini_sandhi_core.v"
    v_path.write_text(core.emit_verilog(), encoding="utf-8")
    print(f"Wrote synthesizable Verilog to {v_path}")
