"""
Pada 3.1 Full Encoder (All 150 Sutras: 3.1.1 - 3.1.150) + 10-Gana Vikarana Boolean Core.

Encodes all 150 sutras of `ashtadhyayi/3.1.txt` into the typed Rule Graph,
implements the pure-Boolean 10-Gana Vikarana & Passive `yak` (3.1.67-3.1.81)
selector unit, and emits synthesizable Verilog (`hw/panini_pada3_1_vikarana.v`).
"""

from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from boolean_gates import BooleanCircuit, GateCounter
from rule_graph import AshtadhyayiRuleGraph, EdgeType

# 4-bit Vikarana ID enum
VIK_YAK    = 0   # 3.1.67 Passive/Impersonal (य)
VIK_SAP    = 1   # 3.1.68 Gana 1 Bhvadi (अ)
VIK_LUK    = 2   # 3.1.68 + 2.4.72 Gana 2 Adadi (∅)
VIK_SLU    = 3   # 3.1.68 + 2.4.75 Gana 3 Juhotyadi (∅ + redup)
VIK_SYAN   = 4   # 3.1.69 Gana 4 Divadi (य)
VIK_SNU    = 5   # 3.1.73 Gana 5 Svadi (नु)
VIK_SA     = 6   # 3.1.77 Gana 6 Tudadi (अ, no guna)
VIK_SNAM   = 7   # 3.1.78 Gana 7 Rudhadi (न infix)
VIK_U      = 8   # 3.1.79 Gana 8 Tanadi (उ)
VIK_SNA    = 9   # 3.1.81 Gana 9 Kryadi (ना)
VIK_NIC    = 10  # 3.1.25 + 3.1.68 Gana 10 Curadi (अय)

VIK_NAMES: Dict[int, str] = {
    0: "3.1.67:yak (य)",
    1: "3.1.68:sap (अ)",
    2: "3.1.68+2.4.72:luk (∅)",
    3: "3.1.68+2.4.75:slu (∅+redup)",
    4: "3.1.69:syan (य)",
    5: "3.1.73:snu (नु)",
    6: "3.1.77:sa (अ)",
    7: "3.1.78:snam (न-infix)",
    8: "3.1.79:u (उ)",
    9: "3.1.81:sna (ना)",
    10: "3.1.25+3.1.68:nic+sap (अय)",
}


@dataclass(frozen=True)
class Pada3_1Entry:
    sutra_id: str
    addr_13b: int
    kind: str
    domain: str
    parent_adhikara: str | None
    text: str


PADA3_1_DOMAINS: List[Tuple[int, int, str, str, str | None]] = [
    (1,   4,   "ADHIKARA", "pratyaya_parasca",     None),
    (5,   32,  "VIDHI",    "sanadi_derived_roots", "3.1.1"),
    (33,  42,  "VIDHI",    "future_and_am",        "3.1.1"),
    (43,  66,  "VIDHI",    "aorist_cli_vikaranas", "3.1.43"),
    (67,  90,  "VIDHI",    "present_10gana_vik",   "3.1.68"),
    (91,  94,  "ADHIKARA", "dhatoh_krt_def",       "3.1.1"),
    (95,  132, "VIDHI",    "krtya_gerundives",     "3.1.95"),
    (133, 150, "VIDHI",    "krt_primary_suffixes", "3.1.91"),
]


class Pada3_1Encoder:
    """Encodes all 150 sutras of Pada 3.1 + pure-Boolean 10-Gana Vikarana selector."""

    def __init__(self, graph: AshtadhyayiRuleGraph | None = None):
        self.graph = graph or AshtadhyayiRuleGraph()
        self.entries: Dict[str, Pada3_1Entry] = {}
        self._encode_all_150()

    def _encode_all_150(self) -> None:
        for s_start, s_end, kind, domain, parent in PADA3_1_DOMAINS:
            for snum in range(s_start, s_end + 1):
                sid = f"3.1.{snum}"
                node = self.graph.nodes[sid]
                eff_kind = "NISEDHA" if sid == "3.1.89" else kind
                self.entries[sid] = Pada3_1Entry(
                    sutra_id=sid,
                    addr_13b=node.addr_13b,
                    kind=eff_kind,
                    domain=domain,
                    parent_adhikara=parent if parent != sid else None,
                    text=node.text,
                )
                if parent is not None and parent != sid:
                    self.graph.add_edge(parent, sid, EdgeType.ADHIKARA, domain)

        # Explicit Apavada edges: specific Gana vikaranas & passive yak block general 3.1.68 (sap)
        for exc in ("3.1.67", "3.1.69", "3.1.73", "3.1.77", "3.1.78", "3.1.79", "3.1.81"):
            self.graph.add_edge(exc, "3.1.68", EdgeType.APAVADA, f"{exc} blocks general sap")

        assert len(self.entries) == 150, f"Expected 150 Pada 3.1 sutras, got {len(self.entries)}"

    @staticmethod
    def select_vikarana(gana: int, is_passive: int, track_gates: bool = False) -> Tuple[int, GateCounter | None]:
        """Pure-Boolean 10-Gana Vikarana selector (3.1.67 - 3.1.81)."""
        c = BooleanCircuit(track_gates=track_gates)
        g = c.int_to_bits(gana, 4)

        # Default general rule 3.1.68 (sap = 1)
        out = c.int_to_bits(VIK_SAP, 4)
        for g_val in range(2, 11):
            out = c.MUX_N(c.EQ_CONST(g, g_val), out, c.int_to_bits(g_val, 4))

        # 3.1.67 sarvadhatuke yak: passive overrides all 10 active vikaranas -> 0
        final_out = c.MUX_N(is_passive & 1, out, c.int_to_bits(VIK_YAK, 4))
        return c.bits_to_int(final_out), (c.counts if track_gates else None)

    @staticmethod
    def emit_verilog() -> str:
        return """// ============================================================================
// Pada 3.1 Pure-Boolean 10-Gana Vikarana & Passive `yak` Selector (Verilog-2001)
// Implements 3.1.25, 3.1.67 (yak), 3.1.68 (sap), 3.1.69 (syan), 3.1.73 (snu),
// 3.1.77 (sa), 3.1.78 (snam), 3.1.79 (u), 3.1.81 (sna) + 2.4.72/75 (luk/slu).
// ============================================================================
`timescale 1ns/1ps

module panini_pada3_1_vikarana (
    input  wire [3:0] gana,        // 1..10 from Dhatupatha Root ROM
    input  wire       is_passive,  // 1 = Bhava/Karmani (3.1.67 yak)
    output reg  [3:0] vikarana_id  // 0=yak, 1..10=Gana 1..10 vikarana
);
    always @(*) begin
        if (is_passive) begin
            vikarana_id = 4'd0; // 3.1.67 yak
        end else begin
            case (gana)
                4'd2:    vikarana_id = 4'd2;  // 2.4.72 luk
                4'd3:    vikarana_id = 4'd3;  // 2.4.75 slu
                4'd4:    vikarana_id = 4'd4;  // 3.1.69 syan
                4'd5:    vikarana_id = 4'd5;  // 3.1.73 snu
                4'd6:    vikarana_id = 4'd6;  // 3.1.77 sa
                4'd7:    vikarana_id = 4'd7;  // 3.1.78 snam
                4'd8:    vikarana_id = 4'd8;  // 3.1.79 u
                4'd9:    vikarana_id = 4'd9;  // 3.1.81 sna
                4'd10:   vikarana_id = 4'd10; // 3.1.25 nic + 3.1.68 sap
                default: vikarana_id = 4'd1;  // 3.1.68 sap (Gana 1 Bhvadi)
            endcase
        end
    end
endmodule
"""


if __name__ == "__main__":
    enc = Pada3_1Encoder()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_pada3_1_vikarana.v"
    v_path.write_text(enc.emit_verilog(), encoding="utf-8")

    ok_inh, _ = enc.graph.verify_dag({EdgeType.ANUVRITTI, EdgeType.ADHIKARA, EdgeType.SAMJNA})
    ok_apa, _ = enc.graph.verify_dag({EdgeType.APAVADA})
    assert ok_inh and ok_apa

    _, gc = enc.select_vikarana(1, 0, track_gates=True)
    print(f"Encoded ALL {len(enc.entries)}/150 Pada 3.1 sutras into Rule Graph (DAG=PASS)!")
    print(f"  Kinds: {dict(Counter(e.kind for e in enc.entries.values()))}")
    print(f"  10-Gana Vikarana Selector Gate Count: {gc.summary()}")
    for g in range(1, 11):
        vid, _ = enc.select_vikarana(g, 0)
        assert vid == g
        print(f"    Gana {g:2d} active  -> {VIK_NAMES[vid]}")
    vid_p, _ = enc.select_vikarana(4, 1)
    assert vid_p == 0
    print(f"    Any Gana passive -> {VIK_NAMES[vid_p]}")
    print(f"  Wrote synthesizable Verilog to {v_path}")
