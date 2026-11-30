"""
Deterministic Pure-Boolean Kṛdanta (Verbal Derivative) Engine (Adhyaya 3.1.91 - 3.4).

Implements the 10 high-frequency Kṛt suffixes on the Layer 0 10-bit Mahesvara bus,
directly coupled to Stage 1 Svara-Sandhi, Stage 2 Tripadi, 8.3.59 Satva, 8.4.1-2 Natva,
and FullSubantaEngine:

  1. kta      (3.2.102 niṣṭhā, kit)      : कृ->कृत, भू->भूत, गम्->गत, दा->दत्त, स्था->स्थित, दृश्->दृष्ट, वच्->उक्त, भिद्->भिन्न, मुच्->मुक्त
  2. ktavatu  (3.2.102 niṣṭhā, kit)      : कृतवत् (-> कृतवान् via mat_masc), गतवत् (-> गतवान्)
  3. ktva     (3.4.21 pūrvakāle, kit)    : कृत्वा, भूत्वा, गत्वा, दत्त्वा, स्थित्वा, दृष्ट्वा, उक्त्वा, भित्त्वा, मुक्त्वा
  4. lyap     (7.1.37 samāse, APAVADA)   : प्रकृत्य (6.1.71 tuk), प्रभूय, प्रगत्य, प्रदाय, प्रस्थाय, प्रदृश्य, प्रोच्य, प्रभिद्य, प्रमुच्य
  5. tumun    (3.3.10 infinitive)        : कर्तुम्, भवितुम्, गन्तुम्, दातुम्, स्थातुम्, द्रष्टुम्, वक्तुम्, भेत्तुम्, मोक्तुम्
  6. trc      (3.1.133 agent stem -tṛ)   : कर्तृ (-> कर्ता via r_agent), भवितृ, गन्तृ, दातृ, श्रोतृ, द्रष्टृ, वक्तृ
  7. tavya    (3.1.96 krtya gerundive)   : कर्तव्य, भवितव्य, गन्तव्य, दातव्य, श्रोतव्य, द्रष्टव्य, वक्तव्य
  8. aniya    (3.1.96 krtya gerundive)   : करणीय, भवनीय, गमनीय, दानीय, श्रवणीय, दर्शनीय, वचनीय
  9. satr     (3.2.124 present active)   : भवत् (-> भवन् via at_masc), गच्छत् (-> गच्छन्), पश्यत्, तिष्ठत्
  10. sanac   (3.2.124 present middle)   : एधमान, वर्धमान, सेवमान, लभमान (7.2.82 āne muk), कुर्वाण (8.4.2 natva)
"""

from __future__ import annotations
from typing import List, Set, Tuple

from adhyaya8_compiler import Adhyaya8Encoder
from full_subanta_engine import FullSubantaEngine
from mahesvara_isa import LEN_LONG, LEN_SHORT, MahesvaraISA
from sandhi_core import BooleanSandhiCore
from subanta_core import SubantaNatvaCore
from tripadi_core import TripadiHalSandhiCore

# Canonical Anit roots (7.2.10 ekaca upadese 'nudattat) in clean Devanagari root form
ANIT_CLEAN_ROOTS: Set[str] = {
    "कृ", "गम्", "यम्", "रम्", "नम्", "मन्", "हन्", "दा", "धा", "स्था", "पा", "ज्ञा", "मा", "गा",
    "श्रु", "जि", "नी", "चि", "स्तु", "द्रु", "स्रु", "दृश्", "स्पृश्", "सृज्", "मृज्", "यज्",
    "वच्", "मुच्", "सिच्", "पच्", "भुज्", "युज्", "त्यज्", "भज्", "भिद्", "छिद्", "खिद्", "विद्",
    "पद्", "सद्", "शद्", "लभ्", "रभ्", "प्रछ्", "दह्", "वह्", "सह्",
}

# 6.4.37 anudattopadesavanatitanotyadinam anunasikalopo jhali kngiti (nasal drops before kit jhal)
ANUNASIKA_LOPA_ROOTS: Set[str] = {"गम्", "यम्", "रम्", "नम्", "मन्", "हन्"}

# 6.1.15 vacisvapiyajadinam kiti (samprasarana y/v/r -> i/u/r in kit)
SAMPRASARANA_MAP = {
    "वच्": "उच्",
    "वद्": "उद्",
    "वस्": "उष्",
    "वह्": "उह्",
    "यज्": "इज्",
    "स्वप्": "सुप्",
    "ग्रह्": "गृह्",
    "प्रछ्": "पृछ्",
}

# 8.2.42 radabhyam nisthato nah purvasya ca dah (d/r + nistha t -> nn / rn)
NISTHA_NATVA_CONSONANTS = {28, 23, 12}  # द्(28), ध्(23), र्(12)


class KrdantaEngine:
    """100% deterministic Layer-0 Boolean Kṛdanta generator grounded in Adhyaya 3 & 6-8."""

    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        self.svara = BooleanSandhiCore(self.isa)
        self.tripadi = TripadiHalSandhiCore(self.isa)
        self.natva = SubantaNatvaCore(self.isa)
        self.subanta = FullSubantaEngine(self.isa)

    def _join_svara_stream(self, left: List[int], right: List[int]) -> List[int]:
        if not left or not right:
            return left + right
        r = self.svara.eval_pair(left[-1], right[0])
        if r.rule_fired:
            mid = [r.out0, r.out1, r.out2][: r.out_count]
            return left[:-1] + mid + right[1:]
        return left + right

    def _guna_root_words(self, words: List[int], clean_root: str) -> List[int]:
        """Apply 7.3.84 (sarvadhatukardhadhatukayoh) & 7.3.86 (pugantalaghupadhasya ca)."""
        # 6.1.58 srjidrsor jhaly am akiti -> handled separately before jhal; before vowel (aniya): दृश् -> दर्श्
        b_end, l_end, _, _ = MahesvaraISA.unpack(words[-1])
        if b_end <= 8:
            if b_end == 1:
                return words[:-1] + [MahesvaraISA.pack(5, LEN_LONG)]  # इ/ई -> ए
            if b_end == 2:
                return words[:-1] + [MahesvaraISA.pack(6, LEN_LONG)]  # उ/ऊ -> ओ
            if b_end == 3:
                return words[:-1] + [MahesvaraISA.pack(0, LEN_SHORT), MahesvaraISA.pack(12, LEN_SHORT)]  # ऋ -> अर्
            return words
        if len(words) >= 2:
            bp, lp, _, _ = MahesvaraISA.unpack(words[-2])
            if lp == LEN_SHORT:
                if bp == 1:
                    return words[:-2] + [MahesvaraISA.pack(5, LEN_LONG), words[-1]]
                if bp == 2:
                    return words[:-2] + [MahesvaraISA.pack(6, LEN_LONG), words[-1]]
                if bp == 3:
                    return words[:-2] + [
                        MahesvaraISA.pack(0, LEN_SHORT),
                        MahesvaraISA.pack(12, LEN_SHORT),
                        words[-1],
                    ]
        return words

    def _kit_stem_before_jhal(self, clean_root: str) -> List[int]:
        """Compute root stem before kit jhal suffixes (क्त, क्तवतु, क्त्वा)."""
        # 7.4.46 do daddhoh: दा -> दद् before t-initial kit -> दत् (8.4.55)
        if clean_root == "दा":
            return self.isa.encode_devanagari("दत्")
        if clean_root == "धा":
            return self.isa.encode_devanagari("हि")  # 7.4.42 dadhater hiḥ
        # 6.4.66 ghumasthagapajahatisam hali: स्था -> स्थि, मा -> मि, पा(drink) -> पी (6.4.67/68)
        if clean_root == "स्था":
            return self.isa.encode_devanagari("स्थि")
        if clean_root == "पा":
            return self.isa.encode_devanagari("पी")
        # 6.4.42 janasanakhanam sanjhaloh: जन् -> जा
        if clean_root == "जन्":
            return self.isa.encode_devanagari("जा")
        # 6.4.37 anunasika-lopa: गम् -> ग, मन् -> म, हन् -> ह, नम् -> न, यम् -> य, रम् -> र
        if clean_root in ANUNASIKA_LOPA_ROOTS:
            w = self.isa.encode_devanagari(clean_root)
            return w[:-1]
        # 6.1.15 samprasarana: वच् -> उच्, यज् -> इज्, प्रछ् -> पृछ्, ग्रह् -> गृही (7.2.37)
        if clean_root == "ग्रह्":
            return self.isa.encode_devanagari("गृही")
        if clean_root in SAMPRASARANA_MAP:
            return self.isa.encode_devanagari(SAMPRASARANA_MAP[clean_root])
        return self.isa.encode_devanagari(clean_root)

    def _join_t_initial_suffix(
        self, stem_words: List[int], t_suffix_deva: str, is_nistha: bool
    ) -> List[int]:
        """
        Join stem with t-initial suffix (त, तवत्, त्वा, तुम्, तृ, तव्य) using pure Paninian
        consonant rules: 8.2.30 (coh kuh), 8.2.36 (sah), 8.2.42 (nistha natva),
        8.4.41 (stutva), 8.4.55 (cartva), and 8.3.24 (m -> n before t).
        """
        suf_w = self.isa.encode_devanagari(t_suffix_deva, padanta_last=True)
        b_last = MahesvaraISA.unpack(stem_words[-1])[0]

        # Vowel-final stem: direct concatenation (e.g. कृ + त -> कृत, भवि + तुम् -> भवितुम्)
        if b_last <= 8:
            comb = stem_words + suf_w
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return comb

        # Nasal म्(15) before त् -> न्(18) (8.3.23 + 8.4.58 parasavarna: गम् + तुम् -> गन्तुम्)
        if b_last == 15 or b_last == 18:
            comb = stem_words[:-1] + [MahesvaraISA.pack(18, LEN_SHORT)] + suf_w
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return comb

        # 8.2.42 radabhyam nisthato nah purvasya ca dah: भिद् + त -> भिन्न!
        if is_nistha and b_last == 28:
            comb = (
                stem_words[:-1]
                + [MahesvaraISA.pack(18, LEN_SHORT), MahesvaraISA.pack(18, LEN_SHORT)]
                + suf_w[1:]
            )
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return comb

        # 8.2.30 coh kuh: palatal च्(34)/ज्(24) -> velar क्(37) before unvoiced त् (मुच्->मुक्त, वच्->उक्त, भुज्->भुक्त)
        if b_last in (34, 31, 24, 19):
            comb = stem_words[:-1] + [MahesvaraISA.pack(37, LEN_SHORT)] + suf_w
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return comb

        # 8.2.36 vrascabhrasjasrjamrjayajarajabhrajaccham sah: श्(39)/छ्(31)/ष्(40) -> ष्(40) + 8.4.41 (त -> ट: दृष्ट!)
        if b_last in (39, 40):
            comb = (
                stem_words[:-1]
                + [MahesvaraISA.pack(40, LEN_SHORT), MahesvaraISA.pack(35, LEN_SHORT)]
                + suf_w[1:]
            )
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return comb

        # General stop assimilation via Stage-2 Tripadi (8.4.55 khari ca: भिद् + त्वा -> भित्त्वा!)
        r_trp = self.tripadi.eval_pair(
            MahesvaraISA.pack(b_last, LEN_SHORT, 0, 1),
            suf_w[0],
        )
        comb = stem_words[:-1] + [MahesvaraISA.pack(MahesvaraISA.unpack(r_trp.left_out)[0], LEN_SHORT)] + suf_w
        comb, _ = self.natva.apply_natva_8_4_1_2(comb)
        return comb

    def _ardhadhatuka_t_stem(self, clean_root: str, is_set: bool | None = None) -> List[int]:
        """Build Guna + 7.2.35 iT-augmented stem before तुम् / तृ / तव्य."""
        if is_set is None:
            is_set = clean_root not in ANIT_CLEAN_ROOTS
        # 6.1.58 srjidrsor jhaly am akiti: दृश् -> द्रश्, सृज् -> स्रज् before non-kit jhal!
        if clean_root == "दृश्":
            return self.isa.encode_devanagari("द्रश्")
        if clean_root == "सृज्":
            return self.isa.encode_devanagari("स्रज्")

        raw_w = self.isa.encode_devanagari(clean_root)
        guna_w = self._guna_root_words(raw_w, clean_root)
        if is_set:
            return self._join_svara_stream(guna_w, [MahesvaraISA.pack(1, LEN_SHORT)])
        return guna_w

    def derive_krdanta(
        self,
        clean_root: str,
        krt: str,
        upasarga: str | None = None,
        is_set: bool | None = None,
    ) -> str:
        """
        Derive a Kṛdanta stem or indeclinable surface form:
          - For kta / tavya / aniya / sanac -> returns nominal stem (e.g. 'कृत', 'कर्तव्य', 'करणीय', 'एधमान');
            also see `derive_krdanta_nominative()` for Prathama-Ekavacana ('कृतः', 'कृतवान्', 'कर्ता', 'गच्छन्').
          - For ktva / lyap / tumun -> returns complete avyaya surface form ('कृत्वा', 'प्रकृत्य', 'कर्तुम्').
          - For ktavatu / trc / satr -> returns consonant/r stem ('कृतवत्', 'कर्तृ', 'गच्छत्').
        """
        if is_set is None:
            is_set = clean_root not in ANIT_CLEAN_ROOTS

        # 7.1.37 samase 'nanpurve ktvo lyap: APAVADA blocks ktva when upasarga is present!
        if krt == "ktva" and upasarga:
            krt = "lyap"

        if krt in ("kta", "ktavatu"):
            if is_set and clean_root not in ("ग्रह्", "स्था", "दा", "धा", "पा"):
                # Set root in kta (e.g. पठ् -> पठित, बुध् -> बोधित/बुद्ध, भू is Anit in kta by 7.2.10! Wait: भू is ekac udātta? No, 7.2.11 śryukaḥ kiti blocks iT for भू/श्रु!)
                raw_w = self.isa.encode_devanagari(clean_root)
                b_end = MahesvaraISA.unpack(raw_w[-1])[0]
                # 7.2.11 sryukah kiti: NO iT after uk (उ/ऊ/ऋ/ऌ) in kit (भू + क्त -> भूत!)
                if b_end in (2, 3, 4):
                    stem_w = raw_w
                else:
                    stem_w = self._join_svara_stream(raw_w, [MahesvaraISA.pack(1, LEN_SHORT)])
            else:
                stem_w = self._kit_stem_before_jhal(clean_root)
            suf_deva = "त" if krt == "kta" else "तवत्"
            out_w = self._join_t_initial_suffix(stem_w, suf_deva, is_nistha=True)
            res = self.isa.decode_devanagari(out_w)
            return (upasarga + res) if upasarga else res

        if krt == "ktva":
            raw_w = self.isa.encode_devanagari(clean_root)
            b_end = MahesvaraISA.unpack(raw_w[-1])[0]
            if is_set and b_end not in (2, 3, 4):
                stem_w = self._join_svara_stream(raw_w, [MahesvaraISA.pack(1, LEN_SHORT)])
            else:
                stem_w = self._kit_stem_before_jhal(clean_root)
            out_w = self._join_t_initial_suffix(stem_w, "त्वा", is_nistha=False)
            return self.isa.decode_devanagari(out_w)

        if krt == "lyap":
            assert upasarga, "7.1.37 lyap requires an upasarga prefix"
            # In lyap (य is NOT jhal): 6.4.66 does NOT fire (प्रस्थाय, प्रदाय, प्रज्ञाय!);
            # 6.4.37/38 drops final nasal on हन्/गम्/मन्/यम्/नम्/रम्; 6.1.15 samprasarana applies (वच्->उच्).
            if clean_root in ANUNASIKA_LOPA_ROOTS:
                root_w = self.isa.encode_devanagari(clean_root)[:-1]
            elif clean_root in SAMPRASARANA_MAP:
                root_w = self.isa.encode_devanagari(SAMPRASARANA_MAP[clean_root])
            else:
                root_w = self.isa.encode_devanagari(clean_root)

            # Join upasarga + root via Stage 1 Svara-Sandhi (e.g. प्र + उच् -> प्रोच्!)
            upa_w = self.isa.encode_devanagari(upasarga)
            prefixed = self._join_svara_stream(upa_w, root_w)

            # 6.1.71 hrasvasya piti krti tuk: if root ends in a SHORT vowel, insert त्(36) before य!
            b_end, l_end, _, _ = MahesvaraISA.unpack(prefixed[-1])
            ya_w = self.isa.encode_devanagari("य", padanta_last=True)
            if b_end <= 8 and l_end == LEN_SHORT:
                comb = prefixed + [MahesvaraISA.pack(36, LEN_SHORT)] + ya_w
            else:
                comb = prefixed + ya_w
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return self.isa.decode_devanagari(comb)

        if krt in ("tumun", "trc", "tavya"):
            stem_w = self._ardhadhatuka_t_stem(clean_root, is_set=is_set)
            suf_map = {"tumun": "तुम्", "trc": "तृ", "tavya": "तव्य"}
            out_w = self._join_t_initial_suffix(stem_w, suf_map[krt], is_nistha=False)
            res = self.isa.decode_devanagari(out_w)
            return (upasarga + res) if upasarga else res

        if krt == "aniya":
            raw_w = self.isa.encode_devanagari(clean_root)
            # 6.1.80 dhatostannimittasyaiva: आ-final roots -> दा + अनीय -> दानीय (6.1.101 savarna dirgha)
            guna_w = self._guna_root_words(raw_w, clean_root)
            suf_w = self.isa.encode_devanagari("अनीय", padanta_last=True)
            comb = self._join_svara_stream(guna_w, suf_w)
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            res = self.isa.decode_devanagari(comb)
            return (upasarga + res) if upasarga else res

        if krt == "satr":
            # 3.2.124 + 7.3.77/78 thematic present stem + अत् (e.g. गम्->गच्छत्, दृश्->पश्यत्, स्था->तिष्ठत्, भू->भवत्)
            special = {"गम्": "गच्छत्", "इष्": "इच्छत्", "यम्": "यच्छत्", "स्था": "तिष्ठत्", "पा": "पिबत्", "दृश्": "पश्यत्"}
            if clean_root in special:
                return (upasarga or "") + special[clean_root]
            raw_w = self.isa.encode_devanagari(clean_root)
            guna_w = self._guna_root_words(raw_w, clean_root)
            at_w = self.isa.encode_devanagari("अत्", padanta_last=True)
            comb = self._join_svara_stream(guna_w, at_w)
            return (upasarga or "") + self.isa.decode_devanagari(comb)

        if krt == "sanac":
            # 3.2.124 + 7.2.82 ane muk (after thematic अ -> मान: एधमान, वर्धमान, सेवमान, लभमान; non-thematic कृ -> कुर्वाण)
            if clean_root == "कृ":
                return (upasarga or "") + "कुर्वाण"
            raw_w = self.isa.encode_devanagari(clean_root)
            guna_w = self._guna_root_words(raw_w, clean_root)
            a_mana = self.isa.encode_devanagari("अमान", padanta_last=True)
            comb = self._join_svara_stream(guna_w, a_mana)
            comb, _ = self.natva.apply_natva_8_4_1_2(comb)
            return (upasarga or "") + self.isa.decode_devanagari(comb)

        raise ValueError(f"Unsupported krt suffix: {krt}")

    def derive_krdanta_nominative(
        self, clean_root: str, krt: str, upasarga: str | None = None, is_set: bool | None = None
    ) -> str:
        """Derive Prathama-Ekavacana Masculine surface form (or avyaya for ktva/lyap/tumun)."""
        stem = self.derive_krdanta(clean_root, krt, upasarga=upasarga, is_set=is_set)
        if krt in ("ktva", "lyap", "tumun"):
            return stem
        cls_map = {
            "kta": "a_masc",
            "tavya": "a_masc",
            "aniya": "a_masc",
            "sanac": "a_masc",
            "ktavatu": "mat_masc",
            "trc": "r_agent",
            "satr": "at_masc",
        }
        eff_krt = "lyap" if (krt == "ktva" and upasarga) else krt
        if eff_krt == "lyap":
            return stem
        return self.subanta.decline(stem, cls_map[eff_krt])[0][0]
