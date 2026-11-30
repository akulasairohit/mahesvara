"""
Adhyaya 8 Full Pada-by-Pada Encoder (Padas 8.1-8.4, All 369 Sutras)
+ Pure-Boolean Satva Retroflexion Core (8.3.59 adesapratyayayoh: स -> ष after in-ku).

Covers:
  - 8.1 (74):  Sarvasya dve (amredita doubling), Pada enclitics & sentence accent (last of Sapadasaptadhyayi)
  - 8.2 (108): Tripadi begins (8.2.1 purvatrasiddham), n-lopa, jashtva (8.2.39), nistha na (8.2.42), rutva (8.2.66)
  - 8.3 (119): Visarga-Sandhi (8.3.15-37), Anusvara (8.3.23), Satva retroflexion (8.3.55-119, core 8.3.59)
  - 8.4 (68):  Natva retroflexion (8.4.1-39), Scutva/Stutva (8.4.40-41), Cartva (8.4.55), Parasavarna (8.4.58)
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from mahesvara_isa import MahesvaraISA
from rule_graph import AshtadhyayiRuleGraph, EdgeType

# 8.3.57 inkoḥ: trigger set = `in` (vowels except अ/आ: [1..8], plus ह 9, य 10, व 11, र 12) + `ku` (velars 16,21,26,29,37)
SATVA_INKU_TRIGGERS = set(range(1, 13)) | {16, 21, 26, 29, 37}


@dataclass(frozen=True)
class Adhyaya8Entry:
    sutra_id: str
    addr_13b: int
    kind: str
    domain: str
    parent_adhikara: str | None
    is_tripadi: bool
    text: str


ADHYAYA8_DOMAINS: List[Tuple[int, int, int, str, str, str | None]] = [
    # --- 8.1 (74): Sapadasaptadhyayi final pada ---
    (1, 1,  15,  "VIDHI",    "sarvasya_dve_amredita",   "8.1.1"),
    (1, 16, 74,  "VIDHI",    "padasya_enclitics_svara", "8.1.16"),
    # --- 8.2 (108): Tripadi Pada 1 ---
    (2, 1,  1,   "ADHIKARA", "purvatrasiddham_barrier", None),
    (2, 2,  38,  "VIDHI",    "tripadi_nlopa_co_kuh",    "8.2.1"),
    (2, 39, 65,  "VIDHI",    "tripadi_jashtva_nistha",  "8.2.1"),
    (2, 66, 108, "VIDHI",    "tripadi_rutva_pluta",     "8.2.1"),
    # --- 8.3 (119): Tripadi Pada 2 ---
    (3, 1,  54,  "VIDHI",    "tripadi_visarga_anusvara","8.2.1"),
    (3, 55, 119, "VIDHI",    "tripadi_satva_retroflex", "8.3.55"),
    # --- 8.4 (68): Tripadi Pada 3 ---
    (4, 1,  39,  "VIDHI",    "tripadi_natva_retroflex", "8.4.1"),
    (4, 40, 68,  "VIDHI",    "tripadi_hal_assimilation","8.2.1"),
]


class Adhyaya8Encoder:
    """Encodes all 369 sutras of Adhyaya 8 (4 padas) + 8.3.59 Satva Verilog Core."""

    def __init__(self, graph: AshtadhyayiRuleGraph | None = None, isa: MahesvaraISA | None = None):
        self.graph = graph or AshtadhyayiRuleGraph()
        self.isa = isa or MahesvaraISA()
        self.entries: Dict[str, Adhyaya8Entry] = {}
        self._encode()

    def _encode(self) -> None:
        for pad, s_start, s_end, kind, domain, parent in ADHYAYA8_DOMAINS:
            for snum in range(s_start, s_end + 1):
                sid = f"8.{pad}.{snum}"
                node = self.graph.nodes[sid]
                self.entries[sid] = Adhyaya8Entry(
                    sutra_id=sid,
                    addr_13b=node.addr_13b,
                    kind=kind,
                    domain=domain,
                    parent_adhikara=parent if parent != sid else None,
                    is_tripadi=node.is_tripadi,
                    text=node.text,
                )
                if parent is not None and parent != sid:
                    self.graph.add_edge(parent, sid, EdgeType.ADHIKARA, domain)

        assert len(self.entries) == 369, f"Expected 369 sutras in Adhyaya 8, got {len(self.entries)}"

    @staticmethod
    def apply_satva_8_3_59(prev_base: int, target_base: int, is_pratyaya_or_adesa: bool) -> int:
        """8.3.59 adesapratyayayoh: स (41) -> ष (40) after in-ku trigger."""
        if is_pratyaya_or_adesa and target_base == 41 and prev_base in SATVA_INKU_TRIGGERS:
            return 40
        return target_base

    @staticmethod
    def emit_verilog() -> str:
        return """// ============================================================================
// Adhyaya 8.3.59 Pure-Boolean Satva Retroflexion Core (Verilog-2001)
// Transforms स (41) -> ष (40) when preceded by `in-ku` (1..12 or velars 16,21,26,29,37).
// ============================================================================
`timescale 1ns/1ps

module panini_satva_core (
    input  wire [5:0] prev_base,
    input  wire [5:0] target_base,
    input  wire       is_pratyaya_adesa,
    output wire [5:0] out_base,
    output wire       satva_fired
);
    wire in_trigger = (prev_base >= 6'd1) && (prev_base <= 6'd12);
    wire ku_trigger = (prev_base == 6'd16) || (prev_base == 6'd21) ||
                      (prev_base == 6'd26) || (prev_base == 6'd29) || (prev_base == 6'd37);
    assign satva_fired = is_pratyaya_adesa && (target_base == 6'd41) && (in_trigger || ku_trigger);
    assign out_base    = satva_fired ? 6'd40 : target_base;
endmodule
"""


if __name__ == "__main__":
    enc = Adhyaya8Encoder()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_satva_core.v"
    v_path.write_text(enc.emit_verilog(), encoding="utf-8")
    assert enc.apply_satva_8_3_59(5, 41, True) == 40   # ए + सु -> एषु (रामेषु!)
    assert enc.apply_satva_8_3_59(0, 41, True) == 41   # अ + सु -> असु (no trigger!)
    assert enc.graph.verify_tripadi_isolation()
    print(f"Encoded ALL {len(enc.entries)}/369 sutras of Adhyaya 8 (4 padas, Tripadi Isolation=PASS)!")
    print(f"  8.3.59 Satva check: ए+सु -> ष (रामेषु PASS), अ+सु -> स (PASS)")
    print(f"  Wrote synthesizable Verilog to {v_path}")
