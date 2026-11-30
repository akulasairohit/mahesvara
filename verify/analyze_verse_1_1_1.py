"""Analyze Rigveda 1.1.1 (Agni hymn, first verse) through the Layer 0 -> Pingala -> Sandhi stack."""
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "verify"))

from mahesvara_isa import MahesvaraISA
from pingala_core import (Layer0VerseCompressor, PingalaProsodyCore, meru_rank, meru_unrank,
                          nasta, uddista, GANA_MAP)
from reverse_sandhi import DeterministicReverseSandhi
from test_rigveda_full import clean_vedic_text
from test_vedaweb_ground_truth import count_syllables_latin

isa = MahesvaraISA()
rv = json.loads((ROOT / "corpora" / "rigveda.json").read_text(encoding="utf-8"))
truth = json.loads((ROOT / "corpora" / "vedaweb_truth.json").read_text(encoding="utf-8"))
e = rv["01.001.01"]
raw = e["samh_dev_acc"]
samh = clean_vedic_text(raw)
pada = clean_vedic_text(e["pada_dev_acc"])

print("ORIGINAL (with pitch accents):", raw)
print("CLEANED  (Layer 0 input)     :", samh)
print("PADAPATHA (scholars' split)  :", pada)

# ---- 1. Layer 0
print("\n--- 1. LAYER 0: 10-bit phoneme words (first word) ---")
w0 = isa.encode_devanagari("अग्निम्")
for w in w0:
    b, l, n, p = MahesvaraISA.unpack(w)
    print(f"  {w:010b}  base={b:2d} len={l} nasal={n} padanta={p}  -> {isa.decode_devanagari([w])!r}")
all_words = isa.encode_devanagari(samh.replace(" । ", " ").replace(" ॥", "").replace(" ", ""))
print(f"  whole verse = {len(all_words)} phonemes x 10 bits = {len(all_words)*10} bits")

# ---- 2. Sandhi: reverse split verified against Padapatha vocabulary
print("\n--- 2. SANDHI: split each Samhita word, certified by forward Boolean cores ---")
rs = DeterministicReverseSandhi(isa)
pada_words = set()
for w in re.split(r"[\s।॥]+", pada):
    if not w:
        continue
    for part in w.split("ऽ"):
        pada_words.add(part)
lex = set(pada_words)
for tok in samh.replace("।", " ").replace("॥", " ").split():
    t = tok[:-1] + "म्" if tok.endswith("ं") else tok
    t = t.replace("ं", "म्") if False else t
    splits = rs.split_verified(t, lexicon=lex)
    shown = sorted({(s.word1, s.word2, s.rule) for s in splits})[:3]
    print(f"  {tok:14s} -> {shown if shown else 'no split needed / none found in verse vocabulary'}")

# ---- 3. Prosody
print("\n--- 3. PINGALA PROSODY (pure-Boolean Guru/Laghu scan) ---")
pc = PingalaProsodyCore(isa)
words = samh.replace(" । ", " ").replace(" ॥", "").split()
padas = [" ".join(words[0:2]), " ".join(words[2:4]), " ".join(words[4:6])]
all_bits = []
for i, p in enumerate(padas, 1):
    r = pc.scan_devanagari(p)
    all_bits += r.bits
    s = "".join("G" if b else "L" for b in r.bits)
    print(f"  pada {i}: {p:28s} {len(r.bits)} syllables  {s}")
full = pc.scan_devanagari(samh)
print(f"  full verse: {len(full.bits)} syllables, Guru={sum(full.bits)}, Laghu={len(full.bits)-sum(full.bits)}")
print("  3-bit ganas:", full.ganas, "remainder", full.remainder)
print("  => 3 padas x 8 syllables = 24 = Gayatri")
vnh = truth["01.001.01"]["vnh"]
print("  scholars' metrically restored text (van Nooten-Holland):", vnh,
      "->", sum(count_syllables_latin(l) for l in vnh), "syllables")

# ---- 4. Combinatorics
print("\n--- 4. PINGALA CH.8: Nasta / Uddista / Meru ---")
bits = full.bits
idx = uddista(bits)
print(f"  Uddista (8.26-27): this pattern is #{idx:,} of {1 << len(bits):,} possible 24-syllable L/G patterns")
assert nasta(idx, len(bits)) == bits
print("  Nasta (8.24-25) recovers the exact pattern from that number: OK")
rank, n, k = meru_rank(bits)
from math import comb, ceil, log2
print(f"  Meru (8.34): {n} syllables, {k} Guru -> rank {rank:,} of C({n},{k}) = {comb(n,k):,}; "
      f"needs {ceil(log2(comb(n, k)))} bits (+ k) instead of {n}")
assert meru_unrank(rank, n, k) == bits

# ---- 5. Compression
print("\n--- 5. LAYER 0 6-bit LOSSLESS CODEC ---")
comp = Layer0VerseCompressor(isa)
packed, sc = comp.compress(samh)
assert comp.decompress(packed, sc) == samh
print(f"  UTF-8 with accents: {len(raw.encode('utf-8'))} bytes | cleaned UTF-8: {len(samh.encode('utf-8'))} bytes | "
      f"Layer 0: {len(packed)} bytes ({sc} six-bit symbols), round-trip exact")
