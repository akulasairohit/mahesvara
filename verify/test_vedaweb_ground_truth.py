"""
Independent ground-truth checks of our stack against scholarly VedaWeb data
(corpora/vedaweb_truth.json, produced by verify/extract_vedaweb_truth.py).

CHECK A (meter / syllables): our Boolean scanner's syllable count per stanza vs
   - Aufrecht Samhita text (same text, Latin script)  -> tests our syllable counter
   - van Nooten & Holland metrically restored text    -> tests the 'restoration' explanation
CHECK B (stems): our self-bootstrapped stems vs Zurich/Grassmann lemmas
   - stem-set precision, and token-level precision on aligned surface forms
"""
from __future__ import annotations
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "verify"))

from mahesvara_isa import MahesvaraISA
from pingala_core import PingalaProsodyCore
from stem_bootstrapper import SelfBootstrappingStemROM
from test_rigveda_full import clean_vedic_text

# ---------------- Latin helpers ----------------
ACCENTS = re.compile(r"[\u0300\u0301\u0341\u0304]")


def count_syllables_latin(s: str) -> int:
    t = unicodedata.normalize("NFD", s.lower())
    t = re.sub(r"r[\u0323\u0325]\u0304?", "R", t)
    t = re.sub(r"l\u0325\u0304?", "R", t)
    t = ACCENTS.sub("", t)
    return len(re.findall(r"ai|au|[aiueoR]", t))


def norm_latin(s: str) -> str:
    t = unicodedata.normalize("NFD", s.lower())
    t = re.sub(r"[\u0300\u0301\u0341]", "", t)
    t = re.sub(r"r[\u0323\u0325]", "\u1e5b", t)          # r + dot/ring below -> ṛ
    t = t.replace("m\u0307", "m\u0323")                    # ṁ -> ṃ
    t = unicodedata.normalize("NFC", t)
    t = re.sub(r"[-_=+~\s\d]", "", t)
    return t


V_IND = {"अ": "a", "आ": "ā", "इ": "i", "ई": "ī", "उ": "u", "ऊ": "ū", "ऋ": "ṛ", "ॠ": "ṝ", "ऌ": "ḷ",
         "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au"}
V_SIGN = {"ा": "ā", "ि": "i", "ी": "ī", "ु": "u", "ू": "ū", "ृ": "ṛ", "ॄ": "ṝ", "ॢ": "ḷ",
          "े": "e", "ै": "ai", "ो": "o", "ौ": "au"}
CONS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ṅ", "च": "c", "छ": "ch", "ज": "j", "झ": "jh", "ञ": "ñ",
        "ट": "ṭ", "ठ": "ṭh", "ड": "ḍ", "ढ": "ḍh", "ण": "ṇ", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
        "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v",
        "श": "ś", "ष": "ṣ", "स": "s", "ह": "h", "ळ": "ḷ"}


def deva_to_iast(s: str) -> str:
    out = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch in CONS:
            out.append(CONS[ch])
            nxt = s[i + 1] if i + 1 < n else ""
            if nxt == "्":
                i += 2
                continue
            if nxt in V_SIGN:
                out.append(V_SIGN[nxt])
                i += 2
                continue
            out.append("a")
            i += 1
        elif ch in V_IND:
            out.append(V_IND[ch]); i += 1
        elif ch in ("ं", "ँ"):
            out.append("ṃ"); i += 1
        elif ch == "ः":
            out.append("ḥ"); i += 1
        elif ch in ("ऽ", "-"):
            i += 1
        else:
            out.append(ch); i += 1
    return unicodedata.normalize("NFC", "".join(out))


def lemma_variants(lemma: str) -> set:
    res = set()
    for part in re.split(r"\s*~\s*", lemma):
        p = norm_latin(part)
        p = re.sub(r"[^\w\u0100-\u1eff]", "", p)
        if p:
            res.add(p)
    return res


def main() -> None:
    truth = json.loads((ROOT / "corpora" / "vedaweb_truth.json").read_text(encoding="utf-8"))
    rv = json.loads((ROOT / "corpora" / "rigveda.json").read_text(encoding="utf-8"))
    ours = {}
    for k in sorted(rv):
        e = rv[k]
        samh = (e.get("samh_dev_acc") or "").strip()
        if samh:
            ours[k] = (clean_vedic_text(samh), clean_vedic_text((e.get("pada_dev_acc") or "").strip()))

    common = sorted(set(ours) & set(truth))
    print("=" * 72)
    print(f"GROUND-TRUTH CHECKS vs VedaWeb (Aufrecht / van Nooten-Holland / Zurich-Grassmann)")
    print("=" * 72)
    print(f"Our mantras: {len(ours):,} | VedaWeb stanzas: {len(truth):,} | matched keys: {len(common):,}")
    extra = sorted(set(ours) - set(truth))
    print(f"Ours-only keys ({len(extra)}): {extra[:12]}")
    print(f"VedaWeb-only keys ({len(set(truth) - set(ours))}): {sorted(set(truth) - set(ours))[:12]}")

    # ---------------- CHECK A ----------------
    isa = MahesvaraISA()
    pingala = PingalaProsodyCore(isa)
    d_auf, d_vnh = Counter(), Counter()
    ex_auf = []
    canon = {24, 28, 32, 36, 40, 44, 48}
    n_ours_canon = n_vnh_canon = 0
    n_vnh_ge = 0
    cnt = 0
    for k in common:
        t = truth[k]
        if not t["auf"] or not t["vnh"]:
            continue
        n_o = len(pingala.scan_devanagari(ours[k][0]).bits)
        n_a = sum(count_syllables_latin(l) for l in t["auf"])
        n_v = sum(count_syllables_latin(l) for l in t["vnh"])
        cnt += 1
        d_auf[n_o - n_a] += 1
        d_vnh[n_v - n_o] += 1
        if n_o != n_a and len(ex_auf) < 8:
            ex_auf.append((k, n_o, n_a))
        n_ours_canon += n_o in canon
        n_vnh_canon += n_v in canon
        n_vnh_ge += n_v >= n_o
    print(f"\n[A] SYLLABLE / METER CHECK on {cnt:,} stanzas")
    print(f"  ours vs Aufrecht (same Samhita text): exact equal {d_auf[0]:,} ({d_auf[0]/cnt*100:.2f}%)")
    print(f"     diff (ours - Aufrecht) distribution: {sorted(d_auf.items(), key=lambda x: -x[1])[:8]}")
    print(f"     examples of disagreement (key, ours, Aufrecht): {ex_auf}")
    print(f"  VNH restored minus ours distribution:   {sorted(d_vnh.items(), key=lambda x: -x[1])[:8]}")
    print(f"     VNH >= ours in {n_vnh_ge/cnt*100:.1f}% of stanzas (restoration only ever adds syllables?)")
    print(f"  stanzas whose total is a canonical meter length (24/28/32/36/40/44/48):")
    print(f"     ours (Samhita text): {n_ours_canon/cnt*100:.1f}%   |   VNH metrically restored: {n_vnh_canon/cnt*100:.1f}%")

    # ---------------- CHECK B ----------------
    boot = SelfBootstrappingStemROM()
    boot.load_seed_from_ground_truth()
    pada_texts = [ours[k][1] for k in ours if ours[k][1]]
    boot.bootstrap_corpus(pada_texts, max_passes=2)

    lemma_set = set()
    surf_to_lemmas = defaultdict(set)
    nominal_surfaces = set()
    for k in truth:
        for surf, lem, gramm in truth[k]["tok"]:
            lv = lemma_variants(lem)
            lemma_set |= lv
            sn = norm_latin(surf)
            surf_to_lemmas[sn] |= lv
            if gramm in ("nominal stem", "pronoun"):
                nominal_surfaces.add(sn)
    print(f"\n[B] STEM CHECK against Zurich/Grassmann lemmas ({len(lemma_set):,} distinct lemmas)")

    boot_stems = sorted(boot.bootstrapped_stems)
    hit = comp_total = comp_hit = plain_total = plain_hit = 0
    misses = []
    for st in boot_stems:
        ia = norm_latin(deva_to_iast(st))
        is_comp = "ऽ" in st
        ok = ia in lemma_set
        if is_comp:
            comp_total += 1; comp_hit += ok
        else:
            plain_total += 1; plain_hit += ok
        hit += ok
        if not ok and len(misses) < 400:
            misses.append((st, ia))
    print(f"  (i) stem-set precision: {hit:,} / {len(boot_stems):,} bootstrapped stems are real Grassmann lemmas "
          f"({hit/len(boot_stems)*100:.1f}%)")
    print(f"      non-compound stems: {plain_hit:,} / {plain_total:,} ({plain_hit/max(plain_total,1)*100:.1f}%)")
    print(f"      compound-marked stems (with ऽ): {comp_hit:,} / {comp_total:,} ({comp_hit/max(comp_total,1)*100:.1f}%)")
    import random
    random.seed(7)
    print(f"      random sample of 25 REJECTED stems: {[m[0] for m in random.sample(misses, min(25, len(misses)))]}")

    # token-level
    toks = set()
    for p in pada_texts:
        for tkn in p.replace("।", " ").replace("॥", " ").split():
            toks.add(tkn)
    aligned = correct = certified = 0
    wrong_ex = []
    certified_surfaces = set()
    for tkn in sorted(toks):
        cert = boot._try_certify_token(tkn)
        if cert is None:
            continue
        certified += 1
        stem, _cls = cert
        sn = norm_latin(deva_to_iast(tkn))
        certified_surfaces.add(sn)
        if sn in surf_to_lemmas:
            aligned += 1
            if norm_latin(deva_to_iast(stem)) in surf_to_lemmas[sn]:
                correct += 1
            elif len(wrong_ex) < 10:
                wrong_ex.append((tkn, stem, sorted(surf_to_lemmas[sn])[:3]))
    print(f"  (ii) token-level: {certified:,} distinct padapatha tokens got a stem; {aligned:,} align to a Zurich surface form")
    print(f"       exact lemma match: {correct:,} / {aligned:,} ({correct/max(aligned,1)*100:.1f}%)")
    print(f"       wrong examples (token, our stem, Zurich lemmas): {wrong_ex}")
    cov = len(nominal_surfaces & certified_surfaces) / max(len(nominal_surfaces), 1) * 100
    print(f"  (iii) coverage: we assign a stem to {cov:.1f}% of Zurich's {len(nominal_surfaces):,} distinct nominal/pronoun surface forms")


if __name__ == "__main__":
    main()
