"""
Mahesvara Sutra 10-Bit Phoneme ISA Compiler.

Directly parses `mahesvara_sutrani.txt` to build:
  - 6-bit base phoneme indices (0..41 from the 14 Mahesvara Sutras; 42..45 special)
  - 10-bit phoneme register packing/unpacking:
      bits [5:0] = base (6 bits)
      bits [7:6] = len  (2 bits: 0=short, 1=long, 2=pluta)
      bit  [8]   = nasal (1 bit)
      bit  [9]   = padanta (1 bit, word boundary)
  - Automatic Pratyahara [L, R] range compiler (Panini 1.1.71)
  - Lossless Devanagari <-> 10-bit phoneme stream codec
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

LEN_SHORT = 0
LEN_LONG = 1
LEN_PLUTA = 2

BASE_ANUSVARA = 43
BASE_VISARGA = 44
BASE_AVAGRAHA = 45
BASE_NULL = 46
BASE_JIHVAMULIYA = 47
BASE_UPADHMANIYA = 48
BASE_VEDIC_LLA = 49  # Vedic ळ (retroflex lateral, e.g. अग्निमीळे)

HALANT = "्"

# Independent vowel -> (canonical base Devanagari vowel, length)
INDEPENDENT_VOWELS: Dict[str, Tuple[str, int]] = {
    "अ": ("अ", LEN_SHORT),
    "आ": ("अ", LEN_LONG),
    "इ": ("इ", LEN_SHORT),
    "ई": ("इ", LEN_LONG),
    "उ": ("उ", LEN_SHORT),
    "ऊ": ("उ", LEN_LONG),
    "ऋ": ("ऋ", LEN_SHORT),
    "ॠ": ("ऋ", LEN_LONG),
    "ऌ": ("ऌ", LEN_SHORT),
    "ए": ("ए", LEN_LONG),
    "ऐ": ("ऐ", LEN_LONG),
    "ओ": ("ओ", LEN_LONG),
    "औ": ("औ", LEN_LONG),
}

# Dependent vowel matra -> (canonical base Devanagari vowel, length)
MATRA_TO_VOWEL: Dict[str, Tuple[str, int]] = {
    "ा": ("अ", LEN_LONG),
    "ि": ("इ", LEN_SHORT),
    "ी": ("इ", LEN_LONG),
    "ु": ("उ", LEN_SHORT),
    "ू": ("उ", LEN_LONG),
    "ृ": ("ऋ", LEN_SHORT),
    "ॄ": ("ऋ", LEN_LONG),
    "ॢ": ("ऌ", LEN_SHORT),
    "े": ("ए", LEN_LONG),
    "ै": ("ऐ", LEN_LONG),
    "ो": ("ओ", LEN_LONG),
    "ौ": ("औ", LEN_LONG),
}

VOWEL_TO_INDEPENDENT: Dict[Tuple[str, int], str] = {
    v: k for k, v in INDEPENDENT_VOWELS.items()
}
VOWEL_TO_MATRA: Dict[Tuple[str, int], str] = {
    v: k for k, v in MATRA_TO_VOWEL.items()
}


@dataclass(frozen=True)
class Pratyahara:
    name: str
    start: int
    end: int
    include_ha9: bool
    phonemes: Tuple[str, ...]


class MahesvaraISA:
    def __init__(self, sutrani_path: str | Path | None = None):
        if sutrani_path is None:
            sutrani_path = Path(__file__).resolve().parent.parent / "mahesvara_sutrani.txt"
        self.sutrani_path = Path(sutrani_path)
        self.sutras: List[Tuple[List[str], str]] = []
        self.linear_phonemes: List[str] = []  # length 42 (indices 0..41)
        self.marker_end_indices: List[Tuple[str, int]] = []  # (marker, inclusive end idx)
        self.char_to_base: Dict[str, int] = {}
        self.base_to_char: Dict[int, str] = {}
        self._parse()

    def _parse(self) -> None:
        lines = [
            ln.strip()
            for ln in self.sutrani_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        assert len(lines) == 14, f"Expected 14 Mahesvara Sutras, found {len(lines)}"

        for line in lines:
            tokens = line.split()
            marker = tokens[-1]
            phonemes = tokens[:-1]
            assert marker.endswith(HALANT), f"Expected it-marker ending in halant: {marker}"
            self.sutras.append((phonemes, marker))
            for ph in phonemes:
                idx = len(self.linear_phonemes)
                self.linear_phonemes.append(ph)
                # Canonicalize duplicate 'ह' to its first occurrence (idx 9)
                if ph not in self.char_to_base:
                    self.char_to_base[ph] = idx
                    self.base_to_char[idx] = ph
            self.marker_end_indices.append((marker, len(self.linear_phonemes) - 1))

        assert len(self.linear_phonemes) == 43, (
            f"Expected 43 linear phonemes (42 unique + duplicate ha), found {len(self.linear_phonemes)}"
        )
        self.base_to_char[BASE_ANUSVARA] = "ं"
        self.base_to_char[BASE_VISARGA] = "ः"
        self.base_to_char[BASE_AVAGRAHA] = "ऽ"
        self.base_to_char[BASE_NULL] = ""
        self.base_to_char[BASE_JIHVAMULIYA] = "ᳵ"
        self.base_to_char[BASE_UPADHMANIYA] = "ᳶ"
        self.base_to_char[BASE_VEDIC_LLA] = "ळ"
        self.char_to_base["ं"] = BASE_ANUSVARA
        self.char_to_base["ः"] = BASE_VISARGA
        self.char_to_base["ऽ"] = BASE_AVAGRAHA
        self.char_to_base["ᳵ"] = BASE_JIHVAMULIYA
        self.char_to_base["ᳶ"] = BASE_UPADHMANIYA
        self.char_to_base["ळ"] = BASE_VEDIC_LLA

    def pratyahara(self, name: str, start_char: str, it_marker: str, occurrence: int = 1) -> Pratyahara:
        """Compile a Pratyahara (start_char + it_marker) into a [L, R] hardware range."""
        if start_char not in self.char_to_base:
            raise ValueError(f"Unknown start phoneme: {start_char}")
        start_idx = self.char_to_base[start_char]

        # Find the requested occurrence of it_marker after start_idx
        matches = [
            end_idx
            for marker, end_idx in self.marker_end_indices
            if marker == it_marker and end_idx >= start_idx
        ]
        if len(matches) < occurrence:
            raise ValueError(f"Marker {it_marker} (occ {occurrence}) not found after {start_char}")
        end_idx = matches[occurrence - 1]

        # Handle duplicate 'ह' at idx 9 and idx 42
        include_ha9 = (end_idx == 42 and start_idx > 9)
        members = tuple(dict.fromkeys(self.linear_phonemes[start_idx : end_idx + 1]))
        return Pratyahara(
            name=name,
            start=start_idx,
            end=end_idx,
            include_ha9=include_ha9,
            phonemes=members,
        )

    def standard_pratyaharas(self) -> Dict[str, Pratyahara]:
        return {
            "ac": self.pratyahara("ac", "अ", "च्"),
            "ak": self.pratyahara("ak", "अ", "क्"),
            "ik": self.pratyahara("ik", "इ", "क्"),
            "ec": self.pratyahara("ec", "ए", "च्"),
            "eng": self.pratyahara("eng", "ए", "ङ्"),
            "aic": self.pratyahara("aic", "ऐ", "च्"),
            "yan": self.pratyahara("yan", "य", "ण्"),
            "hal": self.pratyahara("hal", "ह", "ल्"),
            "jhal": self.pratyahara("jhal", "झ", "ल्"),
            "jas": self.pratyahara("jas", "ज", "श्"),
            "khar": self.pratyahara("khar", "ख", "र्"),
        }

    @staticmethod
    def pack(base: int, length: int = LEN_SHORT, nasal: int = 0, padanta: int = 0) -> int:
        assert 0 <= base <= 63
        assert 0 <= length <= 3
        assert nasal in (0, 1)
        assert padanta in (0, 1)
        return (base & 0x3F) | ((length & 0x3) << 6) | ((nasal & 0x1) << 8) | ((padanta & 0x1) << 9)

    @staticmethod
    def unpack(word: int) -> Tuple[int, int, int, int]:
        base = word & 0x3F
        length = (word >> 6) & 0x3
        nasal = (word >> 8) & 0x1
        padanta = (word >> 9) & 0x1
        return base, length, nasal, padanta

    def encode_devanagari(self, text: str, padanta_last: bool = False) -> List[int]:
        """Encode a Devanagari word into a list of 10-bit ISA phoneme words."""
        words: List[int] = []
        chars = list(text.strip())
        i = 0
        while i < len(chars):
            ch = chars[i]
            if ch in INDEPENDENT_VOWELS:
                base_ch, length = INDEPENDENT_VOWELS[ch]
                words.append(self.pack(self.char_to_base[base_ch], length=length))
                i += 1
            elif ch in self.char_to_base and ((9 <= self.char_to_base[ch] <= 42) or self.char_to_base[ch] == BASE_VEDIC_LLA):
                # Consonant (including Vedic ळ)
                words.append(self.pack(self.char_to_base[ch], length=LEN_SHORT))
                nxt = chars[i + 1] if i + 1 < len(chars) else ""
                if nxt == HALANT:
                    i += 2
                elif nxt in MATRA_TO_VOWEL:
                    base_ch, length = MATRA_TO_VOWEL[nxt]
                    words.append(self.pack(self.char_to_base[base_ch], length=length))
                    i += 2
                else:
                    # Inherent short 'अ'
                    words.append(self.pack(self.char_to_base["अ"], length=LEN_SHORT))
                    i += 1
            elif ch in ("ं", "ः", "ऽ", "ᳵ", "ᳶ"):
                words.append(self.pack(self.char_to_base[ch]))
                i += 1
            elif ch == "ँ":
                # Set nasal bit on preceding phoneme
                if words:
                    b, l, _, p = self.unpack(words[-1])
                    words[-1] = self.pack(b, l, nasal=1, padanta=p)
                i += 1
            elif ch == "३":
                # Set pluta length on preceding vowel
                if words:
                    b, _, n, p = self.unpack(words[-1])
                    words[-1] = self.pack(b, LEN_PLUTA, nasal=n, padanta=p)
                i += 1
            else:
                raise ValueError(f"Unsupported Devanagari char: {ch!r} in {text!r}")

        if padanta_last and words:
            b, l, n, _ = self.unpack(words[-1])
            words[-1] = self.pack(b, l, n, padanta=1)
        return words

    def decode_devanagari(self, words: List[int]) -> str:
        """Decode a list of 10-bit ISA phoneme words back to Devanagari."""
        out: List[str] = []
        i = 0
        while i < len(words):
            base, length, _nasal, _pad = self.unpack(words[i])
            if base == BASE_NULL:
                i += 1
                continue
            if base <= 8:
                # Independent vowel
                base_ch = self.base_to_char[base]
                eff_len = LEN_LONG if (base >= 5 or length == LEN_PLUTA) else length
                s = VOWEL_TO_INDEPENDENT[(base_ch, eff_len)]
                if length == LEN_PLUTA:
                    s += "३"
                if _nasal:
                    s += "ँ"
                out.append(s)
                i += 1
            elif (9 <= base <= 42) or base == BASE_VEDIC_LLA:
                # Consonant (including Vedic ळ)
                cons = self.base_to_char[base]
                if i + 1 < len(words):
                    nb, nl, nn, _ = self.unpack(words[i + 1])
                    if nb <= 8:
                        v_ch = self.base_to_char[nb]
                        eff_len = LEN_LONG if (nb >= 5 or nl == LEN_PLUTA) else nl
                        if v_ch == "अ" and eff_len == LEN_SHORT:
                            s = cons
                        else:
                            s = cons + VOWEL_TO_MATRA[(v_ch, eff_len)]
                        if nl == LEN_PLUTA:
                            s += "३"
                        if nn:
                            s += "ँ"
                        out.append(s)
                        i += 2
                        continue
                out.append(cons + HALANT + ("ँ" if _nasal else ""))
                i += 1
            else:
                out.append(self.base_to_char[base] + ("ँ" if _nasal else ""))
                i += 1
        return "".join(out)


if __name__ == "__main__":
    isa = MahesvaraISA()
    print(f"Loaded {len(isa.linear_phonemes)} base phonemes from {isa.sutrani_path.name}")
    for name, pr in isa.standard_pratyaharas().items():
        ha_note = " OR base==9" if pr.include_ha9 else ""
        print(f"  {name:>4s}: [{pr.start:2d}..{pr.end:2d}]{ha_note} -> {' '.join(pr.phonemes)}")
