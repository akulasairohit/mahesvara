"""
Pure Boolean Gate Library (Zero Floating-Point).

Every operation in the Panini Sandhi Core is built strictly from
2-input Boolean primitives (NOT, AND, OR, XOR) and 1-bit MUXes,
so we can count exact gate complexity and guarantee 1:1 hardware equivalence.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List


@dataclass
class GateCounter:
    not_gates: int = 0
    and_gates: int = 0
    or_gates: int = 0
    xor_gates: int = 0

    @property
    def total(self) -> int:
        return self.not_gates + self.and_gates + self.or_gates + self.xor_gates

    def summary(self) -> str:
        return (
            f"Total={self.total} "
            f"(AND={self.and_gates}, OR={self.or_gates}, "
            f"NOT={self.not_gates}, XOR={self.xor_gates})"
        )


class BooleanCircuit:
    """Bit-level Boolean evaluator with exact gate accounting."""

    def __init__(self, track_gates: bool = False):
        self.track = track_gates
        self.counts = GateCounter()

    def NOT(self, a: int) -> int:
        if self.track:
            self.counts.not_gates += 1
        return 1 - (a & 1)

    def AND(self, a: int, b: int) -> int:
        if self.track:
            self.counts.and_gates += 1
        return (a & 1) & (b & 1)

    def OR(self, a: int, b: int) -> int:
        if self.track:
            self.counts.or_gates += 1
        return (a & 1) | (b & 1)

    def XOR(self, a: int, b: int) -> int:
        if self.track:
            self.counts.xor_gates += 1
        return (a & 1) ^ (b & 1)

    def XNOR(self, a: int, b: int) -> int:
        return self.NOT(self.XOR(a, b))

    def AND_ALL(self, bits: List[int]) -> int:
        acc = bits[0]
        for b in bits[1:]:
            acc = self.AND(acc, b)
        return acc

    def OR_ALL(self, bits: List[int]) -> int:
        acc = bits[0]
        for b in bits[1:]:
            acc = self.OR(acc, b)
        return acc

    def MUX1(self, sel: int, if0: int, if1: int) -> int:
        # (NOT sel AND if0) OR (sel AND if1)
        return self.OR(self.AND(self.NOT(sel), if0), self.AND(sel, if1))

    def MUX_N(self, sel: int, vec0: List[int], vec1: List[int]) -> List[int]:
        assert len(vec0) == len(vec1)
        return [self.MUX1(sel, b0, b1) for b0, b1 in zip(vec0, vec1)]

    @staticmethod
    def int_to_bits(val: int, width: int) -> List[int]:
        """LSB-first bit vector."""
        return [(val >> i) & 1 for i in range(width)]

    @staticmethod
    def bits_to_int(bits: List[int]) -> int:
        val = 0
        for i, b in enumerate(bits):
            val |= (b & 1) << i
        return val

    def EQ_N(self, a: List[int], b: List[int]) -> int:
        assert len(a) == len(b)
        return self.AND_ALL([self.XNOR(x, y) for x, y in zip(a, b)])

    def EQ_CONST(self, a: List[int], const_val: int) -> int:
        return self.EQ_N(a, self.int_to_bits(const_val, len(a)))

    def LT_N(self, a: List[int], b: List[int]) -> int:
        """Unsigned a < b via ripple comparator (MSB down to LSB)."""
        assert len(a) == len(b)
        lt = 0
        eq_so_far = 1
        for i in range(len(a) - 1, -1, -1):
            a_lt_b = self.AND(self.NOT(a[i]), b[i])
            lt = self.OR(lt, self.AND(eq_so_far, a_lt_b))
            eq_so_far = self.AND(eq_so_far, self.XNOR(a[i], b[i]))
        return lt

    def LE_CONST(self, a: List[int], const_val: int) -> int:
        # a <= c  <=>  NOT (c < a)
        return self.NOT(self.LT_N(self.int_to_bits(const_val, len(a)), a))

    def GE_CONST(self, a: List[int], const_val: int) -> int:
        # a >= c  <=>  NOT (a < c)
        return self.NOT(self.LT_N(a, self.int_to_bits(const_val, len(a))))

    def IN_RANGE(self, a: List[int], low: int, high: int) -> int:
        if low == 0:
            return self.LE_CONST(a, high)
        return self.AND(self.GE_CONST(a, low), self.LE_CONST(a, high))
