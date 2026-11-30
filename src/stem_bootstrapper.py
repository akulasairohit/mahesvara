"""
Self-Bootstrapping Sanskrit Stem ROM Builder (Zero External Dictionaries).

Seeded exclusively from workspace ground truth:
  - All 26 files of `ganapatha/*.txt`
  - All 2,257 verbal roots of `dhatupatha/01.txt - 10.txt`

Then ingests verified Sanskrit texts (e.g. `corpora/bhagavad_gita.json`),
extracts candidate stems via deterministic Subanta stripping + forward-regeneration
certification, runs iterative forward-verified Reverse Sandhi splitting until
a fixed point is reached, and packs the resulting Stem ROM in Layer 0 6-bit format.
"""

from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "verify"))

from dhatupatha_rom import DhatupathaROM
from full_subanta_engine import FullSubantaEngine, STEM_ENDINGS
from mahesvara_isa import LEN_SHORT, MahesvaraISA
from pingala_core import Layer0VerseCompressor
from reverse_sandhi import DeterministicReverseSandhi
from test_bhagavad_gita import clean_verse_text


class SelfBootstrappingStemROM:
    """100% self-contained, forward-certified Sanskrit Stem ROM builder."""

    def __init__(self) -> None:
        self.isa = MahesvaraISA()
        self.dhatu_rom = DhatupathaROM(self.isa)
        self.subanta = FullSubantaEngine(self.isa)
        self.rev_sandhi = DeterministicReverseSandhi(self.isa)
        self.comp = Layer0VerseCompressor(self.isa)

        # Certified stem sets
        self.ganapatha_stems: Set[str] = set()
        self.dhatu_stems: Set[str] = set()
        self.bootstrapped_stems: Dict[str, str] = {}  # stem -> stem_class
        self.verified_surface_forms: Set[str] = set()
        self._corpus_tokens: Set[str] = set()

        # Precompute suffix stripping table in Layer 0 phoneme space across vowel, r, and consonant stems
        self._compiled_endings: List[Tuple[str, List[int], int, int, str, List[Tuple[int, int]]]] = []
        cls_tail_words: Dict[str, List[int]] = {
            "ii_fem":   [MahesvaraISA.pack(1, 1)],
            "uu_fem":   [MahesvaraISA.pack(2, 1)],
            "i_masc":   [MahesvaraISA.pack(1, 0)],
            "u_masc":   [MahesvaraISA.pack(2, 0)],
            "r_agent":  [MahesvaraISA.pack(3, 0)],
            "r_kin":    [MahesvaraISA.pack(3, 0)],
            "an_masc":  [MahesvaraISA.pack(0, 0), MahesvaraISA.pack(18, 0)],
            "an_neut":  [MahesvaraISA.pack(0, 0), MahesvaraISA.pack(18, 0)],
            "as_neut":  [MahesvaraISA.pack(0, 0), MahesvaraISA.pack(41, 0)],
            "as_masc":  [MahesvaraISA.pack(0, 0), MahesvaraISA.pack(41, 0)],
            "at_masc":  [MahesvaraISA.pack(0, 0), MahesvaraISA.pack(36, 0)],
            "mat_masc": [MahesvaraISA.pack(0, 0), MahesvaraISA.pack(36, 0)],
            "in_masc":  [MahesvaraISA.pack(1, 0), MahesvaraISA.pack(18, 0)],
            "aa_fem":   [MahesvaraISA.pack(0, 1)],
            "a_masc":   [MahesvaraISA.pack(0, 0)],
            "a_neut":   [MahesvaraISA.pack(0, 0)],
        }
        # Order specific consonant/close-vowel stems ahead of catch-all a-stems
        ordered_classes = [
            "in_masc", "mat_masc", "at_masc", "as_neut", "as_masc",
            "r_agent", "r_kin", "ii_fem", "uu_fem",
            "i_masc", "u_masc", "aa_fem", "a_masc", "a_neut",
        ]
        for cls in ordered_classes:
            table = STEM_ENDINGS[cls]
            tail_w = cls_tail_words[cls]
            for row_idx, row in enumerate(table):
                for col_idx, end in enumerate(row):
                    if not end:
                        continue
                    end_words = self.subanta._encode_ending(end)
                    end_unpacked = [(MahesvaraISA.unpack(ew)[0], MahesvaraISA.unpack(ew)[1]) for ew in end_words]
                    self._compiled_endings.append((cls, tail_w, row_idx, col_idx, end, end_unpacked))

        # Dynamic -अन् endings (6.4.8 / 6.4.134 / 8.2.7)
        self._an_endings: List[Tuple[str, List[Tuple[int, int]]]] = []
        for suf in ("आ", "आनौ", "आनः", "आनम्", "आनि", "अनि", "अना", "अने", "अनः", "अनोः", "अनाम्",
                    "अभ्याम्", "अभिः", "अभ्यः", "असु", "अन्"):
            sw = self.subanta._encode_ending(suf)
            self._an_endings.append((suf, [(MahesvaraISA.unpack(x)[0], MahesvaraISA.unpack(x)[1]) for x in sw]))

        # Dynamic stop-consonant vowel/bhyam endings (e.g. मरुता/मरुद्भिः/वाचा/वाग्भिः)
        self._stop_vow_endings: List[Tuple[str, List[Tuple[int, int]]]] = []
        for suf in ("औ", "अः", "अम्", "आ", "ए", "ओः", "आम्", "इ"):
            sw = self.subanta._encode_ending(suf)
            self._stop_vow_endings.append((suf, [(MahesvaraISA.unpack(x)[0], MahesvaraISA.unpack(x)[1]) for x in sw]))

        self._decline_cache: Dict[Tuple[str, str], List[List[str]]] = {}
        self._form_set_cache: Dict[Tuple[str, str], Set[str]] = {}

    def _get_decl_and_forms(self, stem: str, cls: str) -> Tuple[List[List[str]], Set[str]]:
        key = (stem, cls)
        decl = self._decline_cache.get(key)
        if decl is None:
            decl = self.subanta.decline(stem, cls)
            self._decline_cache[key] = decl
            self._form_set_cache[key] = {f for row in decl for f in row if f}
        return decl, self._form_set_cache[key]

    def load_seed_from_ground_truth(self) -> Tuple[int, int]:
        """Seed strictly from `ganapatha/*.txt` (26 files) and `dhatupatha/` (2,257 roots)."""
        for gp_file in sorted((ROOT / "ganapatha").glob("*.txt")):
            for line in gp_file.read_text(encoding="utf-8").splitlines():
                if "\t" not in line:
                    continue
                _, body = line.split("\t", 1)
                for raw_tok in body.split("।"):
                    tok = raw_tok.strip(" ।॥\t\n")
                    if not tok or " " in tok:
                        continue
                    try:
                        # Validate strictly through Layer 0 Mahesvara ISA
                        self.isa.encode_devanagari(tok)
                        self.ganapatha_stems.add(tok)
                        self.verified_surface_forms.add(tok)
                    except Exception:
                        pass

        for entry in self.dhatu_rom.entries:
            self.dhatu_stems.add(entry.clean_text)

        return len(self.ganapatha_stems), len(self.dhatu_stems)

    def _try_certify_token(self, token: str) -> Tuple[str, str] | None:
        """
        Extract forward-certified candidate stems from `token` and rank deterministically
        by Paradigm Constellation Cardinality (number of distinct declined forms attested
        in the corpus) + Ganapatha seed membership.
        """
        try:
            tok_words = self.isa.encode_devanagari(token)
        except Exception:
            return None
        if len(tok_words) < 4:  # Skip tiny 1-syllable fragments
            return None

        tok_unpacked = [(MahesvaraISA.unpack(tw)[0], MahesvaraISA.unpack(tw)[1]) for tw in tok_words]
        n_tok = len(tok_words)
        candidates: List[Tuple[int, int, str, str]] = []
        seen_cands: Set[Tuple[str, str]] = set()

        def score_and_add(cand_stem: str, cls: str, prio: int) -> None:
            if (cand_stem, cls) in seen_cands:
                return
            seen_cands.add((cand_stem, cls))
            try:
                _, forms = self._get_decl_and_forms(cand_stem, cls)
            except Exception:
                return
            if token not in forms:
                return
            constellation = len(forms & self._corpus_tokens) if self._corpus_tokens else 1
            gp_bonus = 100 if cand_stem in self.ganapatha_stems else 0
            candidates.append((gp_bonus + constellation, prio, cand_stem, cls))

        # 1. Check -अन् stems (an_masc / an_neut) — require >=2 attested forms or Ganapatha seed
        an_tail = [MahesvaraISA.pack(0, 0), MahesvaraISA.pack(18, 0)]
        for suf, end_unpacked in self._an_endings:
            n_end = len(end_unpacked)
            if n_tok <= n_end + 1:
                continue
            tail = tok_unpacked[n_tok - n_end:]
            if all((tb == eb or (tb == 17 and eb == 18)) and tl == el for (tb, tl), (eb, el) in zip(tail, end_unpacked)):
                cand_w = tok_words[:n_tok - n_end] + an_tail
                if len(cand_w) >= 4:
                    try:
                        cs = self.isa.decode_devanagari(cand_w)
                        for a_cls, a_pr in (("an_masc", 12), ("an_neut", 11)):
                            _, forms = self._get_decl_and_forms(cs, a_cls)
                            constel = len(forms & self._corpus_tokens) if self._corpus_tokens else 1
                            if constel >= 2 or (cs in self.ganapatha_stems):
                                score_and_add(cs, a_cls, a_pr)
                    except Exception:
                        pass

        # 2. Check all 14 table-driven classes in STEM_ENDINGS
        cls_prio = {
            "in_masc": 14, "mat_masc": 13, "at_masc": 13,
            "as_neut": 10, "as_masc": 9, "r_agent": 8, "r_kin": 8,
            "ii_fem": 6, "uu_fem": 6, "i_masc": 5, "u_masc": 5,
            "aa_fem": 4, "a_masc": 2, "a_neut": 1,
        }
        for cls, tail_w, row_idx, col_idx, end, end_unpacked in self._compiled_endings:
            n_end = len(end_unpacked)
            if n_tok <= n_end + 1:
                continue
            tail = tok_unpacked[n_tok - n_end:]
            match = True
            for (tb, tl), (eb, el) in zip(tail, end_unpacked):
                if not ((tb == eb or (tb == 17 and eb == 18)) and tl == el):
                    match = False
                    break
            if not match:
                continue

            prefix = tok_words[:n_tok - n_end]
            if cls in ("a_masc", "a_neut") and end[0] in ("ः", "म", "स"):
                cand_words = prefix
            else:
                cand_words = prefix + tail_w

            if len(cand_words) < 3:
                continue
            try:
                cand_stem = self.isa.decode_devanagari(cand_words)
            except Exception:
                continue
            if (cand_stem, cls) in seen_cands:
                continue
            try:
                decl, forms = self._get_decl_and_forms(cand_stem, cls)
            except Exception:
                continue
            if decl[row_idx][col_idx] == token:
                seen_cands.add((cand_stem, cls))
                constellation = len(forms & self._corpus_tokens) if self._corpus_tokens else 1
                gp_bonus = 100 if cand_stem in self.ganapatha_stems else 0
                # Newly added consonant/r/ii/uu classes require >=2 attested paradigm forms (or Ganapatha seed)
                if cls not in ("a_masc", "a_neut", "aa_fem", "i_masc", "u_masc") and constellation < 2 and gp_bonus == 0:
                    continue
                candidates.append((gp_bonus + constellation, cls_prio[cls], cand_stem, cls))

        # 3. Check stop-final consonant stems (-त् 36, -द् 28, -च् 34, -ज् 24) when multi-form attested or Ganapatha-seeded
        for suf, end_unpacked in self._stop_vow_endings:
            n_end = len(end_unpacked)
            if n_tok <= n_end + 1:
                continue
            tail = tok_unpacked[n_tok - n_end:]
            if all((tb == eb or (tb == 17 and eb == 18)) and tl == el for (tb, tl), (eb, el) in zip(tail, end_unpacked)):
                cand_w = tok_words[:n_tok - n_end]
                if len(cand_w) >= 3 and MahesvaraISA.unpack(cand_w[-1])[0] in (36, 28, 34, 24):
                    try:
                        cs = self.isa.decode_devanagari(cand_w)
                        _, forms = self._get_decl_and_forms(cs, "stop_masc")
                        constellation = len(forms & self._corpus_tokens) if self._corpus_tokens else 1
                        gp_bonus = 100 if cs in self.ganapatha_stems else 0
                        if token in forms and (constellation >= 2 or gp_bonus > 0):
                            candidates.append((gp_bonus + constellation, 7, cs, "stop_masc"))
                    except Exception:
                        pass

        if not candidates:
            return None
        candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return candidates[0][2], candidates[0][3]

    def bootstrap_corpus(self, texts: List[str], max_passes: int = 5) -> List[Tuple[int, int, int]]:
        """
        Monotonically bootstrap verified stems & reverse-sandhi splits until fixed point.
        Returns per-pass stats: [(pass_num, new_stems, new_sandhi_splits)].
        """
        # Collect all clean Devanagari tokens
        tokens: Set[str] = set()
        for txt in texts:
            for tok in re.split(r"[\s।॥\n]+", txt):
                tok = tok.strip()
                if not tok:
                    continue
                try:
                    self.isa.encode_devanagari(tok)
                    tokens.add(tok)
                except Exception:
                    pass
        self._corpus_tokens = set(tokens)

        history: List[Tuple[int, int, int]] = []
        known_tokens = set(self.verified_surface_forms)
        discovered_splits: Set[Tuple[str, str, str]] = set()

        for p in range(1, max_passes + 1):
            self._corpus_tokens = set(tokens)
            new_stems = 0
            new_splits = 0

            # Step A: Direct forward-certified morphological stem extraction
            for tok in sorted(tokens):
                if tok in self.ganapatha_stems:
                    known_tokens.add(tok)
                    continue
                cert = self._try_certify_token(tok)
                if cert is not None:
                    stem, cls = cert
                    if stem not in self.bootstrapped_stems and stem not in self.ganapatha_stems:
                        self.bootstrapped_stems[stem] = cls
                        new_stems += 1
                    known_tokens.add(tok)
                    known_tokens.add(stem)

            # Step B: Forward-verified Reverse Sandhi splitting using ONLY our own known_tokens!
            unresolved = sorted(tokens - known_tokens)
            for tok in unresolved:
                splits = self.rev_sandhi.split_verified(tok, lexicon=known_tokens)
                for sp in splits:
                    key = (tok, sp.word1, sp.word2)
                    if key not in discovered_splits:
                        discovered_splits.add(key)
                        new_splits += 1
                        known_tokens.add(tok)
                        tokens.add(sp.word1)
                        tokens.add(sp.word2)

            history.append((p, new_stems, new_splits))
            if new_stems == 0 and new_splits == 0:
                break  # Fixed point reached!

        self.verified_surface_forms = known_tokens
        self.discovered_splits = discovered_splits
        return history

    def pack_stem_rom_bytes(self) -> Tuple[bytes, int]:
        """Pack the entire self-bootstrapped Stem ROM in Layer 0 6-bit format."""
        all_stems = sorted(self.ganapatha_stems | set(self.bootstrapped_stems.keys()))
        joined = "\n".join(all_stems)
        return self.comp.compress(joined)


if __name__ == "__main__":
    boot = SelfBootstrappingStemROM()
    n_gp, n_dh = boot.load_seed_from_ground_truth()
    print(f"Seeded strictly from local ground truth (ZERO external dictionaries):")
    print(f"  Ganapatha (26 files): {n_gp:,} verified stems/indeclinables")
    print(f"  Dhatupatha (10 files): {n_dh:,} verified verbal roots")

    bg_path = ROOT / "corpora" / "bhagavad_gita.json"
    entries = json.loads(bg_path.read_text(encoding="utf-8"))
    clean_texts = [clean_verse_text(e["text"])[0] for e in entries]

    hist = boot.bootstrap_corpus(clean_texts)
    print("\nBootstrapping Fixed-Point Trace on Bhagavad Gita (701 entries):")
    for p, ns, nsp in hist:
        print(f"  Pass {p}: +{ns:,} newly certified stems, +{nsp:,} newly verified reverse-sandhi splits")

    total_stems = len(boot.ganapatha_stems | set(boot.bootstrapped_stems.keys()))
    packed, sc = boot.pack_stem_rom_bytes()
    raw_u8 = "\n".join(sorted(boot.ganapatha_stems | set(boot.bootstrapped_stems.keys()))).encode("utf-8")
    assert boot.comp.decompress(packed, sc) == raw_u8.decode("utf-8")

    print(f"\nSelf-Bootstrapped Stem ROM Summary:")
    print(f"  Total unique verified stems: {total_stems:,} ({n_gp:,} Ganapatha + {len(boot.bootstrapped_stems):,} Gita-bootstrapped)")
    print(f"  Sample Gita-discovered stems: {', '.join(sorted(boot.bootstrapped_stems.keys())[:15])}")
    if boot.discovered_splits:
        print(f"  Sample verified Gita sandhi splits ({len(boot.discovered_splits)} total):")
        for tok, w1, w2 in sorted(boot.discovered_splits)[:8]:
            print(f"    {tok} -> {w1} + {w2}")
    print(f"  Packed Layer 0 6-bit Stem ROM: {len(packed):,} bytes ({len(packed)/1024:.2f} KB, "
          f"-{(1 - len(packed)/len(raw_u8))*100:.1f}% vs {len(raw_u8):,}B UTF-8, 100% lossless)")
