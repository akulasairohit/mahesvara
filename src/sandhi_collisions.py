"""
Sandhi junction collision analysis (many-to-one fan-in) over the finite Mahesvara-10 phoneme domain.

Forward sandhi is many-to-one (e.g. a/aa + a/aa -> aa). For each junction kind this module builds the
exact preimage classes of the Boolean cores over every (left, right) phoneme pair of the explicit
domain and reports, for any concrete junction, how many distinct input pairs yield the same output
(the fan-in) and the bits needed to index it. It is used only for corpus statistics; no metadata is
ever attached to text.
"""
from __future__ import annotations
import math
from collections import defaultdict
from typing import Callable, Dict, List, Tuple

from mahesvara_isa import (
    BASE_ANUSVARA, BASE_AVAGRAHA, BASE_JIHVAMULIYA, BASE_UPADHMANIYA,
    BASE_VEDIC_LLA, BASE_VISARGA, MahesvaraISA,
)
from sandhi_core import BooleanSandhiCore
from tripadi_core import TripadiHalSandhiCore
from visarga_core import BooleanVisargaCore

KIND_SVARA, KIND_HAL, KIND_VISARGA = 0, 1, 2
KIND_NAMES = {KIND_SVARA: "svara (A 6.1)", KIND_HAL: "hal / tripadi (A 8.2-8.4)", KIND_VISARGA: "visarga (A 8.3)"}


def build_domain() -> Tuple[List[int], List[int]]:
    """Returns (left_words, right_words): left words carry padanta=1, right words padanta=0."""
    left: List[int] = []
    right: List[int] = []

    def add(base: int, length: int, nasal: int) -> None:
        left.append(MahesvaraISA.pack(base, length, nasal, 1))
        right.append(MahesvaraISA.pack(base, length, nasal, 0))

    for b in range(0, 9):
        for ln in (0, 1, 2):
            for nas in (0, 1):
                add(b, ln, nas)
    for b in list(range(9, 43)) + [BASE_VEDIC_LLA]:
        add(b, 0, 0)
    for b in (BASE_ANUSVARA, BASE_VISARGA, BASE_AVAGRAHA, BASE_JIHVAMULIYA, BASE_UPADHMANIYA):
        add(b, 0, 0)
    return left, right


class JunctionTable:
    """Exact preimage classes of one many-to-one junction function over a finite domain."""

    def __init__(self, fn: Callable[[int, int], Tuple[int, ...]], left_dom: List[int], right_dom: List[int]):
        self.fwd: Dict[Tuple[int, int], Tuple[int, ...]] = {}
        groups: Dict[Tuple[int, ...], List[Tuple[int, int]]] = defaultdict(list)
        for L in left_dom:
            for R in right_dom:
                out = fn(L, R)
                self.fwd[(L, R)] = out
                groups[out].append((L, R))
        self.groups = dict(groups)
        self.n_pairs = len(self.fwd)
        self.n_outputs = len(self.groups)
        self.max_class = max(len(v) for v in self.groups.values())
        self.hist_bits = max(1, math.ceil(math.log2(self.max_class))) if self.max_class > 1 else 0

    def fan_in(self, L: int, R: int) -> int:
        return len(self.groups[self.fwd[(L, R)]])


class SandhiCollisions:
    def __init__(self, isa: MahesvaraISA | None = None):
        self.isa = isa or MahesvaraISA()
        sv = BooleanSandhiCore(self.isa)
        hl = TripadiHalSandhiCore(self.isa)
        vs = BooleanVisargaCore(self.isa)
        left_dom, right_dom = build_domain()
        self.visarga_word = MahesvaraISA.pack(BASE_VISARGA, 0, 0, 1)
        vowel_left = [w for w in right_dom if MahesvaraISA.unpack(w)[0] <= 8]

        def f_svara(L: int, R: int) -> Tuple[int, ...]:
            r = sv.eval_pair(L, R)
            return tuple([r.out0, r.out1, r.out2][: r.out_count])

        def f_hal(L: int, R: int) -> Tuple[int, ...]:
            r = hl.eval_pair(L, R)
            return (r.left_out, r.right_out)

        def f_vis(P: int, R: int) -> Tuple[int, ...]:
            r = vs.eval_triple(P, self.visarga_word, R)
            return tuple([r.out0, r.out1, r.out2][: r.out_count])

        self.tables = {
            KIND_SVARA: JunctionTable(f_svara, left_dom, right_dom),
            KIND_HAL: JunctionTable(f_hal, left_dom, right_dom),
            KIND_VISARGA: JunctionTable(f_vis, vowel_left, right_dom),
        }

    def kind_for(self, w1: List[int]) -> int:
        last_base = MahesvaraISA.unpack(w1[-1])[0]
        if last_base == BASE_VISARGA and len(w1) >= 2 and MahesvaraISA.unpack(w1[-2])[0] <= 8:
            return KIND_VISARGA
        if last_base <= 8:
            return KIND_SVARA
        return KIND_HAL

    def enc_pair(self, a: str, b: str) -> Tuple[List[int], List[int]]:
        return (self.isa.encode_devanagari(a, padanta_last=True),
                self.isa.encode_devanagari(b, padanta_last=False))

    def junction_fan_in(self, w1: List[int], w2: List[int]) -> Tuple[int, int]:
        """Returns (kind, fan_in) for the junction between encoded words w1 and w2.

        Raises KeyError if the boundary phonemes fall outside the modelled domain."""
        kind = self.kind_for(w1)
        L, R = (w1[-2], w2[0]) if kind == KIND_VISARGA else (w1[-1], w2[0])
        return kind, self.tables[kind].fan_in(L, R)
