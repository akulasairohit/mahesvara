"""
Adhyayas 6 & 7 Full Pada-by-Pada Encoder (Padas 6.1-7.4, All 1,174 Sutras)
+ 7.2.35 (ardhadhatukasyed valadeh) Set/Anit iT-Augment Boolean Gate.

Covers:
  - 6.1 (223): Reduplication (6.1.1), Samprasarana (6.1.15), Svara-Sandhi (6.1.72-115), Accent (6.1.158-223)
  - 6.2 (199): Compound Accent (Bahuvrihi/Tatpurusa svara)
  - 6.3 (139): Aluk samasa & Purvapada stem transformations (6.3.1-139)
  - 6.4 (175): Angasya Adhikara (6.4.1), Bha-stem & Ardhadhatuka stem operations
  - 7.1 (103): SuP & Tin allomorphs (ina/ya/at/sya, num augment 7.1.58-73)
  - 7.2 (118): Vrddhi (7.2.1-7), Set/Anit iT-augment (7.2.8-78, core 7.2.35), Pronoun stems (7.2.84-118)
  - 7.3 (120): Guna/Vrddhi of Anga (7.3.84, 7.3.101 ato dirgho yani)
  - 7.4 (97):  Abhyasa reduplication & stem shortening (7.4.1-97)
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from rule_graph import AshtadhyayiRuleGraph, EdgeType


@dataclass(frozen=True)
class AngaEntry:
    sutra_id: str
    addr_13b: int
    kind: str
    domain: str
    parent_adhikara: str | None
    text: str


ADHYAYA6_7_DOMAINS: List[Tuple[int, int, int, int, str, str, str | None]] = [
    # --- 6.1 (223) ---
    (6, 1, 1,   14,  "VIDHI",    "dvirvacana_redup",       "6.1.1"),
    (6, 1, 15,  71,  "VIDHI",    "samprasarana_root_ops",  None),
    (6, 1, 72,  115, "VIDHI",    "samhita_svara_sandhi",   "6.1.72"),
    (6, 1, 116, 157, "VIDHI",    "prakrtibhava_sut_aug",   "6.1.72"),
    (6, 1, 158, 223, "VIDHI",    "word_accent_svara",      "6.1.158"),
    # --- 6.2 (199) ---
    (6, 2, 1,   199, "VIDHI",    "compound_accent_svara",  "6.2.1"),
    # --- 6.3 (139) ---
    (6, 3, 1,   24,  "VIDHI",    "aluk_samasa",            "6.3.1"),
    (6, 3, 25,  139, "VIDHI",    "purvapada_changes",      "6.3.1"),
    # --- 6.4 (175) ---
    (6, 4, 1,   1,   "ADHIKARA", "angasya_adhikara",       None),
    (6, 4, 2,   128, "VIDHI",    "anga_vowel_lopa_guna",   "6.4.1"),
    (6, 4, 129, 175, "VIDHI",    "bhasya_stem_ops",        "6.4.129"),
    # --- 7.1 (103) ---
    (7, 1, 1,   57,  "VIDHI",    "sup_tin_allomorphs",     "6.4.1"),
    (7, 1, 58,  103, "VIDHI",    "num_augment_stem_ops",   "6.4.1"),
    # --- 7.2 (118) ---
    (7, 2, 1,   7,   "VIDHI",    "sici_vrddhi",            "6.4.1"),
    (7, 2, 8,   78,  "VIDHI",    "set_anit_it_augment",    "7.2.35"),
    (7, 2, 79,  118, "VIDHI",    "sarvanama_vrddhi_ops",   "6.4.1"),
    # --- 7.3 (120) ---
    (7, 3, 1,   83,  "VIDHI",    "taddhita_krt_vrddhi",    "6.4.1"),
    (7, 3, 84,  120, "VIDHI",    "sarvadhatuka_guna_dirgha","6.4.1"),
    # --- 7.4 (97) ---
    (7, 4, 1,   57,  "VIDHI",    "anga_hrasva_dirgha",     "6.4.1"),
    (7, 4, 58,  97,  "VIDHI",    "abhyasa_reduplication",  "7.4.58"),
]


class Adhyaya6_7Encoder:
    """Encodes all 1,174 sutras of Adhyayas 6 & 7 (8 padas) + 7.2.35 iT-Augment Verilog."""

    def __init__(self, graph: AshtadhyayiRuleGraph | None = None):
        self.graph = graph or AshtadhyayiRuleGraph()
        self.entries: Dict[str, AngaEntry] = {}
        self._encode()

    def _encode(self) -> None:
        for adh, pad, s_start, s_end, kind, domain, parent in ADHYAYA6_7_DOMAINS:
            for snum in range(s_start, s_end + 1):
                sid = f"{adh}.{pad}.{snum}"
                node = self.graph.nodes[sid]
                self.entries[sid] = AngaEntry(
                    sutra_id=sid,
                    addr_13b=node.addr_13b,
                    kind=kind,
                    domain=domain,
                    parent_adhikara=parent if parent != sid else None,
                    text=node.text,
                )
                if parent is not None and parent != sid:
                    self.graph.add_edge(parent, sid, EdgeType.ADHIKARA, domain)

        # Apavada: 7.2.10 (ekaca upadese 'nudattat = Anit) blocks 7.2.35 (Set iT-augment)
        self.graph.add_edge("7.2.10", "7.2.35", EdgeType.APAVADA, "anit blocks it-augment")
        assert len(self.entries) == 1174, f"Expected 1174 sutras in Adhyayas 6-7, got {len(self.entries)}"

    @staticmethod
    def emit_verilog() -> str:
        return """// ============================================================================
// Adhyaya 7.2.35 Pure-Boolean iT-Augment (Set vs Anit) Gate (Verilog-2001)
// Fires iff suffix is Ardhadhatuka (3.4.114), begins with val [11..42 | 9],
// and root is NOT marked Anit (7.2.10).
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya6_7_it (
    input  wire       is_ardhadhatuka, // from Pada 3.4 (3.4.114)
    input  wire [5:0] suffix_init,     // 6-bit Mahesvara base of suffix-initial phoneme
    input  wire       root_is_anit,    // 1 if root is Anit (7.2.10)
    output wire       insert_it        // 1 -> insert 'इ' augment (7.2.35)
);
    // Pratyahara `val` = all consonants except य (10): [11..42] OR ह (9)
    wire is_val = ((suffix_init >= 6'd11) && (suffix_init <= 6'd42)) || (suffix_init == 6'd9);
    assign insert_it = is_ardhadhatuka && is_val && !root_is_anit;
endmodule
"""


if __name__ == "__main__":
    enc = Adhyaya6_7Encoder()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_adhyaya6_7_it.v"
    v_path.write_text(enc.emit_verilog(), encoding="utf-8")
    ok_inh, _ = enc.graph.verify_dag({EdgeType.ANUVRITTI, EdgeType.ADHIKARA, EdgeType.SAMJNA})
    ok_apa, _ = enc.graph.verify_dag({EdgeType.APAVADA})
    assert ok_inh and ok_apa
    print(f"Encoded ALL {len(enc.entries)}/1,174 sutras of Adhyayas 6 & 7 (8 padas, DAG=PASS)!")
    print(f"  Wrote synthesizable Verilog to {v_path}")
