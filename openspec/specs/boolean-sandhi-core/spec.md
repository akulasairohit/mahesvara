# Specification: Deterministic Boolean Svara-Sandhi Core (`boolean-sandhi-core`)

## Purpose
Implement a pure-Boolean, glass-box, deterministic combinational core for the 6 foundational Svara-Sandhi sūtras from `ashtadhyayi/6.1.txt`, with explicit *apavāda* inhibitory blocking, synthesizable Verilog output, and exhaustive formal verification.

## Covered Sūtras (from `ashtadhyayi/6.1.txt`)
1. `6.1.101` — `अकः सवर्णे दीर्घः` (Savarṇa Dīrgha)
2. `6.1.88` — `वृद्धिरेचि` (Vṛddhi; *apavāda* to `6.1.87`)
3. `6.1.87` — `आद्गुणः` (Guṇa; blocked by `6.1.101`, `6.1.88`)
4. `6.1.77` — `इको यणचि` (Yaṇ; blocked by `6.1.101`)
5. `6.1.109` — `एङः पदान्तादति` (Pūrvarūpa; *apavāda* to `6.1.78`)
6. `6.1.78` — `एचोऽयवायावः` (Ayādi; blocked by `6.1.109`)

## Requirements

### Requirement: Pure Boolean Gate-Level Evaluation
Every sūtra match predicate and inhibitory block MUST be evaluated strictly using Boolean primitives (`AND`, `OR`, `NOT`, `XOR`, `MUX`) over the 10-bit `(left, right)` phoneme registers, with zero floating-point operations.

### Requirement: Explicit Apavāda Blocking & Mutual Exclusion
- `win_6_1_101 = raw_6_1_101`
- `win_6_1_88  = raw_6_1_88`
- `win_6_1_87  = raw_6_1_87 AND (NOT win_6_1_101) AND (NOT win_6_1_88)`
- `win_6_1_77  = raw_6_1_77 AND (NOT win_6_1_101)`
- `win_6_1_109 = raw_6_1_109`
- `win_6_1_78  = raw_6_1_78 AND (NOT win_6_1_109)`

#### Scenario: Exhaustive Determinism Guarantee
- **FOR ALL** valid 10-bit phoneme pairs `(left, right)`
- **THE SUM** of active winning wires `win_6_1_101 + win_6_1_88 + win_6_1_87 + win_6_1_77 + win_6_1_109 + win_6_1_78` MUST be `<= 1` (strictly one-hot or zero).

### Requirement: Fixed-Width Rewrite Output
The combinational core MUST emit:
- `rule_fired` (1 bit)
- `rule_id` (3 bits, identifying which sūtra fired, or `000` for none)
- `out_count` (2 bits: `1`, `2`, or `3` output phonemes)
- `out0`, `out1`, `out2` (three 10-bit phoneme registers)

#### Scenario: Classical Sandhi Transformations
- `हिम + आलय` (`a + ā`) -> `6.1.101` -> `आ` (`हिमालय`)
- `सूर्य + उदय` (`a + u`) -> `6.1.87` -> `ओ` (`सूर्योदय`)
- `महा + ऋषि` (`ā + ṛ`) -> `6.1.87` + `1.1.51` -> `अ + र्` (`महर्षि`)
- `एक + एक` (`a + e`) -> `6.1.88` -> `ऐ` (`एकैक`)
- `इति + आदि` (`i + ā`) -> `6.1.77` -> `य् + आ` (`इत्यादि`)
- `हरे + अव` (`e[padānta] + a[short]`) -> `6.1.109` -> `ए + ऽ` (`हरेऽव`)
- `ने + अन` (`e + a`) -> `6.1.78` -> `अ + य् + अ` (`नयन`)
- `पौ + अक` (`au + a`) -> `6.1.78` -> `आ + व् + अ` (`पावक`)

### Requirement: Synthesizable Verilog & Formal Verification Artifacts
The prototype MUST generate:
- `hw/panini_sandhi_core.v` (synthesizable pure-Verilog-2001 combinational core)
- `hw/tb_panini_sandhi_core.v` (self-checking Verilog testbench)
- `verify/verify_exhaustive.py` (exhaustive state-space proof + gate count report)
- `verify/verify_z3.py` (Z3 SMT-LIB formal proof script)
