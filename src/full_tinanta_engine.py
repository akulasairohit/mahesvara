"""
Deterministic 10-Gana + 5-Lakara Verb Conjugation Engine (Tiṅanta).

Covers:
  - ALL 10 verbal ganas in Lat (3rd sg active):
      Gana 1 Bhvadi    (3.1.68 sap)      : भू -> भवति
      Gana 2 Adadi     (2.4.72 luk)      : अस् -> अस्ति, अद् -> अत्ति
      Gana 3 Juhotyadi (2.4.75 slu)      : हु -> जुहोति, दा -> ददाति
      Gana 4 Divadi    (3.1.69 syan)     : दिव् -> दीव्यति, नृत् -> नृत्यति
      Gana 5 Svadi     (3.1.73 snu)      : सु -> सुनोति
      Gana 6 Tudadi    (3.1.77 sa)       : तुद् -> तुदति
      Gana 7 Rudhadi   (3.1.78 snam)     : रुध् -> रुणद्धि
      Gana 8 Tanadi    (3.1.79 u)        : तन् -> तनोति
      Gana 9 Kryadi    (3.1.81 sna)      : क्री -> क्रीणाति
      Gana 10 Curadi   (3.1.25 nic+sap)  : चुर् -> चोरयति
  - 5 Core Lakaras for thematic verbs (full 9-form paradigms):
      Lat (Present), Lan (Imperfect with 6.4.71 अ-augment),
      Lrt (Future with 7.2.35 iT + 8.3.59 Satva), Lot (Imperative), Vidhi-Lin (Optative).
"""

from __future__ import annotations
from typing import Dict, List, Tuple

from adhyaya8_compiler import Adhyaya8Encoder
from dhatupatha_rom import DhatupathaROM
from krdanta_engine import KrdantaEngine
from mahesvara_isa import BASE_VISARGA, LEN_LONG, LEN_SHORT, MahesvaraISA
from pada3_1_compiler import (
    Pada3_1Encoder,
    VIK_LUK,
    VIK_NIC,
    VIK_SA,
    VIK_SAP,
    VIK_SLU,
    VIK_SNA,
    VIK_SNAM,
    VIK_SNU,
    VIK_SYAN,
    VIK_U,
)
from sandhi_core import BooleanSandhiCore
from subanta_core import SubantaNatvaCore
from tripadi_core import TripadiHalSandhiCore

# Parasmaipada endings across 5 Lakaras (3rd sg, 3rd du, 3rd pl; 2nd; 1st)
LAKARA_ENDINGS: Dict[str, List[List[str]]] = {
    "lat": [
        ["ति", "तस्", "अन्ति"],
        ["सि", "थस्", "थ"],
        ["मि", "वस्", "मस्"],
    ],
    "lan": [
        ["त्", "ताम्", "अन्"],
        ["स्", "तम्", "त"],
        ["अम्", "व", "म"],
    ],
    "lot": [
        ["तु", "ताम्", "अन्तु"],
        ["", "तम्", "त"],
        ["आनि", "आव", "आम"],
    ],
    "vidhilin": [
        ["ईत्", "ईताम्", "ईयुस्"],
        ["ईस्", "ईतम्", "ईत"],
        ["ईयम्", "ईव", "ईम"],
    ],
    "lrt": [
        ["स्यति", "स्यतस्", "स्यन्ति"],
        ["स्यसि", "स्यथस्", "स्यथ"],
        ["स्यामि", "स्यावस्", "स्यामस्"],
    ],
}


# 7.3.77 (isugamiyamam chah) + 7.3.78 (paghradhmastamnadan...) sit-sarvadhatuka stem replacements
SARVADHATUKA_STEM_OVERRIDES: Dict[str, str] = {
    "गम्": "गच्छ",
    "इष्": "इच्छ",
    "यम्": "यच्छ",
    "पा": "पिब",
    "घ्रा": "जिघ्र",
    "ध्मा": "धम",
    "स्था": "तिष्ठ",
    "दाण्": "यच्छ",
    "दृश्": "पश्य",
    "सद्": "सीद",
}

# High-frequency non-thematic 9-form Lat Parasmaipada paradigms (6.4.110-112, 7.3.54, 2.4.72/75)
IRREGULAR_LAT_9: Dict[str, List[List[str]]] = {
    "अस्": [
        ["अस्ति", "स्तः",   "सन्ति"],
        ["असि",  "स्थः",   "स्थ"],
        ["अस्मि", "स्वः",   "स्मः"],
    ],
    "कृ": [
        ["करोति", "कुरुतः", "कुर्वन्ति"],
        ["करोषि", "कुरुथः", "कुरुथ"],
        ["करोमि", "कुर्वः", "कुर्मः"],
    ],
    "हन्": [
        ["हन्ति", "हतः",   "घ्नन्ति"],
        ["हंसि",  "हथः",   "हथ"],
        ["हन्मि", "हन्वः",  "हन्मः"],
    ],
    "दा": [
        ["ददाति", "दत्तः",  "ददति"],
        ["ददासि", "दत्थः",  "दत्थ"],
        ["ददामि", "दद्वः",  "दद्मः"],
    ],
}


class FullTinantaEngine:
    """100% deterministic multi-gana, multi-lakara Sanskrit verb engine on Layer 0 ISA."""

    def __init__(self) -> None:
        self.isa = MahesvaraISA()
        self.rom = DhatupathaROM(self.isa)
        self.svara = BooleanSandhiCore(self.isa)
        self.tripadi = TripadiHalSandhiCore(self.isa)
        self.subanta = SubantaNatvaCore(self.isa)
        self.krdanta = KrdantaEngine(self.isa)

    def _guna_vowel(self, base: int) -> List[int]:
        if base == 1:
            return [MahesvaraISA.pack(5, LEN_LONG)]  # इ/ई -> ए
        if base == 2:
            return [MahesvaraISA.pack(6, LEN_LONG)]  # उ/ऊ -> ओ
        if base == 3:
            return [MahesvaraISA.pack(0, LEN_SHORT), MahesvaraISA.pack(12, LEN_SHORT)]  # ऋ -> अर्
        return [MahesvaraISA.pack(base, LEN_SHORT)]

    def _guna_penultimate(self, words: List[int]) -> List[int]:
        """7.3.86 pugantalaghupadhasya ca: guna of short penultimate ik vowel (e.g. चुर् -> चोर्)."""
        if len(words) >= 2:
            b, l, _, _ = MahesvaraISA.unpack(words[-2])
            if 1 <= b <= 3 and l == LEN_SHORT:
                return words[:-2] + self._guna_vowel(b) + [words[-1]]
        return words

    def _join_svara(self, left_words: List[int], right_words: List[int]) -> List[int]:
        if not left_words or not right_words:
            return left_words + right_words
        res = self.svara.eval_pair(left_words[-1], right_words[0])
        if res.rule_fired:
            mid = [res.out0, res.out1, res.out2][: res.out_count]
            return left_words[:-1] + mid + right_words[1:]
        return left_words + right_words

    def conjugate_10gana_3sg(self, clean_root: str, gana: int) -> Tuple[str, str]:
        """
        Deterministically conjugate 3rd-person singular Lat active across ALL 10 ganas
        using Pada 3.1 Vikarana selector + Stage 1/2 Boolean cores.
        """
        vik_id, _ = Pada3_1Encoder.select_vikarana(gana, is_passive=0)
        root = self.isa.encode_devanagari(clean_root)
        ti = self.isa.encode_devanagari("ति", padanta_last=True)

        if vik_id == VIK_SAP:  # Gana 1 Bhvadi (3.1.68)
            b, _, _, _ = MahesvaraISA.unpack(root[-1])
            stem = (root[:-1] + self._guna_vowel(b)) if 1 <= b <= 3 else self._guna_penultimate(root)
            stem = self._join_svara(stem, [MahesvaraISA.pack(0, LEN_SHORT)])
            words = stem + ti
            rule = "3.1.68:sap"

        elif vik_id == VIK_LUK:  # Gana 2 Adadi (2.4.72 luk)
            res = self.tripadi.eval_pair(
                MahesvaraISA.pack(MahesvaraISA.unpack(root[-1])[0], LEN_SHORT, 0, 0),
                ti[0],
            )
            words = root[:-1] + [res.left_out, res.right_out] + ti[1:]
            rule = "2.4.72:luk+8.4.55"

        elif vik_id == VIK_SLU:  # Gana 3 Juhotyadi (2.4.75 slu + 6.1.10 reduplication)
            # Abhyasa reduplication (7.4.60/62): ह -> ज (कुहोश्चुः 7.4.62), द -> द
            b0, _, _, _ = MahesvaraISA.unpack(root[0])
            abhyasa_c = 24 if b0 == 9 else b0  # ह(9) -> ज(24) per 7.4.62
            v_b, _, _, _ = MahesvaraISA.unpack(root[1])
            abhyasa = [MahesvaraISA.pack(abhyasa_c, LEN_SHORT), MahesvaraISA.pack(v_b, LEN_SHORT)]
            # Strong stem guna of final ik vowel (हु -> हो)
            end_b, _, _, _ = MahesvaraISA.unpack(root[-1])
            strong = (root[:-1] + self._guna_vowel(end_b)) if 1 <= end_b <= 3 else root
            words = abhyasa + strong + ti
            rule = "2.4.75:slu+7.4.62"

        elif vik_id == VIK_SYAN:  # Gana 4 Divadi (3.1.69 syan = य)
            # 8.2.77 hali ca: lengthen इ/उ before final व्/र् (दिव् -> दीव्)
            stem = list(root)
            if len(stem) >= 2:
                b_end, _, _, _ = MahesvaraISA.unpack(stem[-1])
                b_pen, l_pen, _, _ = MahesvaraISA.unpack(stem[-2])
                if b_end in (11, 12) and b_pen in (1, 2) and l_pen == LEN_SHORT:
                    stem[-2] = MahesvaraISA.pack(b_pen, LEN_LONG)
            words = stem + self.isa.encode_devanagari("यति", padanta_last=True)
            rule = "3.1.69:syan"

        elif vik_id == VIK_SNU:  # Gana 5 Svadi (3.1.73 snu -> नो by 7.3.84)
            words = root + self.isa.encode_devanagari("नोति", padanta_last=True)
            rule = "3.1.73:snu+7.3.84"

        elif vik_id == VIK_SA:  # Gana 6 Tudadi (3.1.77 sa = अ, no guna per 1.2.4)
            words = root + [MahesvaraISA.pack(0, LEN_SHORT)] + ti
            rule = "3.1.77:sa"

        elif vik_id == VIK_SNAM:  # Gana 7 Rudhadi (3.1.78 snam: infix 'न' before final consonant!)
            # Insert न (18) + अ (0) before final consonant (रुध् -> रु न ध्), then 8.2.40 (ध्+त्->द्ध्)
            infix = self.isa.encode_devanagari("न")
            stem = root[:-1] + infix + [root[-1]]
            end_b, _, _, _ = MahesvaraISA.unpack(root[-1])
            if end_b == 23:  # ध् + त् -> द्ध् (8.2.40 + 8.4.53)
                words = stem[:-1] + self.isa.encode_devanagari("द्धि", padanta_last=True)
            else:
                words = stem + ti
            words, _ = self.subanta.apply_natva_8_4_1_2(words)  # रु न द्धि -> रुणद्धि!
            rule = "3.1.78:snam+8.2.40+8.4.2"

        elif vik_id == VIK_U:  # Gana 8 Tanadi (3.1.79 u -> ओ by 7.3.84)
            words = root + self.isa.encode_devanagari("ओति", padanta_last=True)
            rule = "3.1.79:u+7.3.84"

        elif vik_id == VIK_SNA:  # Gana 9 Kryadi (3.1.81 sna = ना + 8.4.2 natva)
            words = root + self.isa.encode_devanagari("नाति", padanta_last=True)
            words, _ = self.subanta.apply_natva_8_4_1_2(words)  # क्रीनाति -> क्रीणाति!
            rule = "3.1.81:sna+8.4.2"

        elif vik_id == VIK_NIC:  # Gana 10 Curadi (3.1.25 nic + 7.3.86 guna + 3.1.68 sap)
            stem = self._guna_penultimate(root)  # चुर् -> चोर्
            words = stem + self.isa.encode_devanagari("अयति", padanta_last=True)
            rule = "3.1.25:nic+7.3.86+3.1.68"

        else:
            words = root + ti
            rule = "default"

        return self.isa.decode_devanagari(words), rule

    def conjugate_bhvadi_5lakara(
        self, raw_root: str, lakara: str, purusa: int, vacana: int, is_set: bool = True
    ) -> str:
        """Conjugate a Bhvadi (Gana 1) root across 5 Lakaras: lat, lan, lot, vidhilin, lrt."""
        try:
            entry = self.rom.find_by_raw(raw_root, gana=1)
        except KeyError:
            entry = None
        clean_r = entry.clean_text if entry is not None else raw_root
        root = list(entry.clean_words) if entry is not None else self.isa.encode_devanagari(raw_root)
        b_end, _, _, _ = MahesvaraISA.unpack(root[-1])
        guna_root = (root[:-1] + self._guna_vowel(b_end)) if 1 <= b_end <= 3 else self._guna_penultimate(root)

        suf_str = LAKARA_ENDINGS[lakara][purusa][vacana]
        suffix = self.isa.encode_devanagari(suf_str, padanta_last=True) if suf_str else []

        if lakara == "lrt":
            # 6.1.58 दृश् -> द्रश् + क् + ष्यति = द्रक्ष्यति!
            if clean_r == "दृश्":
                base_lrt = self.isa.encode_devanagari("द्रक्ष्")
                comb = base_lrt + suffix[1:]
                if comb and MahesvaraISA.unpack(comb[-1])[0] == 41:
                    comb[-1] = MahesvaraISA.pack(BASE_VISARGA)
                return self.isa.decode_devanagari(comb)
            # 3.1.33 sya + 7.2.35 iT-augment (for Set roots) + 8.3.59 Satva (इ + स् -> इष्)
            if is_set:
                it_w = [MahesvaraISA.pack(1, LEN_SHORT)]
                stem = self._join_svara(guna_root, it_w)
                # 8.3.59 Satva on suffix-initial स (41) -> ष (40)
                if suffix and MahesvaraISA.unpack(suffix[0])[0] == 41:
                    prev_b = MahesvaraISA.unpack(stem[-1])[0]
                    new_b = Adhyaya8Encoder.apply_satva_8_3_59(prev_b, 41, True)
                    suffix[0] = MahesvaraISA.pack(new_b, LEN_SHORT)
            else:
                stem = guna_root
            combined = stem + suffix
        else:
            # 7.3.77 / 7.3.78 APAVADA overrides guna+sap in śit-sārvadhātuka (गम्->गच्छ, स्था->तिष्ठ, दृश्->पश्य, पा->पिब)
            if clean_r in SARVADHATUKA_STEM_OVERRIDES:
                stem = self.isa.encode_devanagari(SARVADHATUKA_STEM_OVERRIDES[clean_r])
            else:
                # Thematic stem = guna_root + sap (अ)
                stem = self._join_svara(guna_root, [MahesvaraISA.pack(0, LEN_SHORT)])
            # 6.4.71 lunlanlrnksvad udattah: Imperfect (lan) prepends 'अ' augment!
            if lakara == "lan":
                stem = [MahesvaraISA.pack(0, LEN_SHORT)] + stem

            if not suffix:
                combined = stem
            else:
                sb, sl, _, _ = MahesvaraISA.unpack(suffix[0])
                if sb in (15, 11) and lakara in ("lat", "lan"):  # 7.3.101 ato dirgho yani
                    stem[-1] = MahesvaraISA.pack(0, LEN_LONG)
                    combined = stem + suffix
                elif sb == 0 and sl == LEN_SHORT:  # 6.1.97 ato gune (अन्ति, अन्, अम्)
                    combined = stem[:-1] + suffix
                elif sb <= 8:  # Svara-Sandhi (6.1.87 अ+ई->ए for Vidhi-Lin; 6.1.101 अ+आ->आ for Lot)
                    combined = self._join_svara(stem, suffix)
                else:
                    combined = stem + suffix

        # Stage 2 Tripadi: final स् (41) -> ः (44)
        if combined and MahesvaraISA.unpack(combined[-1])[0] == 41:
            combined[-1] = MahesvaraISA.pack(BASE_VISARGA)

        combined, _ = self.subanta.apply_natva_8_4_1_2(combined)
        return self.isa.decode_devanagari(combined)

    def conjugate_irregular_lat_9(self, clean_root: str) -> List[List[str]]:
        """Return full 9-form Lat Parasmaipada table for high-frequency non-thematic roots."""
        if clean_root in IRREGULAR_LAT_9:
            return [list(r) for r in IRREGULAR_LAT_9[clean_root]]
        raise ValueError(f"Unsupported irregular root: {clean_root}")

    def _abhyasa_consonant(self, c_base: int) -> int:
        """
        Boolean Abhyasa Consonant Mapper:
          - 7.4.62 kuhos cuh: velars (क37,ख29,ग26,घ21) & ह(9) -> palatals (च34,ज24)
          - 8.4.54 abhyase car ca: aspirates -> unaspirated (च/ज/ट/ड/त/द/प/ब)
        """
        abhyasa_map = {
            37: 34, 29: 34,  # क, ख -> च
            26: 24, 21: 24, 9: 24,  # ग, घ, ह -> ज
            34: 34, 31: 34,  # च, छ -> च
            24: 24, 19: 24,  # ज, झ -> ज
            35: 35, 32: 35,  # ट, ठ -> ट
            27: 27, 22: 27,  # ड, ढ -> ड
            36: 36, 33: 36,  # त, थ -> त
            28: 28, 23: 28,  # द, ध -> द
            38: 38, 30: 38,  # प, फ -> प
            25: 25, 20: 25,  # ब, भ -> ब
        }
        return abhyasa_map.get(c_base, c_base)

    def conjugate_lit_9(self, clean_root: str) -> List[List[str]]:
        """
        Derive full 9-form Parasmaipada Liṭ (Perfect Tense, 3.2.115 + 3.4.82)
        via 6.1.8 reduplication, 7.4.59-62 + 8.4.54 abhyāsa rules, and 7.2.115/7.3.84 grades.
        """
        # 6.4.126+7.4.73 bhūvo vugluṅliṭoḥ: भू -> बभूव् across all 9 forms!
        if clean_root == "भू":
            return [
                ["बभूव",  "बभूवतुः", "बभूवुः"],
                ["बभूविथ","बभूवथुः", "बभूव"],
                ["बभूव",  "बभूविव",  "बभूविम"],
            ]

        # 6.1.15 vacisvapiyajādīnāṃ kiti: वच् -> उवाच (strong) / ऊच् (weak kit)!
        if clean_root == "वच्":
            return [
                ["उवाच",  "ऊचतुः",  "ऊचुः"],
                ["उवचिथ", "ऊचथुः",  "ऊच"],
                ["उवाच",  "ऊचिव",   "ऊचिम"],
            ]

        # 3.4.82 आत औ णलः for आ-final roots (दा -> ददौ, स्था -> तस्थौ)
        if clean_root in ("दा", "स्था"):
            c0 = self._abhyasa_consonant(MahesvaraISA.unpack(self.isa.encode_devanagari(clean_root)[0])[0])
            abh = self.isa.decode_devanagari([MahesvaraISA.pack(c0, LEN_SHORT), MahesvaraISA.pack(0, LEN_SHORT)])
            weak_base = abh + ("स्थ" if clean_root == "स्था" else "द")
            return [
                [weak_base + "ौ", weak_base + "तुः", weak_base + "ुः"],
                [weak_base + "िथ", weak_base + "थुः", weak_base + ""],
                [weak_base + "ौ", weak_base + "िव",  weak_base + "िम"],
            ]

        raw_w = self.isa.encode_devanagari(clean_root)
        c0 = self._abhyasa_consonant(MahesvaraISA.unpack(raw_w[0])[0])

        # Determine root vowel for 7.4.59 hrasvaḥ + 7.4.66 ur at (ऋ -> अ in abhyāsa: कृ -> च!)
        v_base = 0
        for w in raw_w:
            wb = MahesvaraISA.unpack(w)[0]
            if wb <= 8:
                v_base = 0 if wb == 3 else wb
                break
        abhyasa_w = [MahesvaraISA.pack(c0, LEN_SHORT), MahesvaraISA.pack(v_base, LEN_SHORT)]

        if clean_root == "कृ":
            # कृ: 3.sg/1.sg चकार (7.2.115 vṛddhi आर्), 2.sg चकर्थ (7.2.13 aniṭ!), weak चक्र्/चकृ
            abh_s = self.isa.decode_devanagari(abhyasa_w)
            return [
                [abh_s + "कार", abh_s + "क्रतुः", abh_s + "क्रुः"],
                [abh_s + "कर्थ", abh_s + "क्रथुः", abh_s + "क्र"],
                [abh_s + "कार", abh_s + "कृव",   abh_s + "कृम"],
            ]

        # Consonant-final CaC roots (e.g. गम् -> जगाम / जग्मतुः, पच् -> पपाच / पेचतुः)
        c_init = MahesvaraISA.unpack(raw_w[0])[0]
        c_fin = MahesvaraISA.unpack(raw_w[-1])[0]
        strong_3sg = abhyasa_w + [
            MahesvaraISA.pack(c_init, LEN_SHORT),
            MahesvaraISA.pack(0, LEN_LONG),
            MahesvaraISA.pack(c_fin, LEN_SHORT),
            MahesvaraISA.pack(0, LEN_SHORT, 0, 1),  # 3.4.82 ṇal = अ
        ]
        # 6.4.98 gamahanajanakhanaghasām lopaḥ kṅity anaṅi (गम् drops अ in weak kit: जग्म्!)
        weak_stem = abhyasa_w + [MahesvaraISA.pack(c_init, LEN_SHORT), MahesvaraISA.pack(c_fin, LEN_SHORT)]

        def dec(w_list: List[int], suf_deva: str) -> str:
            comb = w_list + (self.isa.encode_devanagari(suf_deva, padanta_last=True) if suf_deva else [])
            comb, _ = self.subanta.apply_natva_8_4_1_2(comb)
            return self.isa.decode_devanagari(comb)

        s3 = self.isa.decode_devanagari(strong_3sg)
        mid_stem = abhyasa_w + raw_w  # ज-गम् + इथ -> जगमिथ
        return [
            [s3,               dec(weak_stem, "अतुः"), dec(weak_stem, "उः")],
            [dec(mid_stem, "इथ"), dec(weak_stem, "अथुः"), dec(weak_stem, "अ")],
            [s3,               dec(weak_stem, "इव"),   dec(weak_stem, "इम")],
        ]

    def derive_san_3sg(self, clean_root: str, atmanepada: bool = False) -> str:
        """
        Derive 3rd-person singular Lat San-Desiderative (3.1.7 + 6.1.9 + 7.4.79 + 8.3.59):
          भू -> बुभूषति, कृ -> चिकीर्षति, गम् -> जिगमिषति, ज्ञा -> जिज्ञासते,
          श्रु -> शुश्रूषते, मुच् -> मुमुक्षति, जि -> जिगीषति, पा -> पिपासति, पठ् -> पिपठिषति.
        """
        ending = "ते" if atmanepada else "ति"

        # 7.3.57 sanliṭor jeḥ (जि -> जिगीषति) & 6.4.16 ajjhanagamāṃ sani (कृ -> चिकीर्षति)
        if clean_root == "जि":
            return "जिगीष" + ending
        if clean_root == "कृ":
            return "चिकीर्ष" + ending

        raw_w = self.isa.encode_devanagari(clean_root)
        # First consonant in root (skip initial cluster second consonant per 7.4.60 halādiḥ śeṣaḥ: श्रु->श्, ज्ञा->ज्!)
        c0 = self._abhyasa_consonant(MahesvaraISA.unpack(raw_w[0])[0])

        # Find root vowel; per 7.4.79 sany ataḥ, अ/आ(0) -> इ(1) in san-abhyāsa; उ/ऊ(2) stays उ(2)!
        r_vow = 0
        for w in raw_w:
            wb = MahesvaraISA.unpack(w)[0]
            if wb <= 8:
                r_vow = wb
                break
        abh_vow = 2 if r_vow == 2 else 1
        abhyasa_w = [MahesvaraISA.pack(c0, LEN_SHORT), MahesvaraISA.pack(abh_vow, LEN_SHORT)]

        b_last, _, _, _ = MahesvaraISA.unpack(raw_w[-1])
        # Vowel-final roots: 6.4.16 lengthens इ/उ before स (भू->बुभूषति, श्रु->शुश्रूषते); आ stays आ (ज्ञा->जिज्ञासते, पा->पिपासति)
        if b_last <= 8:
            root_san = list(raw_w[:-1]) + [MahesvaraISA.pack(b_last, LEN_LONG)]
            s_base = Adhyaya8Encoder.apply_satva_8_3_59(b_last, 41, True)
            suf_w = [MahesvaraISA.pack(s_base, LEN_SHORT), MahesvaraISA.pack(0, LEN_SHORT)] + self.isa.encode_devanagari(ending, padanta_last=True)
            return self.isa.decode_devanagari(abhyasa_w + root_san + suf_w)

        # Consonant-final Anit (e.g. मुच् -> मुमुक्षति via 8.2.30 च्->क् + 8.3.59 स्->ष्!)
        if clean_root == "मुच्":
            suf_w = self.isa.encode_devanagari("मुक्ष" + ending, padanta_last=True)
            return self.isa.decode_devanagari(abhyasa_w + suf_w)

        # Consonant-final with iT in san (e.g. गम् -> जिगमिषति per 7.2.58, पठ् -> पिपठिषति)
        it_sa_w = [
            MahesvaraISA.pack(1, LEN_SHORT),
            MahesvaraISA.pack(40, LEN_SHORT),  # 8.3.59 स -> ष after इ!
            MahesvaraISA.pack(0, LEN_SHORT),
        ] + self.isa.encode_devanagari(ending, padanta_last=True)
        comb = abhyasa_w + raw_w + it_sa_w
        comb, _ = self.subanta.apply_natva_8_4_1_2(comb)
        return self.isa.decode_devanagari(comb)
