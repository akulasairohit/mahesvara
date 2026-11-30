"""
Full-Scale Empirical Benchmark on Oliver Hellwig's Digital Corpus of Sanskrit (DCS)
===================================================================================
Evaluates Mahesvara-10 / Mahesvara-6 and sandhi junction collision rates
across all 271 Sanskrit works (16,051 CoNLL-U chapters, 770,945 sentences, 5.80M words)
in the Digital Corpus of Sanskrit (Hellwig, 2010-2024, CC BY 4.0).

Tracks:
  1. Mahesvara-6 Self-Framing Lossless Phoneme Compression vs. UTF-8 Devanagari,
     UTF-8 IAST (DCS native), and 8-bit ASCII SLP1 across all 271 works & 6 genres.
  2. Many-to-one sandhi collision rate across millions of human-annotated `Unsandhied`
     adjacent word junctions in DCS (how often the surface junction is not uniquely invertible).
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import vidyut.lipi as lipi
from mahesvara_isa import MahesvaraISA
from pingala_core import Layer0VerseCompressor
from sandhi_collisions import KIND_HAL, KIND_SVARA, KIND_VISARGA, SandhiCollisions

DCS_FILES_ROOT = ROOT / "corpora" / "dcs" / "dcs" / "data" / "conllu" / "files"

# Non-phonological philological manuscript-lacuna / editorial symbols in DCS `# text =`
EDITORIAL_CHARS = set("_[]?.02456789:,-*xVZ\uffa1\uffb0\uffb2")

GENRE_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("Epics (Mahābhārata, Rāmāyaṇa)", ("Mahābhārata", "Rāmāyaṇa", "Harivaṃśa")),
    ("Āyurveda & Science (Caraka, Suśruta, AHS...)", (
        "Carakasaṃhitā", "Suśrutasaṃhitā", "Aṣṭāṅgahṛdayasaṃhitā", "Aṣṭāṅgasaṃgraha",
        " Mādhavanidāna", "Śārṅgadharasaṃhitā", "Bhāvaprakāśa", "Rasaratna", "Bhelasaṃhitā",
        "Kāśyapasaṃhitā", "Hastyāyurveda", "Bṛhatsaṃhitā", "Āryabhaṭīya",
    )),
    ("Vedic, Brāhmaṇa, Upaniṣad & Śrauta", (
        "Ṛgveda", "Atharvaveda", "Maitrāyaṇīsaṃhitā", "Taittirīya", "Aitareya",
        "Śatapathabrāhmaṇa", "Gopathabrāhmaṇa", "Jaiminīya", "Kauṣītaki", "Chāndogyopaniṣad",
        "Bṛhadāraṇyakopaniṣad", "Upaniṣad", "upaniṣad", "upaniṣat", "śrautasūtra", "gṛhyasūtra",
        "dharmasūtra", "Nirukta",
    )),
    ("Purāṇa & Āgama", ("purāṇa", "Purāṇa", "tantra", "Tantra", "saṃhitā", "āgama")),
    ("Buddhist, Jaina & Darśana (Śāstra/Vyākaraṇa)", (
        "Abhidharma", "Bodhicaryāvatāra", "Divyāvadāna", "Avadāna", "Jātaka", "Lalitavistara",
        "Mahāvastu", " Saddharmapuṇḍarīka", "Śikṣāsamuccaya", "Sūtrālaṃkāra", "Nyāya", "Vaiśeṣika",
        "Sāṃkhya", "Yoga", "Vedānta", "Mīmāṃsā", "Aṣṭādhyāyī", "Kāśikā", "Mahābhāṣya", "Vākyapadīya",
        "Arthaśāstra", "Manusmṛti",
    )),
]


def classify_genre(work_name: str) -> str:
    for label, keys in GENRE_RULES:
        if any(k.strip() in work_name for k in keys):
            return label
    return "Classical Kāvya, Nāṭaka & Subhāṣita"


def dcs_iast_to_devanagari(raw_iast: str) -> str:
    """
    Convert DCS IAST into canonical phonological Devanagari:
      - Restores legacy DCS PUA U+FFB1 (`cakﾱpe` -> vocalic `kḷ`, `ṣaﾱakṣara` -> Vedic `ḻ`)
      - Maps Vedic `ṁ` (U+1E41) to candrabindu `m̐` (`ँ`)
      - Preserves phonological `oṃ` (`ओं`) instead of sacred ligature U+0950 (`ॐ`)
      - Preserves pluta/kampa digits `1` (`१`) and `3` (`३`) before independent vowels (`ā3i` -> `आ३इ`)
    """
    s = raw_iast
    s = re.sub(r"k\uffb1", "kḷ", s)
    s = s.replace("\uffb1", "ḻ")
    s = re.sub(r"(?<!k)ḷ", "ḻ", s)
    s = s.replace("ṁ", "m̐")
    parts = re.split(r"([13])", s)
    deva_parts: List[str] = []
    for p in parts:
        if p == "3":
            deva_parts.append("३")
        elif p == "1":
            deva_parts.append("१")
        elif p:
            p_safe = p.replace("oṃ", "o\u200dṃ").replace("Oṃ", "O\u200dṃ")
            d = lipi.transliterate(p_safe, lipi.Scheme.Iast, lipi.Scheme.Devanagari).replace("\u200d", "")
            deva_parts.append(d)
    return "".join(deva_parts)


def extract_unsandhied(misc: str) -> str | None:
    for field in misc.split("|"):
        if field.startswith("Unsandhied="):
            return field[11:].strip()
    return None


def main() -> None:
    if not DCS_FILES_ROOT.exists():
        raise SystemExit(f"DCS corpus not found at {DCS_FILES_ROOT}")

    t_start = time.perf_counter()
    isa = MahesvaraISA()
    comp = Layer0VerseCompressor(isa)
    rp = SandhiCollisions(isa)

    works = sorted(d.name for d in DCS_FILES_ROOT.iterdir() if d.is_dir())
    chapter_files = 0
    total_sentences = 0
    editorial_sentences = 0
    corrupt_source_typos = 0
    valid_sentences = 0
    exact_roundtrips = 0
    total_words = 0

    genre_stats: Dict[str, List[int]] = defaultdict(lambda: [0, 0, 0, 0, 0])
    # [sentences, utf8_deva_bytes, utf8_iast_bytes, slp1_bytes, m6_bytes]

    # Memoized token encoding & junction verification for 4.5M+ adjacent word junctions
    word_enc_cache: Dict[str, List[int] | None] = {}

    def encode_word_cached(iast_w: str) -> List[int] | None:
        if iast_w in word_enc_cache:
            return word_enc_cache[iast_w]
        if not iast_w or any(c in EDITORIAL_CHARS for c in iast_w) or "dḥ" in iast_w:
            word_enc_cache[iast_w] = None
            return None
        try:
            dv = dcs_iast_to_devanagari(iast_w)
            w_enc = isa.encode_devanagari(dv)
            res = w_enc if w_enc else None
        except Exception:
            res = None
        word_enc_cache[iast_w] = res
        return res

    # Cache unique word pairs: junction kind and whether the surface junction is many-to-one.
    pair_cache: Dict[Tuple[str, str], Tuple[int, bool] | None] = {}
    # -> (kind, is_ambiguous_collision)

    total_adj_pairs = 0
    encodable_junctions = 0
    ambiguous_junctions = 0
    kind_counts = Counter()

    for w_name in works:
        g_label = classify_genre(w_name)
        w_dir = DCS_FILES_ROOT / w_name
        for fp in sorted(w_dir.glob("*.conllu")):
            chapter_files += 1
            cur_unsandhied: List[str] = []
            with fp.open("r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("# text = "):
                        raw_iast = line[9:].strip()
                        if not raw_iast:
                            continue
                        total_sentences += 1
                        if any(c in EDITORIAL_CHARS for c in raw_iast):
                            editorial_sentences += 1
                            continue
                        # Known source OCR typo in Kāśikāvṛtti (`rudḥādibhyaḥ` for Pāṇini 3.1.78 `rudhādibhyaḥ`)
                        if "rudḥādibhyaḥ" in raw_iast:
                            corrupt_source_typos += 1
                            continue

                        deva = dcs_iast_to_devanagari(raw_iast)
                        valid_sentences += 1
                        packed, _ = comp.compress(deva)
                        restored = comp.decompress(packed)  # Zero-metadata self-framing decode!
                        if restored == deva:
                            exact_roundtrips += 1
                            gs = genre_stats[g_label]
                            gs[0] += 1
                            gs[1] += len(deva.encode("utf-8"))
                            gs[2] += len(raw_iast.encode("utf-8"))
                            slp_str = lipi.transliterate(raw_iast, lipi.Scheme.Iast, lipi.Scheme.Slp1)
                            gs[3] += len(slp_str.encode("utf-8"))
                            gs[4] += len(packed)
                    elif line and line[0].isdigit():
                        cols = line.rstrip("\n").split("\t")
                        idx_col = cols[0]
                        if "-" in idx_col or "." in idx_col:
                            continue
                        total_words += 1
                        if len(cols) >= 10:
                            u_form = extract_unsandhied(cols[9])
                            if u_form:
                                cur_unsandhied.append(u_form)
                    elif not line.strip():
                        if len(cur_unsandhied) >= 2:
                            for a_str, b_str in zip(cur_unsandhied, cur_unsandhied[1:]):
                                total_adj_pairs += 1
                                key = (a_str, b_str)
                                if key not in pair_cache:
                                    w1_raw = encode_word_cached(a_str)
                                    w2_raw = encode_word_cached(b_str)
                                    if not w1_raw or not w2_raw:
                                        pair_cache[key] = None
                                    else:
                                        # Set padanta=1 on final word of w1
                                        b_last, l_last, n_last, _ = MahesvaraISA.unpack(w1_raw[-1])
                                        w1 = w1_raw[:-1] + [MahesvaraISA.pack(b_last, l_last, n_last, 1)]
                                        w2 = w2_raw
                                        try:
                                            kind, fan_in = rp.junction_fan_in(w1, w2)
                                            pair_cache[key] = (kind, fan_in > 1)
                                        except KeyError:
                                            pair_cache[key] = None
                                res = pair_cache[key]
                                if res is not None:
                                    k_id, coll = res
                                    encodable_junctions += 1
                                    kind_counts[k_id] += 1
                                    if coll:
                                        ambiguous_junctions += 1
                        cur_unsandhied.clear()

            # Flush EOF sentence if file did not end with blank line
            if len(cur_unsandhied) >= 2:
                for a_str, b_str in zip(cur_unsandhied, cur_unsandhied[1:]):
                    total_adj_pairs += 1
                    res = pair_cache.get((a_str, b_str))
                    if res is not None:
                        k_id, coll = res
                        encodable_junctions += 1
                        kind_counts[k_id] += 1
                        if coll:
                            ambiguous_junctions += 1

    elapsed = time.perf_counter() - t_start

    tot_deva = sum(v[1] for v in genre_stats.values())
    tot_iast = sum(v[2] for v in genre_stats.values())
    tot_slp1 = sum(v[3] for v in genre_stats.values())
    tot_m6 = sum(v[4] for v in genre_stats.values())

    print("=" * 86)
    print("DIGITAL CORPUS OF SANSKRIT (DCS, HELLWIG 2010-2024) — FULL EMPIRICAL AUDIT")
    print("=" * 86)
    print(f"Works scanned:               {len(works):,}")
    print(f"CoNLL-U chapter files:       {chapter_files:,}")
    print(f"Annotated word tokens:       {total_words:,}")
    print(f"Total sentences (`# text`):  {total_sentences:,}")
    print(f"  Editorial/lacuna notes:    {editorial_sentences:,} ({100*editorial_sentences/total_sentences:.3f}%)")
    print(f"  Source OCR typo (`dḥ`):    {corrupt_source_typos:,}")
    print(f"  Valid Sanskrit sentences:  {valid_sentences:,}")
    print(f"Elapsed wall-clock time:     {elapsed:.2f}s")

    print("\n[TRACK 1] MAHESVARA-6 ZERO-METADATA SELF-FRAMING LOSSLESS ROUND-TRIP")
    print("-" * 86)
    print(f"Exact `decompress(compress(s)) == s`: {exact_roundtrips:,} / {valid_sentences:,} "
          f"({100.0 * exact_roundtrips / valid_sentences:.6f}%)")
    print(f"\nTotal Corpus Wire Size ({exact_roundtrips:,} sentences):")
    print(f"  UTF-8 Devanagari:  {tot_deva / 1e6:7.2f} MB  (baseline)")
    print(f"  UTF-8 IAST (DCS):  {tot_iast / 1e6:7.2f} MB  (Mahesvara-6 is {100*(1 - tot_m6/tot_iast):.2f}% smaller)")
    print(f"  8-bit ASCII SLP1:  {tot_slp1 / 1e6:7.2f} MB  (Mahesvara-6 is {100*(1 - tot_m6/tot_slp1):.2f}% smaller)")
    print(f"  Mahesvara-6:       {tot_m6   / 1e6:7.2f} MB  ({100*(1 - tot_m6/tot_deva):.2f}% smaller than UTF-8 Devanagari)")

    print("\nPer-Genre Breakdown:")
    print(f"  {'Genre':46s} {'Sents':>9s} {'Deva MB':>8s} {'IAST MB':>8s} {'SLP1 MB':>8s} {'M6 MB':>8s} {'smaller':>8s}")
    for g_label, (cnt, b_dev, b_ias, b_slp, b_m6) in sorted(genre_stats.items(), key=lambda x: -x[1][1]):
        red = 100.0 * (1.0 - b_m6 / b_dev)
        print(f"  {g_label:46s} {cnt:9,d} {b_dev/1e6:8.2f} {b_ias/1e6:8.2f} {b_slp/1e6:8.2f} {b_m6/1e6:8.2f} {red:7.2f}%")

    print("\n[TRACK 2] MANY-TO-ONE SANDHI COLLISION RATE ON DCS `Unsandhied` JUNCTIONS")
    print("-" * 86)
    print(f"Total adjacent `Unsandhied` pairs:    {total_adj_pairs:,}")
    print(f"In-domain phonological junctions:     {encodable_junctions:,}  (unique cached pairs: {len(pair_cache):,})")
    print(f"  Svara (6.1.x):                      {kind_counts[KIND_SVARA]:,}")
    print(f"  Hal / Tripadi (8.2-8.4):            {kind_counts[KIND_HAL]:,}")
    print(f"  Visarga (8.3.x):                    {kind_counts[KIND_VISARGA]:,}")
    print(f"Many-to-one (surface not uniquely invertible): {ambiguous_junctions:,} ({100.0 * ambiguous_junctions / encodable_junctions:.2f}%)")
    print("Max fan-in (bits): " + ", ".join(f"{n}={rp.tables[k].max_class} ({rp.tables[k].hist_bits} b)"
                                            for n, k in (("svara", 0), ("hal", 1), ("visarga", 2))))

    assert exact_roundtrips == valid_sentences, "Expected 100% lossless round-trip on all valid DCS sentences!"

    summary = {
        "works": len(works),
        "chapter_files": chapter_files,
        "annotated_words": total_words,
        "total_sentences": total_sentences,
        "valid_sanskrit_sentences": valid_sentences,
        "exact_roundtrips": exact_roundtrips,
        "utf8_devanagari_bytes": tot_deva,
        "utf8_iast_bytes": tot_iast,
        "slp1_bytes": tot_slp1,
        "mahesvara6_bytes": tot_m6,
        "reduction_vs_devanagari_pct": round(100.0 * (1.0 - tot_m6 / tot_deva), 2),
        "reduction_vs_iast_pct": round(100.0 * (1.0 - tot_m6 / tot_iast), 2),
        "reduction_vs_slp1_pct": round(100.0 * (1.0 - tot_m6 / tot_slp1), 2),
        "dcs_unsandhied_junctions": encodable_junctions,
        "dcs_ambiguous_junctions": ambiguous_junctions,
        "dcs_ambiguous_pct": round(100.0 * ambiguous_junctions / encodable_junctions, 2),
        "junction_kinds": {
            "svara": kind_counts[KIND_SVARA],
            "hal": kind_counts[KIND_HAL],
            "visarga": kind_counts[KIND_VISARGA],
        },
    }
    out_json = ROOT / "verify" / "dcs_benchmark_results.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved audited JSON metrics -> {out_json}")
    print("ALL DCS CORPUS CHECKS PASSED (100.0000%)")


if __name__ == "__main__":
    main()
