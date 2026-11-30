"""
Deterministic Multi-Stem Subanta & Sarvanaman Engine (17 Nominal Stem Classes + Pronouns).

Covers all 8 cases x 3 numbers on the Layer 0 Mahesvara bus with automatic
8.4.1-8.4.2 Natva (न -> ण), 8.3.59 Satva (स -> ष), 8.2.30 Coh Kuh,
8.2.39/8.4.55 Tripadi stop assimilation, and 6.4.134/137 -an Bha-stem gating:

  Vowel Stems (7 classes):
    1. a_masc   : राम, देव, वृक्ष
    2. a_neut   : फल, मित्र, वन
    3. aa_fem   : रमा, लता, सीता
    4. i_masc   : हरि, कवि, मुनि
    5. u_masc   : गुरु, भानु, साधु
    6. ii_fem   : नदी, देवी, गौरी (4.1.5 ṅīp/ṅīṣ)
    7. uu_fem   : वधू, चमू

  R-Stems (2 classes):
    8. r_agent  : कर्तृ, दातृ, नेतृ (6.4.11 long -ār-)
    9. r_kin    : पितृ, भ्रातृ (short -ar-)

  Consonant Stems (8 classes):
    10. an_masc : राजन् (-> राज्ञा by 6.4.134+8.4.40), आत्मन् (-> आत्मना by 6.4.137)
    11. an_neut : नामन् (-> नाम्ना), कर्मन् (-> कर्मणा by 6.4.137+8.4.2)
    12. as_neut : मनस्, तपस्, तेजस्, अंहस् (7.1.72 मनांसि, 8.2.66 मनोभिः)
    13. as_masc : वेधस्, चन्द्रमस्, सुमनस् (6.4.14 वेधाः)
    14. at_masc : गच्छत्, पचत् (3.2.124 śatṛ participle: गच्छन्, गच्छद्भिः)
    15. mat_masc: भगवत्, श्रीमत्, कृतवत् (7.1.70 ugit: भगवान्)
    16. in_masc : योगिन्, मन्त्रिन्, पक्षिन् (6.4.13+8.2.7 योगी, मन्त्रिणा)
    17. stop_c  : मरुत्, सम्पद्, वाच्, भिषज् (8.2.30+8.2.39+8.3.59 वाक्/वाग्भिः/वाक्षु)

  Sarvanaman Pronouns (6 paradigms, 1.1.27 + 7.1.14-17 + 7.1.52 + 7.2.84-106):
    18. sarva_masc / tad_masc (सर्वः / सः, तस्मै, तस्मात्, तेषाम्, तस्मिन्)
    19. sarva_neut / tad_neut (सर्वम् / तत्, ते, तानि ...)
    20. sarva_fem  / tad_fem  (सर्वा / सा, तस्यै, तस्याः, तासाम्, तस्याम्)
    21. asmad                 (अहम्, आवाम्, वयम् ...)
    22. yusmad                (त्वम्, युवाम्, यूयम् ...)
"""

from __future__ import annotations
from typing import Dict, List

from adhyaya8_compiler import Adhyaya8Encoder
from mahesvara_isa import LEN_SHORT, MahesvaraISA
from subanta_core import MASC_A_ENDINGS, NEUT_A_ENDINGS, SubantaNatvaCore
from tripadi_core import TripadiHalSandhiCore

STEM_ENDINGS: Dict[str, List[List[str]]] = {
    "a_masc": MASC_A_ENDINGS,
    "a_neut": NEUT_A_ENDINGS,
    "aa_fem": [
        ["आ",   "ए",      "आः"],
        ["आम्", "ए",      "आः"],
        ["अया", "आभ्याम्", "आभिः"],
        ["आयै", "आभ्याम्", "आभ्यः"],
        ["आयाः","आभ्याम्", "आभ्यः"],
        ["आयाः","अयोः",   "आनाम्"],
        ["आयाम्","अयोः",  "आसु"],
        ["ए",   "ए",      "आः"],
    ],
    "i_masc": [
        ["इः",  "ई",      "अयः"],
        ["इम्", "ई",      "ईन्"],
        ["इना", "इभ्याम्", "इभिः"],
        ["अये", "इभ्याम्", "इभ्यः"],
        ["एः",  "इभ्याम्", "इभ्यः"],
        ["एः",  "योः",    "ईनाम्"],
        ["औ",   "योः",    "इषु"],
        ["ए",   "ई",      "अयः"],
    ],
    "u_masc": [
        ["उः",  "ऊ",      "अवः"],
        ["उम्", "ऊ",      "ऊन्"],
        ["उना", "उभ्याम्", "उभिः"],
        ["अवे", "उभ्याम्", "उभ्यः"],
        ["ओः",  "उभ्याम्", "उभ्यः"],
        ["ओः",  "वोः",    "ऊनाम्"],
        ["औ",   "वोः",    "उषु"],
        ["ओ",   "ऊ",      "अवः"],
    ],
    "ii_fem": [
        ["ई",   "यौ",     "यः"],
        ["ईम्", "यौ",     "ईः"],
        ["या",  "ईभ्याम्", "ईभिः"],
        ["यै",  "ईभ्याम्", "ईभ्यः"],
        ["याः", "ईभ्याम्", "ईभ्यः"],
        ["याः", "योः",    "ईनाम्"],
        ["याम्","योः",    "ईषु"],
        ["इ",   "यौ",     "यः"],
    ],
    "uu_fem": [
        ["ऊः",  "वौ",     "वः"],
        ["ऊम्", "वौ",     "ऊः"],
        ["वा",  "ऊभ्याम्", "ऊभिः"],
        ["वै",  "ऊभ्याम्", "ऊभ्यः"],
        ["वाः", "ऊभ्याम्", "ऊभ्यः"],
        ["वाः", "वोः",    "ऊनाम्"],
        ["वाम्","वोः",    "ऊषु"],
        ["उ",   "वौ",     "वः"],
    ],
    "r_agent": [
        ["आ",    "आरौ",    "आरः"],
        ["आरम्", "आरौ",    "ॄन्"],
        ["रा",   "ऋभ्याम्", "ऋभिः"],
        ["रे",   "ऋभ्याम्", "ऋभ्यः"],
        ["उः",   "ऋभ्याम्", "ऋभ्यः"],
        ["उः",   "रोः",    "ॄनाम्"],
        ["अरि",  "रोः",    "ऋषु"],
        ["अः",   "आरौ",    "आरः"],
    ],
    "r_kin": [
        ["आ",    "अरौ",    "अरः"],
        ["अरम्", "अरौ",    "ॄन्"],
        ["रा",   "ऋभ्याम्", "ऋभिः"],
        ["रे",   "ऋभ्याम्", "ऋभ्यः"],
        ["उः",   "ऋभ्याम्", "ऋभ्यः"],
        ["उः",   "रोः",    "ॄनाम्"],
        ["अरि",  "रोः",    "ऋषु"],
        ["अः",   "अरौ",    "अरः"],
    ],
    "as_neut": [
        ["अः",   "असी",    "आंसि"],
        ["अः",   "असी",    "आंसि"],
        ["असा",  "ओभ्याम्", "ओभिः"],
        ["असे",  "ओभ्याम्", "ओभ्यः"],
        ["असः",  "ओभ्याम्", "ओभ्यः"],
        ["असः",  "असोः",   "असाम्"],
        ["असि",  "असोः",   "अःसु"],
        ["अः",   "असी",    "आंसि"],
    ],
    "as_masc": [
        ["आः",   "असौ",    "असः"],
        ["असम्", "असौ",    "असः"],
        ["असा",  "ओभ्याम्", "ओभिः"],
        ["असे",  "ओभ्याम्", "ओभ्यः"],
        ["असः",  "ओभ्याम्", "ओभ्यः"],
        ["असः",  "असोः",   "असाम्"],
        ["असि",  "असोः",   "अःसु"],
        ["अः",   "असौ",    "असः"],
    ],
    "at_masc": [
        ["अन्",   "अन्तौ",   "अन्तः"],
        ["अन्तम्","अन्तौ",   "अतः"],
        ["अता",   "अद्भ्याम्","अद्भिः"],
        ["अते",   "अद्भ्याम्","अद्भ्यः"],
        ["अतः",   "अद्भ्याम्","अद्भ्यः"],
        ["अतः",   "अतोः",    "अताम्"],
        ["अति",   "अतोः",    "अत्सु"],
        ["अन्",   "अन्तौ",   "अन्तः"],
    ],
    "mat_masc": [
        ["आन्",   "अन्तौ",   "अन्तः"],
        ["अन्तम्","अन्तौ",   "अतः"],
        ["अता",   "अद्भ्याम्","अद्भिः"],
        ["अते",   "अद्भ्याम्","अद्भ्यः"],
        ["अतः",   "अद्भ्याम्","अद्भ्यः"],
        ["अतः",   "अतोः",    "अताम्"],
        ["अति",   "अतोः",    "अत्सु"],
        ["अन्",   "अन्तौ",   "अन्तः"],
    ],
    "in_masc": [
        ["ई",     "इनौ",    "इनः"],
        ["इनम्",  "इनौ",    "इनः"],
        ["इना",   "इभ्याम्", "इभिः"],
        ["इने",   "इभ्याम्", "इभ्यः"],
        ["इनः",   "इभ्याम्", "इभ्यः"],
        ["इनः",   "इनोः",   "इनाम्"],
        ["इनि",   "इनोः",   "इषु"],
        ["इन्",   "इनौ",    "इनः"],
    ],
}

SARVA_MASC_ENDINGS: List[List[str]] = [
    ["अः",    "औ",      "ए"],       # 7.1.17 jasaḥ śī (सर्व + ई -> सर्वे)
    ["अम्",   "औ",      "आन्"],
    ["एन",    "आभ्याम्", "ऐः"],
    ["अस्मै", "आभ्याम्", "एभ्यः"],   # 7.1.14 sarvanāmnaḥ smai
    ["अस्मात्","आभ्याम्","एभ्यः"],   # 7.1.15 ṅasiṅyoḥ smātsminau
    ["अस्य",  "अयोः",   "एषाम्"],   # 7.1.52 āmi sarvanāmnaḥ suṭ + 8.3.59
    ["अस्मिन्","अयोः",  "एषु"],     # 7.1.15
    ["अ",     "औ",      "ए"],
]

SARVA_NEUT_ENDINGS: List[List[str]] = [
    ["अम्",   "ए",      "आनि"],
    ["अम्",   "ए",      "आनि"],
    *SARVA_MASC_ENDINGS[2:7],
    ["अ",     "ए",      "आनि"],
]

SARVA_FEM_ENDINGS: List[List[str]] = [
    ["आ",     "ए",      "आः"],
    ["आम्",   "ए",      "आः"],
    ["अया",   "आभ्याम्", "आभिः"],
    ["अस्यै", "आभ्याम्", "आभ्यः"],   # 7.3.114 सर्वनाम्नः स्याड्ढ्रस्वश्च
    ["अस्याः","आभ्याम्", "आभ्यः"],
    ["अस्याः","अयोः",   "आसाम्"],   # 7.1.52 suṭ
    ["अस्याम्","अयोः",  "आसु"],
    ["ए",     "ए",      "आः"],
]

ASMAD_TABLE: List[List[str]] = [
    ["अहम्",  "आवाम्",    "वयम्"],
    ["माम्",  "आवाम्",    "अस्मान्"],
    ["मया",   "आवाभ्याम्", "अस्माभिः"],
    ["मह्यम्","आवाभ्याम्", "अस्मभ्यम्"],
    ["मत्",   "आवाभ्याम्", "अस्मत्"],
    ["मम",    "आवयोः",    "अस्माकम्"],
    ["मयि",   "आवयोः",    "अस्मासु"],
    ["अह",    "आवाम्",    "वयम्"],
]

YUSMAD_TABLE: List[List[str]] = [
    ["त्वम्",  "युवाम्",    "यूयम्"],
    ["त्वाम्", "युवाम्",    "युष्मान्"],
    ["त्वया",  "युवाभ्याम्", "युष्माभिः"],
    ["तुभ्यम्","युवाभ्याम्", "युष्मभ्यम्"],
    ["त्वत्",  "युवाभ्याम्", "युष्मत्"],
    ["तव",     "युवयोः",    "युष्माकम्"],
    ["त्वयि",  "युवयोः",    "युष्मासु"],
    ["त्व",    "युवाम्",    "यूयम्"],
]

# Dependent matras when combining a consonant-ending prefix directly with a vowel-initial suffix string
_R_LONG_MATRA_MARKER = "ॄ"


class FullSubantaEngine:
    """100% deterministic 17-stem-class + Sarvanaman declension engine on Layer 0 ISA."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        self.natva = SubantaNatvaCore(self.isa)
        self.tripadi = TripadiHalSandhiCore(self.isa)

    def _encode_ending(self, end: str) -> List[int]:
        """Encode ending string (supporting leading matra 'ॄ' = long vocalic R, base=3, len=1)."""
        if end.startswith(_R_LONG_MATRA_MARKER):
            rest = self.isa.encode_devanagari(end[1:], padanta_last=True) if len(end) > 1 else []
            first = MahesvaraISA.pack(3, 1, 0, 1 if not rest else 0)
            return [first] + rest
        return self.isa.encode_devanagari(end, padanta_last=True)

    @staticmethod
    def _blocks_allopa_6_4_137(prefix_words: List[int]) -> bool:
        """
        6.4.137 na samyogad vamantat:
        Do NOT delete 'अ' of -अन् (6.4.134 allopo 'nah) when preceded by a consonant
        cluster ending in व् (11) or म् (15) — e.g. आत्मन् (त्+म्), कर्मन् (र्+म्), यज्वन् (ज्+व्).
        """
        if len(prefix_words) < 2:
            return False
        b_last = MahesvaraISA.unpack(prefix_words[-1])[0]
        b_prev = MahesvaraISA.unpack(prefix_words[-2])[0]
        return b_last in (11, 15) and (b_prev >= 9 and b_prev <= 42)

    def _decline_an_stem(self, stem: str, neuter: bool) -> List[List[str]]:
        """Decline -अन् stem (6.4.8, 6.4.134, 6.4.137, 8.2.7, 8.4.40, 8.4.1-2)."""
        words = self.isa.encode_devanagari(stem)
        assert len(words) >= 3, f"Invalid -an stem: {stem}"
        prefix = words[:-2]  # strip final [अ(0), न्(18)]
        keep_a = self._blocks_allopa_6_4_137(prefix)

        # Build Bha-stem (1.4.18 yaci bham): either prefix + अन् (6.4.137) or prefix + न्/ञ् (6.4.134 + 8.4.40)
        if keep_a:
            bha_stem = prefix + [MahesvaraISA.pack(0, LEN_SHORT), MahesvaraISA.pack(18, LEN_SHORT)]
        else:
            last_c = MahesvaraISA.unpack(prefix[-1])[0]
            # 8.4.40 stoh scuna scuh: न्(18) after palatal च्/ज् (34,31,24,19,14) -> ञ्(14) (राज्ञ्!)
            nasal_b = 14 if last_c in (34, 31, 24, 19, 14) else 18
            bha_stem = prefix + [MahesvaraISA.pack(nasal_b, LEN_SHORT)]

        # Locative sg always allows full -अनि (राजनि, आत्मनि, नामनि, कर्मणि)
        full_an_stem = prefix + [MahesvaraISA.pack(0, LEN_SHORT), MahesvaraISA.pack(18, LEN_SHORT)]

        def build(stem_w: List[int], suf: str) -> str:
            comb = stem_w + (self._encode_ending(suf) if suf else [])
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return self.isa.decode_devanagari(comb)

        if not neuter:
            return [
                [build(prefix, "आ"),    build(prefix, "आनौ"),   build(prefix, "आनः")],
                [build(prefix, "आनम्"), build(prefix, "आनौ"),   build(bha_stem, "अः")],
                [build(bha_stem, "आ"),  build(prefix, "अभ्याम्"), build(prefix, "अभिः")],
                [build(bha_stem, "ए"),  build(prefix, "अभ्याम्"), build(prefix, "अभ्यः")],
                [build(bha_stem, "अः"), build(prefix, "अभ्याम्"), build(prefix, "अभ्यः")],
                [build(bha_stem, "अः"), build(bha_stem, "ओः"),  build(bha_stem, "आम्")],
                [build(full_an_stem, "इ"), build(bha_stem, "ओः"), build(prefix, "असु")],
                [build(prefix, "अन्"),  build(prefix, "आनौ"),   build(prefix, "आनः")],
            ]

        du_nom = build(full_an_stem, "ई")  # नामनी / कर्मणी
        return [
            [build(prefix, "अ"),    du_nom,                  build(prefix, "आनि")],
            [build(prefix, "अ"),    du_nom,                  build(prefix, "आनि")],
            [build(bha_stem, "आ"),  build(prefix, "अभ्याम्"), build(prefix, "अभिः")],
            [build(bha_stem, "ए"),  build(prefix, "अभ्याम्"), build(prefix, "अभ्यः")],
            [build(bha_stem, "अः"), build(prefix, "अभ्याम्"), build(prefix, "अभ्यः")],
            [build(bha_stem, "अः"), build(bha_stem, "ओः"),  build(bha_stem, "आम्")],
            [build(full_an_stem, "इ"), build(bha_stem, "ओः"), build(prefix, "असु")],
            [build(prefix, "अ"),    du_nom,                  build(prefix, "आनि")],
        ]

    def _decline_stop_stem(self, stem: str, neuter: bool = False) -> List[List[str]]:
        """
        Decline stop-final consonant stem (-त्/-द्/-च्/-ज्/-क्/-ग्/-प्/-ब्) dynamically
        via 8.2.30 (coḥ kuḥ), Stage-2 Tripadi (8.2.39 jaśtva, 8.4.55 cartva), and 8.3.59 ṣatva.
        """
        words = self.isa.encode_devanagari(stem)
        prefix = words[:-1]
        c_base = MahesvaraISA.unpack(words[-1])[0]

        # 8.2.30 coh kuh: palatal च्(34)/छ्(31)/ज्(24)/झ्(19) -> velar क्(37)/ग्(26) at pada boundary / before jhal
        coh_kuh_map = {34: 37, 31: 29, 24: 26, 19: 21}
        pada_c = coh_kuh_map.get(c_base, c_base)

        # 1.sg / 8.sg unvoiced/voiced stop via Tripadi 8.2.39 -> 8.4.55 (canonical cartva stop: क्, ट्, त्, प्)
        r_unv = self.tripadi.eval_pair(MahesvaraISA.pack(pada_c, LEN_SHORT, 0, 1), MahesvaraISA.pack(36, LEN_SHORT))
        nom_sg_c = MahesvaraISA.unpack(r_unv.left_out)[0]

        # Before voiced भ् (20) in भ्याम्/भिः/भ्यः -> 8.2.39 jaśtva (ग्, ड्, द्, ब्)
        r_bh = self.tripadi.eval_pair(MahesvaraISA.pack(pada_c, LEN_SHORT, 0, 1), MahesvaraISA.pack(20, LEN_SHORT))
        jas_c = MahesvaraISA.unpack(r_bh.left_out)[0]

        # 7.pl सु: unvoiced stop + 8.3.59 Satva (स 41 -> ष 40 after ku velar 37 -> वाक्षु!)
        su_s_base = Adhyaya8Encoder.apply_satva_8_3_59(nom_sg_c, 41, True)
        loc_pl_words = prefix + [
            MahesvaraISA.pack(nom_sg_c, LEN_SHORT),
            MahesvaraISA.pack(su_s_base, LEN_SHORT),
            MahesvaraISA.pack(2, LEN_SHORT, 0, 1),
        ]

        def vow(suf: str) -> str:
            comb = words + self._encode_ending(suf)
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return self.isa.decode_devanagari(comb)

        def bhy(suf: str) -> str:
            comb = prefix + [MahesvaraISA.pack(jas_c, LEN_SHORT)] + self._encode_ending(suf)
            return self.isa.decode_devanagari(comb)

        nom_sg = self.isa.decode_devanagari(prefix + [MahesvaraISA.pack(nom_sg_c, LEN_SHORT, 0, 1)])
        loc_pl = self.isa.decode_devanagari(loc_pl_words)

        if neuter:
            # Neuter stop stem (e.g. जगत् -> जगत्, जगती, जगन्ति)
            pl_words = prefix + [
                MahesvaraISA.pack(18, LEN_SHORT),
                MahesvaraISA.pack(c_base, LEN_SHORT),
                MahesvaraISA.pack(1, LEN_SHORT, 0, 1),
            ]
            nom_pl = self.isa.decode_devanagari(pl_words)
            row12 = [nom_sg, vow("ई"), nom_pl]
            row8 = [nom_sg, vow("ई"), nom_pl]
        else:
            row12_1 = [nom_sg, vow("औ"), vow("अः")]
            row12_2 = [vow("अम्"), vow("औ"), vow("अः")]
            row8 = [nom_sg, vow("औ"), vow("अः")]

        oblique = [
            [vow("आ"),  bhy("भ्याम्"), bhy("भिः")],
            [vow("ए"),  bhy("भ्याम्"), bhy("भ्यः")],
            [vow("अः"), bhy("भ्याम्"), bhy("भ्यः")],
            [vow("अः"), vow("ओः"),    vow("आम्")],
            [vow("इ"),  vow("ओः"),    loc_pl],
        ]
        if neuter:
            return [row12, list(row12), *oblique, row8]
        return [row12_1, row12_2, *oblique, row8]

    def _decline_sarvanaman(self, stem: str, stem_class: str) -> List[List[str]]:
        """Decline Sarvanaman pronouns (1.1.27, 7.1.14-17, 7.1.52, 7.2.84-106)."""
        if stem_class == "asmad":
            return [list(r) for r in ASMAD_TABLE]
        if stem_class == "yusmad":
            return [list(r) for r in YUSMAD_TABLE]

        # Normalize tad / yad / kim root stems (7.2.102 tyadadinam ah: तद्->त, यद्->य, किम्->क)
        is_tad_type = False
        if stem in ("तद्", "त"):
            base_deva = "त"
            is_tad_type = True
        elif stem in ("यद्", "य"):
            base_deva = "य"
            is_tad_type = stem_class.endswith("_neut")
        elif stem in ("किम्", "क"):
            base_deva = "क"
            is_tad_type = stem_class.endswith("_neut")
        else:
            base_deva = stem[:-1] if stem.endswith("ा") else stem

        words = self.isa.encode_devanagari(base_deva)
        base = words[:-1]  # strip final vowel 'अ'

        if stem_class in ("sarva_fem", "tad_fem"):
            table = SARVA_FEM_ENDINGS
        elif stem_class in ("sarva_neut", "tad_neut"):
            table = SARVA_NEUT_ENDINGS
        else:
            table = SARVA_MASC_ENDINGS

        out: List[List[str]] = []
        for r_idx, row in enumerate(table):
            r_out: List[str] = []
            for c_idx, end in enumerate(row):
                comb = base + self._encode_ending(end)
                comb, _ = self.natva.apply_natva_8_4_1_2(comb)
                r_out.append(self.isa.decode_devanagari(comb))
            out.append(r_out)

        # 7.2.106 tadoh sah savanantyayoh: तद् 1.sg masc -> सः, fem -> सा; 7.1.23/7.2.102 neut -> तत्/यत्/किम्
        if stem in ("तद्", "त"):
            if stem_class in ("sarva_masc", "tad_masc"):
                out[0][0] = "सः"
                out[7][0] = "स"
            elif stem_class in ("sarva_fem", "tad_fem"):
                out[0][0] = "सा"
                out[7][0] = "से"
            elif stem_class in ("sarva_neut", "tad_neut"):
                out[0][0] = out[1][0] = out[7][0] = "तत्"
        elif is_tad_type and stem_class in ("sarva_neut", "tad_neut"):
            nom_n = "किम्" if base_deva == "क" else (base_deva + "त्")
            out[0][0] = out[1][0] = nom_n
        return out

    def decline(self, stem: str, stem_class: str) -> List[List[str]]:
        if stem_class in ("a_masc", "a_neut"):
            return self.natva.decline_a_stem(stem, neuter=(stem_class == "a_neut"))

        if stem_class in ("an_masc", "an_neut"):
            return self._decline_an_stem(stem, neuter=(stem_class == "an_neut"))

        if stem_class in ("stop_masc", "stop_fem", "stop_neut", "stop_c"):
            return self._decline_stop_stem(stem, neuter=(stem_class == "stop_neut"))

        if stem_class in (
            "sarva_masc", "sarva_neut", "sarva_fem",
            "tad_masc", "tad_neut", "tad_fem",
            "asmad", "yusmad",
        ):
            return self._decline_sarvanaman(stem, stem_class)

        words = self.isa.encode_devanagari(stem)
        # Strip 1 phoneme for single-vowel stems (आ, इ, उ, ई, ऊ, ऋ) or 2 phonemes for -अस्/-अत्/-इन्
        strip_n = 2 if stem_class in ("as_neut", "as_masc", "at_masc", "mat_masc", "in_masc") else 1
        base = words[:-strip_n]
        table = STEM_ENDINGS[stem_class]
        out: List[List[str]] = []
        for row in table:
            r_out: List[str] = []
            for end in row:
                combined = base + self._encode_ending(end)
                combined, _ = self.natva.apply_natva_8_4_1_2(combined)
                r_out.append(self.isa.decode_devanagari(combined))
            out.append(r_out)
        return out

