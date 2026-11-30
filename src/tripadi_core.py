"""
Stage 2: Tripadi (Adhyaya 8.2-8.4) Pure-Boolean Hal-Sandhi Pipeline.

Enforces 8.2.1 (purvatrasiddham) as a strictly ordered 4-stage acyclic pipeline:
  in -> Stage 1 (8.2.39 jhalam jaso 'nte)
     -> Stage 2 (8.4.40 stoh scuna scuh)
     -> Stage 3 (8.4.41 stuna stuh)
     -> Stage 4 (8.4.55 khari ca)
     -> out

Grounded directly in `mahesvara_sutrani.txt`, `ashtadhyayi/8.2.txt`, and `ashtadhyayi/8.4.txt`.
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from boolean_gates import BooleanCircuit, GateCounter
from mahesvara_isa import MahesvaraISA


def load_tripadi_sutras(root: Path | None = None) -> Dict[str, str]:
    if root is None:
        root = Path(__file__).resolve().parent.parent
    l82 = (root / "ashtadhyayi" / "8.2.txt").read_text(encoding="utf-8").splitlines()
    l84 = (root / "ashtadhyayi" / "8.4.txt").read_text(encoding="utf-8").splitlines()
    return {
        "8.2.1": l82[0].strip(),
        "8.2.39": l82[38].strip(),
        "8.4.40": l84[39].strip(),
        "8.4.41": l84[40].strip(),
        "8.4.55": l84[54].strip(),
    }


@dataclass(frozen=True)
class TripadiResult:
    left_out: int
    right_out: int
    fired_8_2_39: int
    fired_8_4_40: int
    fired_8_4_41: int
    fired_8_4_55: int
    gate_counts: GateCounter | None = None


class TripadiHalSandhiCore:
    """Pure Boolean 4-stage acyclic Tripadi Hal-Sandhi pipeline."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        self.sutras = load_tripadi_sutras()

    @staticmethod
    def _in_set(c: BooleanCircuit, vec: List[int], vals: Tuple[int, ...]) -> int:
        return c.OR_ALL([c.EQ_CONST(vec, v) for v in vals])

    def _stage_8_2_39(self, c: BooleanCircuit, L: List[int]) -> Tuple[List[int], int]:
        """8.2.39 jhalam jaso 'nte: padanta jhal stops -> jas (ग 26, ज 24, ड 27, द 28, ब 25)."""
        b = L[0:6]
        pad = L[9]
        is_vel = self._in_set(c, b, (37, 29, 26, 21))
        is_pal = self._in_set(c, b, (34, 31, 24, 19))
        is_ret = self._in_set(c, b, (35, 32, 27, 22))
        is_den = self._in_set(c, b, (36, 33, 28, 23))
        is_lab = self._in_set(c, b, (38, 30, 25, 20))

        is_stop = c.OR_ALL([is_vel, is_pal, is_ret, is_den, is_lab])
        fire = c.AND(pad, is_stop)

        new_b = b
        new_b = c.MUX_N(c.AND(fire, is_vel), new_b, c.int_to_bits(26, 6))
        new_b = c.MUX_N(c.AND(fire, is_pal), new_b, c.int_to_bits(24, 6))
        new_b = c.MUX_N(c.AND(fire, is_ret), new_b, c.int_to_bits(27, 6))
        new_b = c.MUX_N(c.AND(fire, is_den), new_b, c.int_to_bits(28, 6))
        new_b = c.MUX_N(c.AND(fire, is_lab), new_b, c.int_to_bits(25, 6))
        return new_b + L[6:10], fire

    def _stage_8_4_40(self, c: BooleanCircuit, L: List[int], R: List[int]) -> Tuple[List[int], int]:
        """8.4.40 stoh scuna scuh: dental (स, त-वर्ग) before palatal (श, च-वर्ग) -> palatal."""
        lb, rb = L[0:6], R[0:6]
        r_pal = self._in_set(c, rb, (39, 34, 31, 24, 19, 14))
        pairs = ((41, 39), (36, 34), (33, 31), (28, 24), (23, 19), (18, 14))
        l_den = self._in_set(c, lb, tuple(src for src, _ in pairs))
        fire = c.AND(l_den, r_pal)

        new_b = lb
        for src, dst in pairs:
            sel = c.AND(fire, c.EQ_CONST(lb, src))
            new_b = c.MUX_N(sel, new_b, c.int_to_bits(dst, 6))
        return new_b + L[6:10], fire

    def _stage_8_4_41(self, c: BooleanCircuit, L: List[int], R: List[int]) -> Tuple[List[int], int]:
        """8.4.41 stuna stuh: dental (स, त-वर्ग) before retroflex (ष, ट-वर्ग) -> retroflex."""
        lb, rb = L[0:6], R[0:6]
        r_ret = self._in_set(c, rb, (40, 35, 32, 27, 22, 17))
        pairs = ((41, 40), (36, 35), (33, 32), (28, 27), (23, 22), (18, 17))
        l_den = self._in_set(c, lb, tuple(src for src, _ in pairs))
        fire = c.AND(l_den, r_ret)

        new_b = lb
        for src, dst in pairs:
            sel = c.AND(fire, c.EQ_CONST(lb, src))
            new_b = c.MUX_N(sel, new_b, c.int_to_bits(dst, 6))
        return new_b + L[6:10], fire

    def _stage_8_4_55(self, c: BooleanCircuit, L: List[int], R: List[int]) -> Tuple[List[int], int]:
        """8.4.55 khari ca: jhal stop before khar [29..41] -> unvoiced unaspirated car (क, च, ट, त, प)."""
        lb, rb = L[0:6], R[0:6]
        r_khar = c.IN_RANGE(rb, 29, 41)
        is_vel = self._in_set(c, lb, (37, 29, 26, 21))
        is_pal = self._in_set(c, lb, (34, 31, 24, 19))
        is_ret = self._in_set(c, lb, (35, 32, 27, 22))
        is_den = self._in_set(c, lb, (36, 33, 28, 23))
        is_lab = self._in_set(c, lb, (38, 30, 25, 20))
        is_stop = c.OR_ALL([is_vel, is_pal, is_ret, is_den, is_lab])
        fire = c.AND(is_stop, r_khar)

        new_b = lb
        new_b = c.MUX_N(c.AND(fire, is_vel), new_b, c.int_to_bits(37, 6))
        new_b = c.MUX_N(c.AND(fire, is_pal), new_b, c.int_to_bits(34, 6))
        new_b = c.MUX_N(c.AND(fire, is_ret), new_b, c.int_to_bits(35, 6))
        new_b = c.MUX_N(c.AND(fire, is_den), new_b, c.int_to_bits(36, 6))
        new_b = c.MUX_N(c.AND(fire, is_lab), new_b, c.int_to_bits(38, 6))
        return new_b + L[6:10], fire

    def eval_pair(self, left_word: int, right_word: int, track_gates: bool = False) -> TripadiResult:
        c = BooleanCircuit(track_gates=track_gates)
        L0 = c.int_to_bits(left_word, 10)
        R0 = c.int_to_bits(right_word, 10)

        # Strict 1-way Tripadi pipeline (8.2.1 purvatrasiddham)
        L1, f39 = self._stage_8_2_39(c, L0)
        L2, f40 = self._stage_8_4_40(c, L1, R0)
        L3, f41 = self._stage_8_4_41(c, L2, R0)
        L4, f55 = self._stage_8_4_55(c, L3, R0)

        return TripadiResult(
            left_out=c.bits_to_int(L4),
            right_out=right_word,
            fired_8_2_39=f39,
            fired_8_4_40=f40,
            fired_8_4_41=f41,
            fired_8_4_55=f55,
            gate_counts=c.counts if track_gates else None,
        )

    def apply_hal_sandhi(self, word1: str, word2: str, padanta: bool = True) -> Tuple[str, List[str]]:
        w1 = self.isa.encode_devanagari(word1, padanta_last=padanta)
        w2 = self.isa.encode_devanagari(word2, padanta_last=False)
        res = self.eval_pair(w1[-1], w2[0])
        combined = w1[:-1] + [res.left_out, res.right_out] + w2[1:]
        trace: List[str] = []
        if res.fired_8_2_39:
            trace.append("8.2.39")
        if res.fired_8_4_40:
            trace.append("8.4.40")
        if res.fired_8_4_41:
            trace.append("8.4.41")
        if res.fired_8_4_55:
            trace.append("8.4.55")
        return self.isa.decode_devanagari(combined), trace

    def emit_verilog(self) -> str:
        return """// ============================================================================
// Stage 2: Panini Tripadi (8.2-8.4) Strictly Ordered 1-Way Hal-Sandhi Pipeline
// Enforces 8.2.1 (Purvatrasiddham) via 4 acyclic combinational stages:
//   8.2.39 (Jashtva) -> 8.4.40 (Scutva) -> 8.4.41 (Stutva) -> 8.4.55 (Cartva)
// ============================================================================
`timescale 1ns/1ps

module panini_tripadi_core (
    input  wire [9:0] left_in,
    input  wire [9:0] right_in,
    output wire [9:0] left_out,
    output wire [9:0] right_out,
    output wire [3:0] stage_fired // [0]=8.2.39, [1]=8.4.40, [2]=8.4.41, [3]=8.4.55
);
    wire [5:0] r_base = right_in[5:0];
    wire       l_pad  = left_in[9];

    // --- Stage 1: 8.2.39 jhalam jaso 'nte ---
    reg [5:0] b1;
    reg       f39;
    always @(*) begin
        b1  = left_in[5:0];
        f39 = 1'b0;
        if (l_pad) begin
            case (left_in[5:0])
                6'd37, 6'd29, 6'd26, 6'd21: begin b1 = 6'd26; f39 = 1'b1; end // -> ग
                6'd34, 6'd31, 6'd24, 6'd19: begin b1 = 6'd24; f39 = 1'b1; end // -> ज
                6'd35, 6'd32, 6'd27, 6'd22: begin b1 = 6'd27; f39 = 1'b1; end // -> ड
                6'd36, 6'd33, 6'd28, 6'd23: begin b1 = 6'd28; f39 = 1'b1; end // -> द
                6'd38, 6'd30, 6'd25, 6'd20: begin b1 = 6'd25; f39 = 1'b1; end // -> ब
                default: ;
            endcase
        end
    end

    // --- Stage 2: 8.4.40 stoh scuna scuh ---
    wire r_pal = (r_base == 6'd39) || (r_base == 6'd34) || (r_base == 6'd31) ||
                 (r_base == 6'd24) || (r_base == 6'd19) || (r_base == 6'd14);
    reg [5:0] b2;
    reg       f40;
    always @(*) begin
        b2  = b1;
        f40 = 1'b0;
        if (r_pal) begin
            case (b1)
                6'd41: begin b2 = 6'd39; f40 = 1'b1; end // स -> श
                6'd36: begin b2 = 6'd34; f40 = 1'b1; end // त -> च
                6'd33: begin b2 = 6'd31; f40 = 1'b1; end // थ -> छ
                6'd28: begin b2 = 6'd24; f40 = 1'b1; end // द -> ज
                6'd23: begin b2 = 6'd19; f40 = 1'b1; end // ध -> झ
                6'd18: begin b2 = 6'd14; f40 = 1'b1; end // न -> ञ
                default: ;
            endcase
        end
    end

    // --- Stage 3: 8.4.41 stuna stuh ---
    wire r_ret = (r_base == 6'd40) || (r_base == 6'd35) || (r_base == 6'd32) ||
                 (r_base == 6'd27) || (r_base == 6'd22) || (r_base == 6'd17);
    reg [5:0] b3;
    reg       f41;
    always @(*) begin
        b3  = b2;
        f41 = 1'b0;
        if (r_ret) begin
            case (b2)
                6'd41: begin b3 = 6'd40; f41 = 1'b1; end // स -> ष
                6'd36: begin b3 = 6'd35; f41 = 1'b1; end // त -> ट
                6'd33: begin b3 = 6'd32; f41 = 1'b1; end // थ -> ठ
                6'd28: begin b3 = 6'd27; f41 = 1'b1; end // द -> ड
                6'd23: begin b3 = 6'd22; f41 = 1'b1; end // ध -> ढ
                6'd18: begin b3 = 6'd17; f41 = 1'b1; end // न -> ण
                default: ;
            endcase
        end
    end

    // --- Stage 4: 8.4.55 khari ca ---
    wire r_khar = (r_base >= 6'd29) && (r_base <= 6'd41);
    reg [5:0] b4;
    reg       f55;
    always @(*) begin
        b4  = b3;
        f55 = 1'b0;
        if (r_khar) begin
            case (b3)
                6'd37, 6'd29, 6'd26, 6'd21: begin b4 = 6'd37; f55 = 1'b1; end // -> क
                6'd34, 6'd31, 6'd24, 6'd19: begin b4 = 6'd34; f55 = 1'b1; end // -> च
                6'd35, 6'd32, 6'd27, 6'd22: begin b4 = 6'd35; f55 = 1'b1; end // -> ट
                6'd36, 6'd33, 6'd28, 6'd23: begin b4 = 6'd36; f55 = 1'b1; end // -> त
                6'd38, 6'd30, 6'd25, 6'd20: begin b4 = 6'd38; f55 = 1'b1; end // -> प
                default: ;
            endcase
        end
    end

    assign left_out    = {left_in[9:6], b4};
    assign right_out   = right_in;
    assign stage_fired = {f55, f41, f40, f39};
endmodule
"""


if __name__ == "__main__":
    core = TripadiHalSandhiCore()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    hw_dir.mkdir(exist_ok=True)
    v_path = hw_dir / "panini_tripadi_core.v"
    v_path.write_text(core.emit_verilog(), encoding="utf-8")
    print(f"Wrote synthesizable Verilog to {v_path}")
