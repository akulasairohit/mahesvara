"""
End-to-End 3-Stage Panini Tinanta (Bhvadi Lat Present Tense) Pipeline.

Demonstrates the full stack from a 15-bit Grammar Instruction:
  [root_id: 11 bits | purusa: 2 bits | vacana: 2 bits]
    -> Stage 0: Dhatupatha Root ROM + Adhyaya 1 It-Lopa (1.3.2-1.3.9)
    -> Stage 1: Sapadasaptadhyayi (3.1.68 sap, 7.3.84 guna, 6.1 Svara-Sandhi Core, 7.3.101 dirgha)
    -> Stage 2: Tripadi (8.2.66/8.3.15 visarga + 8.2.39-8.4.55 Hal-Sandhi Core)
    -> Stage 3: Pingala Prosody Core (Laghu/Guru bits)
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple

from dhatupatha_rom import DhatuEntry, DhatupathaROM
from mahesvara_isa import BASE_VISARGA, LEN_LONG, LEN_SHORT, MahesvaraISA
from pingala_core import PingalaProsodyCore
from sandhi_core import BooleanSandhiCore
from tripadi_core import TripadiHalSandhiCore

# Parasmaipada Lat endings (after 3.4.78 + 1.3.3 it-lopa) indexed by [purusa][vacana]
# purusa: 0=Prathama (3rd), 1=Madhyama (2nd), 2=Uttama (1st)
# vacana: 0=Eka (sg), 1=Dvi (du), 2=Bahu (pl)
PARASMAIPADA_LAT = [
    ["ति", "तस्", "अन्ति"],
    ["सि", "थस्", "थ"],
    ["मि", "वस्", "मस्"],
]

# Atmanepada Lat endings (after 3.4.78 + 3.4.79 tita atmanepadanam ter e)
ATMANEPADA_LAT = [
    ["ते", "इते", "अन्ते"],
    ["से", "इथे", "ध्वे"],
    ["ए", "वहे", "महे"],
]


@dataclass(frozen=True)
class TinantaDerivation:
    instruction_15b: int
    root_entry: DhatuEntry
    surface_form: str
    prosody_bits: str
    applied_rules: Tuple[str, ...]


class PaniniTinantaPipeline:
    """End-to-end 3-stage deterministic hardware pipeline for Bhvadi Lat conjugation."""

    def __init__(self) -> None:
        self.isa = MahesvaraISA()
        self.rom = DhatupathaROM(self.isa)
        self.svara_sandhi = BooleanSandhiCore(self.isa)
        self.tripadi = TripadiHalSandhiCore(self.isa)
        self.pingala = PingalaProsodyCore(self.isa)

    @staticmethod
    def pack_instruction(root_id: int, purusa: int, vacana: int) -> int:
        assert 0 <= root_id < 2048
        assert 0 <= purusa <= 2
        assert 0 <= vacana <= 2
        return ((root_id & 0x7FF) << 4) | ((purusa & 0x3) << 2) | (vacana & 0x3)

    @staticmethod
    def unpack_instruction(instr: int) -> Tuple[int, int, int]:
        return (instr >> 4) & 0x7FF, (instr >> 2) & 0x3, instr & 0x3

    def _apply_guna_7_3_84(self, words: List[int]) -> Tuple[List[int], bool]:
        """7.3.84 sarvadhatukardhadhatukayoh: final ik vowel -> guna (इ/ई->ए, उ/ऊ->ओ, ऋ->अर्)."""
        if not words:
            return words, False
        b, _, _, _ = MahesvaraISA.unpack(words[-1])
        if b == 1:    # इ/ई -> ए
            return words[:-1] + [MahesvaraISA.pack(5, LEN_LONG)], True
        if b == 2:    # उ/ऊ -> ओ
            return words[:-1] + [MahesvaraISA.pack(6, LEN_LONG)], True
        if b == 3:    # ऋ/ॠ -> अर् (1.1.51 ur an raparah)
            return words[:-1] + [MahesvaraISA.pack(0, LEN_SHORT), MahesvaraISA.pack(12, LEN_SHORT)], True
        return words, False

    def derive(self, instruction_15b: int, force_atma: bool | None = None) -> TinantaDerivation:
        root_id, purusa, vacana = self.unpack_instruction(instruction_15b)
        entry = self.rom.lookup(root_id)
        rules: List[str] = list(entry.it_tags)

        # Stage 0: Fetch clean root words from ROM + select tin suffix
        stem = list(entry.clean_words)
        use_atma = entry.is_atmanepada if force_atma is None else force_atma
        suffix_str = ATMANEPADA_LAT[purusa][vacana] if use_atma else PARASMAIPADA_LAT[purusa][vacana]
        suffix = self.isa.encode_devanagari(suffix_str, padanta_last=True)

        # Stage 1a: 7.3.84 Guna of final ik vowel (भू->भो, नी->ने)
        stem, did_guna = self._apply_guna_7_3_84(stem)
        if did_guna:
            rules.append("7.3.84:guna")

        # Stage 1b: 3.1.68 kartari sap -> append 'अ' and run Stage 1 Svara-Sandhi Core!
        sap = MahesvaraISA.pack(0, LEN_SHORT)
        rules.append("3.1.68:sap")
        res_sap = self.svara_sandhi.eval_pair(stem[-1], sap)
        if res_sap.rule_fired:
            mid = [res_sap.out0, res_sap.out1, res_sap.out2][: res_sap.out_count]
            stem = stem[:-1] + mid
            rules.append(f"stage1_sandhi:{res_sap.rule_id}")
        else:
            stem = stem + [sap]

        # Stage 1c: Combine thematic 'a'-stem + tin suffix
        #   - 7.3.101 ato dirgho yani: stem-final 'अ' lengthens to 'आ' before यञ् (व/म: मि, वस्, मस्, वहे, महे)
        #   - 6.1.97 ato gune: stem-final 'अ' + 'अ'/'ए' -> 'अ'/'ए' (अन्ति, अन्ते, ए)
        #   - 6.1.87 ad gunah (via Stage 1 Svara-Sandhi Core): 'अ' + 'इ' -> 'ए' (इते -> एते, इथे -> एथे)
        suf0_b, suf0_l, _, _ = MahesvaraISA.unpack(suffix[0])
        if suf0_b in (15, 11):  # म(15) or व(11) in yan
            stem[-1] = MahesvaraISA.pack(0, LEN_LONG)
            rules.append("7.3.101:ato_dirgho_yani")
            combined = stem + suffix
        elif suf0_b in (0, 5):  # अ(0) or ए(5) -> 6.1.97 ato gune (pararupa)
            rules.append("6.1.97:ato_gune")
            combined = stem[:-1] + suffix
        elif suf0_b <= 8:       # Other vowel (e.g. इ in इते/इथे) -> Stage 1 Svara-Sandhi Core!
            res_suf = self.svara_sandhi.eval_pair(stem[-1], suffix[0])
            mid = [res_suf.out0, res_suf.out1, res_suf.out2][: res_suf.out_count]
            combined = stem[:-1] + mid + suffix[1:]
            rules.append(f"stage1_sandhi:{res_suf.rule_id}")
        else:
            combined = stem + suffix

        # Stage 2: Tripadi (8.2.66 sasajuso ruh + 8.3.15 kharavasanayor visarjaniyah: final स् -> ः)
        last_b, _, _, _ = MahesvaraISA.unpack(combined[-1])
        if last_b == 41:  # final स् -> ः
            combined[-1] = MahesvaraISA.pack(BASE_VISARGA)
            rules.append("8.2.66+8.3.15:visarga")

        surface = self.isa.decode_devanagari(combined)

        # Stage 3: Pingala Prosody Core on the final surface stream
        pros = self.pingala.scan_devanagari(surface)
        pros_str = "".join(str(b) for b in pros.bits)

        return TinantaDerivation(
            instruction_15b=instruction_15b,
            root_entry=entry,
            surface_form=surface,
            prosody_bits=pros_str,
            applied_rules=tuple(rules),
        )


if __name__ == "__main__":
    pipe = PaniniTinantaPipeline()
    for raw_root in ("भू", "एधँ", "णीञ्"):
        entry = pipe.rom.find_by_raw(raw_root, gana=1)
        forms = []
        for p in range(3):
            for v in range(3):
                instr = pipe.pack_instruction(entry.root_id, p, v)
                d = pipe.derive(instr)
                forms.append(d.surface_form)
        print(f"{raw_root} (id={entry.root_id}, atma={entry.is_atmanepada}): {', '.join(forms)}")
