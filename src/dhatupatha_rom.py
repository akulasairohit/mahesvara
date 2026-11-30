"""
Stage 0: Full 10-Gana Dhatupatha Root ROM + Adhyaya 1 It-Lopa (1.3.2-1.3.9).

Parses all 10 files (`dhatupatha/01.txt` - `10.txt`) into a compact hardware ROM
indexed by 11-bit `root_id` (0..2047) on the Layer 0 10-bit Mahesvara Phoneme Bus.
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from mahesvara_isa import LEN_SHORT, MahesvaraISA

# It-marker consonants stripped by 1.3.3 (halantyam) when at end of upadesa root
HAL_IT_MARKERS = {
    14: "nit_pal",   # ञ् (ubhayapada 1.3.72)
    16: "nit_vel",   # ङ् (atmanepada 1.3.12)
    35: "tit",       # ट्
    37: "kit",       # क्
    38: "pit",       # प्
}


@dataclass(frozen=True)
class DhatuEntry:
    root_id: int
    gana: int
    raw_headword: str
    gloss: str
    clean_words: Tuple[int, ...]     # Layer 0 10-bit phoneme words after It-Lopa
    clean_text: str                  # Decoded Devanagari root after It-Lopa
    is_atmanepada: bool              # 1.3.12 anudattangita atmanepadam
    is_ubhayapada: bool              # 1.3.72 svaritanitah
    it_tags: Tuple[str, ...]


class DhatupathaROM:
    """Hardware-compiled Root ROM over all 10 ganas of `dhatupatha/`."""

    def __init__(self, isa: MahesvaraISA | None = None, dhatu_dir: Path | None = None):
        self.isa = isa or MahesvaraISA()
        if dhatu_dir is None:
            dhatu_dir = Path(__file__).resolve().parent.parent / "dhatupatha"
        self.dhatu_dir = Path(dhatu_dir)
        self.entries: List[DhatuEntry] = []
        self.by_raw: Dict[str, List[DhatuEntry]] = {}
        self.by_clean: Dict[str, List[DhatuEntry]] = {}
        self.skipped: int = 0
        self._load_all()

    def _apply_it_lopa(self, raw_root: str) -> Tuple[List[int], bool, bool, List[str]]:
        """
        Adhyaya 1 It-Lopa (1.3.2, 1.3.3, 1.3.9) + 6.1.64 (s->s) & 6.1.65 (n->n).
        """
        words = self.isa.encode_devanagari(raw_root)
        tags: List[str] = []
        is_atma = False
        is_ubhaya = False

        # 1.3.2 upadese 'janunasika it: strip final nasalized vowel (e.g. एधँ -> एध्, गाधृँ -> गाध्)
        if words:
            b, l, nasal, _ = MahesvaraISA.unpack(words[-1])
            if b <= 8 and nasal == 1:
                words = words[:-1]
                tags.append("1.3.2:aj_anunasika_it")
                if b == 0 and l == LEN_SHORT:
                    # In Bhvadi/Dhatupatha convention, final अँ marks anudattet (Atmanepada)
                    is_atma = True
                    tags.append("1.3.12:atmanepada")

        # 1.3.3 halantyam: strip final it-consonant marker (ञ्, ङ्, etc.) when preceded by vowel/root
        if len(words) >= 2:
            b, _, _, _ = MahesvaraISA.unpack(words[-1])
            prev_b, _, _, _ = MahesvaraISA.unpack(words[-2])
            if b in (14, 16) and prev_b <= 8:
                words = words[:-1]
                tags.append(f"1.3.3:{HAL_IT_MARKERS[b]}")
                if b == 14:
                    is_ubhaya = True
                elif b == 16:
                    is_atma = True

        # 6.1.65 no nah (initial ण 17 -> न 18) & 6.1.64 dhatvadeh sah sah (initial ष 40 -> स 41)
        if words:
            b0, l0, n0, p0 = MahesvaraISA.unpack(words[0])
            if b0 == 17:
                words[0] = MahesvaraISA.pack(18, l0, n0, p0)
                tags.append("6.1.65:no_nah")
            elif b0 == 40:
                words[0] = MahesvaraISA.pack(41, l0, n0, p0)
                tags.append("6.1.64:sah_sah")

        return words, is_atma, is_ubhaya, tags

    def _load_all(self) -> None:
        for gana in range(1, 11):
            fpath = self.dhatu_dir / f"{gana:02d}.txt"
            if not fpath.exists():
                continue
            for line in fpath.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = line.split(maxsplit=1)
                raw_head = parts[0].strip()
                gloss = parts[1].strip() if len(parts) > 1 else ""
                try:
                    clean_words, is_atma, is_ubhaya, tags = self._apply_it_lopa(raw_head)
                    clean_text = self.isa.decode_devanagari(clean_words)
                    rid = len(self.entries)
                    entry = DhatuEntry(
                        root_id=rid,
                        gana=gana,
                        raw_headword=raw_head,
                        gloss=gloss,
                        clean_words=tuple(clean_words),
                        clean_text=clean_text,
                        is_atmanepada=is_atma,
                        is_ubhayapada=is_ubhaya,
                        it_tags=tuple(tags),
                    )
                    self.entries.append(entry)
                    self.by_raw.setdefault(raw_head, []).append(entry)
                    self.by_clean.setdefault(clean_text, []).append(entry)
                except Exception:
                    self.skipped += 1

    def lookup(self, root_id: int) -> DhatuEntry:
        return self.entries[root_id]

    def find_by_raw(self, raw_head: str, gana: int | None = None) -> DhatuEntry:
        cands = self.by_raw.get(raw_head, [])
        if gana is not None:
            cands = [e for e in cands if e.gana == gana]
        if not cands:
            raise KeyError(f"Root {raw_head!r} (gana={gana}) not found in Dhatupatha ROM")
        return cands[0]

    def rom_size_bits(self) -> int:
        """Total ROM storage footprint: 6b/phoneme + 4b gana + 2b voice + 4b len per root."""
        return sum(len(e.clean_words) * 6 + 10 for e in self.entries)


if __name__ == "__main__":
    rom = DhatupathaROM()
    print(f"Compiled Dhatupatha ROM: {len(rom.entries)} roots across 10 ganas "
          f"(skipped={rom.skipped}, ROM size={rom.rom_size_bits():,} bits = {rom.rom_size_bits()//8:,} bytes)")
    for sample in ("भू", "एधँ", "पठ", "वदँ", "णीञ्"):
        if sample in rom.by_raw:
            e = rom.find_by_raw(sample, gana=1)
            print(f"  id={e.root_id:4d} gana={e.gana} raw={e.raw_headword:<6s} -> clean={e.clean_text:<5s} "
                  f"atma={e.is_atmanepada} ubhaya={e.is_ubhayapada} tags={e.it_tags}")
