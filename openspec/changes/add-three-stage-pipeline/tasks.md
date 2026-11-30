# Tasks: Add 3-Stage Hardware Pipeline

- [x] 1. Implement `src/tripadi_core.py` and emit `hw/panini_tripadi_core.v` + `hw/tb_panini_tripadi_core.v`
- [x] 2. Prove *Tripādī* theorems in `lean/PaniniProofs/TripadiCore.lean` and pass `lake build`
- [x] 3. Implement `src/dhatupatha_rom.py` (all 10 gaṇas + It-Lopa) and `src/tinanta_pipeline.py` (3-stage *Bhvādi laṭ* + grammar compression)
- [x] 4. Emit unified `hw/panini_top_pipeline.v` and run `verify/benchmark_hardware.py`
