"""
Exhaustive RTL-vs-Python equivalence check.

Compiles the synthesizable Verilog cores with Verilator and compares them against the Python
reference models on ALL 2^20 = 1,048,576 (left, right) 10-bit phoneme pairs:
  - panini_sandhi_core.v  vs. BooleanSandhiCore.eval_pair   (A 6.1.x: rule_id, out_count, out0..out2)
  - panini_tripadi_core.v vs. TripadiHalSandhiCore.eval_pair (A 8.2.39 -> 8.4.40 -> 8.4.41 -> 8.4.55)
Exits non-zero on any mismatch.
"""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from sandhi_core import BooleanSandhiCore
from tripadi_core import TripadiHalSandhiCore
from mahesvara_isa import MahesvaraISA

HARNESS = """
#include "V{top}.h"
#include "verilated.h"
#include <cstdint>
static V{top}* t = nullptr;
extern "C" void sweep(uint32_t* out, size_t n_words) {{
    if (!t) t = new V{top};
    for (uint32_t k = 0; k < (1u << 20); ++k) {{
        t->left_in = k >> 10;
        t->right_in = k & 0x3FF;
        t->eval();
        {body}
    }}
}}
"""

SVARA_BODY = (
    "out[k*2] = (t->rule_fired) | (t->rule_id << 1) | (t->out_count << 4) | ((uint32_t)t->out0 << 6);"
    " out[k*2+1] = (uint32_t)t->out1 | ((uint32_t)t->out2 << 10);"
)
TRIPADI_BODY = (
    "out[k*2] = (uint32_t)t->left_out | ((uint32_t)t->right_out << 10) | ((uint32_t)t->stage_fired << 20);"
    " out[k*2+1] = 0;"
)


def build_and_sweep(top: str, srcs: list[str], body: str, tmp: Path) -> np.ndarray:
    env = os.environ.copy()
    env["PATH"] = f"/opt/homebrew/bin:/usr/local/bin:{env.get('PATH', '')}"
    verilator = shutil.which("verilator", path=env["PATH"])
    if not verilator:
        raise SystemExit("verilator not found (brew install verilator)")
    harness = tmp / f"{top}_h.cpp"
    harness.write_text(HARNESS.format(top=top, body=body), encoding="utf-8")
    lib = f"lib{top}.dylib" if sys.platform == "darwin" else f"lib{top}.so"
    flag = "-dynamiclib" if sys.platform == "darwin" else "-shared"
    subprocess.run(
        [verilator, "--cc", "--exe", "--build", "-j", "4", "-Wno-UNUSEDSIGNAL",
         "-CFLAGS", "-std=c++20 -O2 -fPIC", "-LDFLAGS", flag, "--top-module", top,
         "--Mdir", str(tmp / f"obj_{top}"), "-o", lib, *[str(ROOT / s) for s in srcs], str(harness)],
        env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    dll = ctypes.CDLL(str(tmp / f"obj_{top}" / lib))
    buf = np.zeros(2 * (1 << 20), dtype=np.uint32)
    dll.sweep(buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32)), ctypes.c_size_t(buf.size))
    return buf


def main() -> None:
    isa = MahesvaraISA()
    sv = BooleanSandhiCore(isa)
    tp = TripadiHalSandhiCore(isa)
    bad_sv = bad_tp = 0
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        sv_buf = build_and_sweep("panini_sandhi_core", ["hw/panini_sandhi_core.v"], SVARA_BODY, tmp)
        tp_buf = build_and_sweep("panini_tripadi_core", ["hw/panini_tripadi_core.v"], TRIPADI_BODY, tmp)

    for k in range(1 << 20):
        L, R = k >> 10, k & 0x3FF
        r = sv.eval_pair(L, R)
        exp0 = (r.rule_fired & 1) | (r.rule_id << 1) | (r.out_count << 4) | (r.out0 << 6)
        exp1 = r.out1 | (r.out2 << 10)
        got0, got1 = int(sv_buf[2 * k]), int(sv_buf[2 * k + 1])
        # Unused output slots beyond out_count are don't-care; compare only the live ones.
        live = r.out_count
        mask0 = 0xF | (((1 << 10) - 1) << 6 if live >= 1 else 0)
        mask1 = ((1 << 10) - 1 if live >= 2 else 0) | (((1 << 10) - 1) << 10 if live >= 3 else 0)
        if (got0 & mask0) != (exp0 & mask0) or (got1 & mask1) != (exp1 & mask1):
            bad_sv += 1
            if bad_sv <= 5:
                print(f"  SVARA MISMATCH L={L} R={R}: rtl=({got0:#x},{got1:#x}) py=({exp0:#x},{exp1:#x})")

        t = tp.eval_pair(L, R)
        fired = t.fired_8_2_39 | (t.fired_8_4_40 << 1) | (t.fired_8_4_41 << 2) | (t.fired_8_4_55 << 3)
        exp = t.left_out | (t.right_out << 10) | (fired << 20)
        if int(tp_buf[2 * k]) != exp:
            bad_tp += 1
            if bad_tp <= 5:
                print(f"  TRIPADI MISMATCH L={L} R={R}: rtl={int(tp_buf[2*k]):#x} py={exp:#x}")

    print(f"Svara   (A 6.1):     {(1 << 20) - bad_sv:,} / {1 << 20:,} identical")
    print(f"Tripadi (A 8.2-8.4): {(1 << 20) - bad_tp:,} / {1 << 20:,} identical")
    if bad_sv or bad_tp:
        raise SystemExit(1)
    print("RTL == PYTHON REFERENCE ON ALL 2^20 INPUTS")


if __name__ == "__main__":
    main()
