"""
Adhyayas 4 & 5 Full Pada-by-Pada Encoder (Padas 4.1-5.4, All 1,190 Sutras)
+ 21-SuP Matrix Decoder (4.1.2) & Feminine Suffix Core (4.1.3-4.1.75).

Covers:
  - 4.1 (178): Prātipadika Adhikāra, 21-SuP endings (4.1.2), Stri-pratyaya (ṭāp/ṅīp/ṅīṣ), Taddhita Apatya (4.1.76+)
  - 4.2 (145): Taddhita (Chāturarthika, Śaiṣika)
  - 4.3 (168): Taddhita (Jāta, Bhava, Prokta, Vikāra)
  - 4.4 (144): Taddhita (Ṭhak, Prāgvahateṣṭhak)
  - 5.1 (136): Taddhita (Prāgvatīya, Arha, Bhāva -tva/-tā 5.1.119)
  - 5.2 (140): Taddhita (Matup possessive 5.2.94, numerical/quantifier)
  - 5.3 (119): Taddhita (Prāgdiśīya, Vibhakti-like -tas/-tra/-dā, Comparative -tara/-tama)
  - 5.4 (160): Taddhita (Cvi 5.4.50, Samāsānta compound-final suffixes 5.4.68-160)
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from rule_graph import AshtadhyayiRuleGraph, EdgeType


@dataclass(frozen=True)
class NominalEntry:
    sutra_id: str
    addr_13b: int
    kind: str
    domain: str
    parent_adhikara: str | None
    text: str


ADHYAYA4_5_DOMAINS: List[Tuple[int, int, int, int, str, str, str | None]] = [
    # (adhyaya, pada, start, end, kind, domain, parent_adhikara)
    # --- 4.1 (178) ---
    (4, 1, 1,   2,   "ADHIKARA", "nyap_pratipadikat_21sup", None),
    (4, 1, 3,   75,  "VIDHI",    "stri_pratyaya_tap_nip",   "4.1.3"),
    (4, 1, 76,  82,  "ADHIKARA", "taddhitah_adhikara",      "4.1.1"),
    (4, 1, 83,  178, "VIDHI",    "taddhita_apatya_an",      "4.1.76"),
    # --- 4.2 (145) ---
    (4, 2, 1,   91,  "VIDHI",    "taddhita_caturarthika",   "4.1.76"),
    (4, 2, 92,  145, "VIDHI",    "taddhita_saisika",        "4.2.92"),
    # --- 4.3 (168) ---
    (4, 3, 1,   133, "VIDHI",    "taddhita_jata_prokta",    "4.2.92"),
    (4, 3, 134, 168, "VIDHI",    "taddhita_vikara_avayava", "4.3.134"),
    # --- 4.4 (144) ---
    (4, 4, 1,   74,  "VIDHI",    "taddhita_thak_domain",    "4.4.1"),
    (4, 4, 75,  144, "VIDHI",    "taddhita_pragghita",      "4.4.75"),
    # --- 5.1 (136) ---
    (5, 1, 1,   118, "VIDHI",    "taddhita_pragvatiya",     "5.1.1"),
    (5, 1, 119, 136, "VIDHI",    "taddhita_bhava_tva_ta",   "5.1.119"),
    # --- 5.2 (140) ---
    (5, 2, 1,   93,  "VIDHI",    "taddhita_dhanya_ksetra",  "4.1.76"),
    (5, 2, 94,  140, "VIDHI",    "taddhita_matup_possess",  "5.2.94"),
    # --- 5.3 (119) ---
    (5, 3, 1,   69,  "VIDHI",    "taddhita_pragdisiya_tara","5.3.1"),
    (5, 3, 70,  119, "VIDHI",    "taddhita_pragiya_ka",     "5.3.70"),
    # --- 5.4 (160) ---
    (5, 4, 1,   67,  "VIDHI",    "taddhita_pada_cvi",       "4.1.76"),
    (5, 4, 68,  160, "VIDHI",    "samasanta_suffixes",      "5.4.68"),
]


class Adhyaya4_5Encoder:
    """Encodes all 1,190 sutras of Adhyayas 4 & 5 (8 padas) + 21-SuP Verilog Core."""

    def __init__(self, graph: AshtadhyayiRuleGraph | None = None):
        self.graph = graph or AshtadhyayiRuleGraph()
        self.entries: Dict[str, NominalEntry] = {}
        self._encode()

    def _encode(self) -> None:
        for adh, pad, s_start, s_end, kind, domain, parent in ADHYAYA4_5_DOMAINS:
            for snum in range(s_start, s_end + 1):
                sid = f"{adh}.{pad}.{snum}"
                node = self.graph.nodes[sid]
                self.entries[sid] = NominalEntry(
                    sutra_id=sid,
                    addr_13b=node.addr_13b,
                    kind=kind,
                    domain=domain,
                    parent_adhikara=parent if parent != sid else None,
                    text=node.text,
                )
                if parent is not None and parent != sid:
                    self.graph.add_edge(parent, sid, EdgeType.ADHIKARA, domain)

        # Apavada: 4.1.5 (rnnebhyo nip) blocks 4.1.4 (ajadyatas tap)
        self.graph.add_edge("4.1.5", "4.1.4", EdgeType.APAVADA, "nip blocks tap")
        assert len(self.entries) == 1190, f"Expected 1190 sutras in Adhyayas 4-5, got {len(self.entries)}"

    @staticmethod
    def emit_verilog() -> str:
        return """// ============================================================================
// Adhyaya 4-7 Pure-Boolean 21-SuP, Stem-Grade Partition & Sarvanaman Gate
// Grounded in ashtadhyayi/4.1.txt (4.1.2/4/5), 1.1.43, 1.4.17-18, 6.4.134/137, 7.1.14-52
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya4_5_sup (
    input  wire [2:0] vibhakti_0,    // 0=Prathama .. 6=Saptami
    input  wire [1:0] vacana,        // 0=Eka, 1=Dvi, 2=Bahu
    input  wire [5:0] stem_final,    // 6-bit Mahesvara base of stem-final phoneme
    input  wire [5:0] penult_base,   // 6-bit Mahesvara base before -an (for 6.4.137)
    input  wire       has_cluster,   // 1 if consonant cluster precedes -an (6.4.137)
    input  wire       is_fem,        // 1 if feminine derivation (4.1.3 striyam)
    input  wire       is_sarvanama,  // 1 if stem is in Ganapatha 1.1.27 sarvadi
    output wire [4:0] sup_slot_id,   // 0..20 exact slot in 4.1.2 21-SuP matrix
    output wire [1:0] fem_affix,     // 0=none, 1=4.1.4 tap (आ), 2=4.1.5 nip (ई)
    output wire       is_sarvanamasthana, // 1.1.43 strong stem (slots 0..4: राजा/राजानौ/राजानः)
    output wire       is_pada_stem,  // 1.4.17 pada stem before bhyam/bhis/bhyas/su (राजभिः)
    output wire       is_bha_stem,   // 1.4.18 bha weak stem before vowel suP (राज्ञा)
    output wire       allopa_6_4_134,// 1 -> delete 'अ' of -अन् unless blocked by 6.4.137
    output wire       pron_smai_smat_smin // 7.1.14-15 APAVADA blocks 7.1.12-13
);
    assign sup_slot_id = ({2'd0, vibhakti_0} * 5'd3) + {3'd0, vacana};

    // 4.1.5 rnnebhyo nip (final ऋ=3 or न्=18) blocks 4.1.4 tap (final अ=0)
    wire is_nip = is_fem && ((stem_final == 6'd3) || (stem_final == 6'd18));
    wire is_tap = is_fem && (stem_final == 6'd0) && !is_nip;
    assign fem_affix = is_nip ? 2'd2 : (is_tap ? 2'd1 : 2'd0);

    // Exact 3-way stem-grade partition of 21 non-neuter suP slots:
    //   1.1.43 suḍ anapuṃsakasya: slots 0..4 (1.sg/du/pl, 2.sg/du)
    //   1.4.17 pada before hal-initial oblique suP: bhyām/bhis/bhyas (vib 2..4, vac 1..2) & su (slot 20)
    //   1.4.18 yaci bham: remaining vowel-initial weak slots
    assign is_sarvanamasthana = (sup_slot_id <= 5'd4);
    assign is_pada_stem       = (!is_sarvanamasthana) && (
        ((vibhakti_0 >= 3'd2) && (vibhakti_0 <= 3'd4) && (vacana >= 2'd1)) ||
        (sup_slot_id == 5'd20)
    );
    assign is_bha_stem        = (!is_sarvanamasthana) && (!is_pada_stem);

    // 6.4.137 na samyogad vamantat blocks 6.4.134 allopo 'nah (आत्मना vs राज्ञा)
    wire block_6_4_137 = has_cluster && ((penult_base == 6'd11) || (penult_base == 6'd15));
    assign allopa_6_4_134 = is_bha_stem && (stem_final == 6'd18) && !block_6_4_137;

    // 7.1.14-15 Sarvanaman singular dative/ablative/locative override (तस्मै/तस्मात्/तस्मिन्)
    assign pron_smai_smat_smin = is_sarvanama && (vacana == 2'd0) &&
        ((vibhakti_0 == 3'd3) || (vibhakti_0 == 3'd4) || (vibhakti_0 == 3'd6));
endmodule
"""


if __name__ == "__main__":
    enc = Adhyaya4_5Encoder()
    hw_dir = Path(__file__).resolve().parent.parent / "hw"
    v_path = hw_dir / "panini_adhyaya4_5_sup.v"
    v_path.write_text(enc.emit_verilog(), encoding="utf-8")
    ok_inh, _ = enc.graph.verify_dag({EdgeType.ANUVRITTI, EdgeType.ADHIKARA, EdgeType.SAMJNA})
    ok_apa, _ = enc.graph.verify_dag({EdgeType.APAVADA})
    assert ok_inh and ok_apa
    print(f"Encoded ALL {len(enc.entries)}/1,190 sutras of Adhyayas 4 & 5 (8 padas, DAG=PASS)!")
    print(f"  Wrote synthesizable Verilog to {v_path}")
