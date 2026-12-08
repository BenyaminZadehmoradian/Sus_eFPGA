# Full search and new scenarios

> **Data:** the tables of this repository (2026-12-07, 328 designs with power (279 of them faster than the CPU), all run
> again with the generic wrapper names; knn = fixed-point version): memory case "input in DRAM, output written straight
> to DRAM" (R-U__W-full-U-dw) and the CPU command path.
> Every result is given in the two SoC accounting modes (2026-12-06, `../README.md`, section "The model"): **B** = DRAM static counted
> while the FPGA runs (CPU power-gated), **A** = also the CPU's static power without DRAM. Examples use B, A in brackets.
> Common model and symbols: [README.md](README.md).

Files 1 and 2 computed only the sets of 1 to 3 members
by counting all combinations.
This file covers six new pieces of work:

1. an **exact** search over all 511 sets (1 to 9 benchmarks)
2. the "all on the FPGA" model and the comparison with reprogramming
3. a test of every benchmark separately on the shared FPGA
4. one DSE rule for all benchmarks
5. the tables `../data/multi_design_ncf_A_detail.csv` and `_B.csv` are this search
6. five new formulas that came out of these results (section 6)

The reprogramming time is **zero** in the whole file
(decision of 2026-11-29: we have no board to measure it).

## 1. Exact search

### Size of the problem

Every benchmark has several designs faster than the CPU:

```
aes 28   gemm 39   gemm_blocked 57
knn 13   nw 12     spmv_ellpack 46
stencil2d 22  stencil3d 41  viterbi 21

all nine:
28×39×57×13×12×46×22×41×21
 = 8,460,689,485,248
```

These numbers are the number of rows with `faster_than_cpu_e2e = yes`
in `../data/single_design_ncf_detail.csv` (with α = 0.2).
Counting all 8.5 × 10^12 combinations is not possible.

### Method (exact, not approximate)

**Step 1: remove the dominated designs.**
If design x is lower than or equal to design y in all four resources (with and without the interface),
the work energy, the time and the leakage power,
y is never needed in the optimum.

$y$ is dominated by $x$ if, for every $r$:

```math
u_x(r) \leq u_y(r),\;\; i_x(r) \leq i_y(r),\;\; u_x - i_x \leq u_y - i_y
E_{\mathrm{work},x} \leq E_{\mathrm{work},y}
T_x \leq T_y,\;\; P_{\mathrm{st},x} \leq P_{\mathrm{st},y}
```

Example: in nw 8 of the 12 designs remain.
All together: 8.5 × 10^12 goes down to 7.0 × 10^11 (the same in A and B).

**Step 2: branch and bound.**
Designs are chosen one by one for every benchmark.
For the benchmarks not chosen yet,
we put the **smallest** value of every resource
(without the interface; shared interface = the largest so far).
This is a lower bound on NCF.
If this bound is above the best found so far, that branch is dropped.

**Step 3: a good starting point.**
From "the best one by one" and "the smallest design of every benchmark"
we run a local search (changing one design per step).
This only speeds things up; it does not change the answer.

### Check

On all sets of 1 to 3 members
(774 cases: 129 sets × 2 scenarios × 3 α)
the answer of this method equalled counting all combinations (this check was done on the data of 2026-11-29; the method
has not changed).
The smallest FPGA was the same in all of them too.

Full run: about an hour per mode (2026-12-07, 279 designs), 10728 rows in `data/sets_full_A_detail.csv` and in `data/sets_full_B_detail.csv`.

## 2. The "all on the FPGA" model

All accelerators are on the FPGA and **only one works at a time**,
because this project has only one interface to the processor
(formulas: [`../README.md`](../README.md), section "Several benchmarks on one FPGA"; example: slide backup B29).

- Every run is end to end (2026-11-30): after the accelerator, the CPU reads the result once from DRAM.
- `E_work` = column `E_accel_dyn_uJ` plus
  `E_L2_DRAM_dyn_uJ` in `../../3_fpga/implementation/data/implementation_results_detail.csv`,
  plus the energy of that read (`E_soc_e2e_total_uJ` − `E_soc_total_uJ`),
  plus the static energy of the mode while the FPGA runs (`E_dram_static_fpga_run_uJ`, in A also
  `E_cpu_static_fpga_run_uJ`, `../data/single_design_ncf_detail.csv`).
- `T` = column `T_soc_e2e_us` of the same file.
- CPU side: columns `E_cpu_e2e_total_uJ` and `T_cpu_e2e_us` in `../data/single_design_ncf_detail.csv`.
- `P_max` = the largest `P_fpga_static_W` of the members (against the FPGA; until 2026-11-30 it was the mean, effect
  below 0.06 %).

### 2.1 Result: all on the FPGA against reprogramming

| α | scenario | sustainable (of 511): B / A | largest: B / A |
|---|---|---|---|
| 0.2 | all on the FPGA | 76 / 39 | 4 / 4 benchmarks |
| 0.2 | reprogramming | 507 / 433 | 9 / 9 |
| 0.5 | all on the FPGA | 2 / 1 | 1 / 1 |
| 0.5 | reprogramming | 5 / 1 | 3 / 1 |
| 0.8 | both | 0 / 0 | — |

The search was run with `ACCT=B` and `ACCT=A`:
`data/sets_full_B_detail.csv`, `data/sets_full_A_detail.csv`, `../data/multi_design_ncf_B_detail.csv`, `../data/multi_design_ncf_A_detail.csv`.

## 3. What the full search changed

### 3.1 Gap from "the best one by one" to the optimum

```math
\mathrm{gap} = 100 \times \left( \dfrac{\mathrm{NCF}_\mathrm{policy}}{\mathrm{NCF}_\mathrm{optimum}} - 1 \right)\ \%
```

Example (aes + nw, α = 0.5, all on the FPGA):

```
B: gap = 100 × (1.52208/1.35764 − 1)
       = 12.11 %
A: gap = 100 × (1.61647/1.44616 − 1)
       = 11.78 %
```

(from `data/sets_full_B_detail.csv` / `_A.csv`: column `NCF_fw` of the rows
`own` and `min_ncf` of this set)

| All on the FPGA, every k and α | within 1 %, B | largest, B | within 1 %, A | largest, A |
|---|---|---|---|---|
| best one by one | 89 of 1533 (6 %) | 28.3 % | 77 of 1533 (5 %) | 28.0 % |
| smallest FPGA | 1169 of 1533 (76 %) | 14.4 % | 1036 of 1533 (68 %) | 26.1 % |
| one rule for all | 21 of 765 (3 %) | 153.7 % | 20 of 765 (3 %) | 151.9 % |

- For k ≤ 3 "one by one" is near the optimum in about 20 % of the cases (84 / 75 of 387),
  for k ≥ 4 almost never (5 / 2 of 1146).
  The more benchmarks, the worse the one-by-one choice.
- For all 9 benchmarks (α = 0.2): one by one 2.5088,
  optimum 2.0609, i.e. **21.7 %** worse (B); A 2.7712 against 2.1857, 26.8 %.
  Eight designs changed (B): aes V3301 → V4409, gemm_blocked V1004 → V3005, knn V0 → V266, nw V4600 → V4401,
  spmv V4414 → V3712, stencil2d V3010 → V4414, stencil3d V1110 → V4470, viterbi V1015 → V1017.
  (`data/sets_full_B_detail.csv`, column `variants` of the rows `own` and `min_ncf`.)

### 3.2 Sets that are sustainable only with the joint choice

At α = 0.2, all on the FPGA:

- with the one-by-one choice: 52 (B) / 25 (A) sets with NCF < 1
- with the optimum: 76 (B) / 39 (A) sets

So **24 (B) / 14 (A) sets** are sustainable only
when the designs are chosen together.

The best set of every size is in `data/sets_full_B_detail.csv` (`_A.csv`).

### 3.3 The Sus tables

The tables `../data/multi_design_ncf_B_detail.csv` and `_A.csv` are built from this search
(all designs, this model, the same rows as `data/sets_full_B_detail.csv` / `_A.csv`).
An early version had only a few designs per benchmark and an older model
(concurrent, a separate interface for every design);
that is why it showed a gap from one by one to the optimum of at most 1.3 %,
while with all designs it is about 28 %.

## 4. Test of every benchmark separately

The NCF of a set is a weighted mean.
The set can be below 1
while one of its members alone is above 1.
For every member, with the **whole** shared area and its own energy:

```math
\mathrm{NCF}_b = \alpha\,(1 + 6.807\, s_\mathrm{set}) + (1-\alpha)\,\dfrac{E_b}{E_{\mathrm{cpu},b}}
E_b = E_{\mathrm{work},b} + s_\mathrm{set}\, P_\mathrm{st,max}\, T_b
```

(In reprogramming P_st,b replaces P_max.)

Example (mode B): gemm + stencil3d, α = 0.2, optimum:
designs V3018 and V4470 (from `data/sets_full_B_detail.csv`).

```
DSP  = 16.67 + 12.50
     = 29.17 %   (bottleneck)
BRAM = 6.30 + 22.59
     = 28.89 %
LUT  = 17.20 + 12.02
       − 3.53 − 3.38
       + 3.53       = 25.84 %
embodied = 0.2 × (1 + 0.2917 × 6.807)
         = 0.5971
P_max = max(0.0806, 0.0816)
      = 0.0816 W
NCF_set  = 0.8197   (< 1)

stencil3d V4470:
 E_b = 124.8038
     + 0.2917 × 0.0816 × 130.865
     = 127.9187 µJ
 NCF_b = 0.5971
       + 0.8 × 127.9187/196.7184
       = 0.5971 + 0.5202
       = 1.1173   (> 1)
```

- The DSP, BRAM and LUT of every design: columns `DSP_pct`, `BRAM_pct` and `LUT_pct`
  in `../../3_fpga/implementation/data/implementation_results_detail.csv`.
- The interface of gemm V3018 is 3.53 % LUT and that of stencil3d V4470 3.38 % (1446 and 1386 LUT, `data/interface_measured.csv`).
- 124.8038: the work energy of stencil3d V4470 in B, end to end
  (accelerator, DRAM, the DRAM static power during its FPGA run and the CPU reading the result from DRAM; the result
  of stencil3d is large).
- 130.865: column `T_soc_e2e_us` of stencil3d V4470.
- 196.7184: column `E_cpu_e2e_total_uJ` of stencil3d V4470.

So the set is sustainable, but stencil3d alone is not:
the other member is paying its cost.

| α = 0.2 | sustainable sets, B | with an unsustainable member, B | sustainable sets, A | with an unsustainable member, A |
|---|---|---|---|---|
| all on the FPGA | 76 | 36 | 39 | 21 |
| reprogramming | 507 | 316 | 433 | 370 |

In reprogramming many sets have such a member: on the fabric of the largest design, a member that saves little energy
(op_b near 1, see 6.3) is above 1 even when the set as a whole is below.

Column `worst_kernel_NCF` in `data/sets_full_B_detail.csv` / `_A.csv` is this number.
If every job must be justified separately,
only the sets with `worst_kernel_NCF < 1` are acceptable.

## 5. One DSE rule for all

Question: if one design-selection rule is used for all benchmarks,
how far are we from the optimum?
We tested the 25 rules R01 to R25 of this repository
(`../../3_fpga/design_space/data/selected_variants_detail.csv`, column `rules`).
For every set we took the best of the 25 rules.
viterbi has no design in any rule,
so only the 255 sets without viterbi were computed.

Example (aes + nw, α = 0.5, all on the FPGA, mode B):

```
R10: aes V1700, nw V3102
s_set = max(LUT 10.26 + 9.06 − ifc,
            BRAM 0.37 + 20.74)
      = 21.11 %   (BRAM)
NCF = 1.37372
gap = 100 × (1.37372/1.35764 − 1)
    = 1.18 %
```

(A: the best rule is R07, aes V1701 and nw V3102, NCF 1.46452, gap 1.27 %.)

| Common rule, every α | within 1 %, B | largest gap, B | within 1 %, A | largest gap, A |
|---|---|---|---|---|
| all on the FPGA | 21 of 765 (3 %) | 153.7 % | 20 of 765 (3 %) | 151.9 % |
| reprogramming | 118 of 765 (15 %) | 96.9 % | 109 of 765 (14 %) | 92.9 % |

- The best rule is often R25 (smallest s among the designs faster than the CPU);
  but in the sets with aes the R25 design (V156) is no longer faster than the CPU,
  so R25 drops out for those sets and the next rule is much worse;
  the largest gaps (about 150 %) come from here.
- One common rule is not enough for "all on the FPGA".
  Reason: the rules pick a design without seeing the rest of the set,
  and the bottleneck of the sets differs (BRAM, LUT or DSP).

## 6. New formulas from these results

These five formulas came out of the full search.
Each was tested on all 511 sets.
All are written for the main case (all on the FPGA, one used at a time,
shared interface), unless said otherwise.

### 6.1 A simple rule: compare s with a ceiling

The energy term `op = E_soc / E_cpu` of the optimal sets (all on the FPGA, α = 0.2 and 0.5) is between
0.12 and 0.65 (mean 0.37) in B and between 0.17 and 0.79 (mean 0.51) in A.
Taking it as a constant (its mean), only s_set is compared with a ceiling:

```math
\mathrm{NCF} < 1 \;\Leftrightarrow\; s_\mathrm{set} < s^*
s^* = \dfrac{(1-\alpha)(1-\mathrm{op})}{6.807\,\alpha}
\mathrm{B},\ \mathrm{op} \approx 0.37:\;\; s^*(0.2) = 37.0\ \%,\;\; s^*(0.5) = 9.3\ \%
\mathrm{A},\ \mathrm{op} \approx 0.52:\;\; s^*(0.2) = 28.2\ \%,\;\; s^*(0.5) = 7.1\ \%
```

Example: aes + gemm + spmv_ellpack, α = 0.5, optimum, B
(`data/sets_full_B_detail.csv`, row `coresident`, `min_ncf`):

```
s_set = 22.50 %  > 9.3 %
→ not sustainable
real NCF = 1.3730   (> 1)
```

Accuracy of this rule:

- B (op = 0.37): 511 of 511 right at α = 0.5, 476 of 511 at α = 0.2
- A (op = 0.51): 510 of 511 right at α = 0.5, 486 of 511 at α = 0.2
  (the wrong sets are near the border: their own op differs from the mean)

### 6.2 Ceiling on the number of benchmarks, without a search

From every benchmark we take the smallest value of every resource
(among all its designs) and add them up.
No combination can go below this:

```math
s_\mathrm{set} \;\geq\; \max_r \left[\, \sum_b \min_{d \in b} (u_d - i_d)(r) + \max_b \min_{d \in b} i_d(r) \,\right]
```

if this bound $\geq s^*$: never sustainable,

whatever designs are chosen

For the verdict "never" to be certain,
`s*` is computed here with `op = 0`
(the largest possible ceiling: 58.8 % and 14.7 %).

Example: gemm_blocked + knn + spmv_ellpack, α = 0.5.
The smallest LUT without the interface of every benchmark
(column `LUT_pct` minus the interface):

```
gemm_blocked V4457  2.08 %
knn          V231  19.54 %
spmv_ellpack V4406  5.17 %
+ interface         3.77 %
sum                30.56 %
30.56 % ≥ 14.7 %
→ never, with any design
```

The interface as in the formula: the largest of "the smallest interface of every benchmark" (here knn, 3.77 %).

Result on all sets:

- The bound was right in all 511 sets (it never exceeded the minimal s_set).
- The minimal s_set is usually 1.5 times this bound (at most 2.2; α = 0.5).
- The largest number of benchmarks the bound allows:
  α = 0.2 → 8 (search: 4 in B and A), α = 0.5 → 3 (search: 1 in B and A).

### 6.3 Condition that no member loses

The condition of section 4, written as a ceiling on s_set:

every member below 1 $\;\Leftrightarrow\;$

```math
s_\mathrm{set} < \dfrac{(1-\alpha)\,(1 - \max_b \mathrm{op}_b)}{6.807\,\alpha}, \quad \mathrm{op}_b = \dfrac{E_b}{E_{\mathrm{cpu},b}}
```

So the member with the largest `op_b`
(the smallest energy saving against the CPU) sets the ceiling.

Example (the set of section 4, B, α = 0.2):

```
stencil3d: op_b = 127.9187/196.7184
                = 0.6503
s_set < 0.8 × (1 − 0.6503)
        / (6.807 × 0.2)
      = 0.2055
s_set = 0.2917 → stencil3d above 1
```

This condition follows directly from the formula of NCF_b
(column `worst_kernel_NCF`).

### 6.4 The saving of a shared FPGA

The ratio of the shared FPGA to the sum of several separate FPGAs:

```math
\eta = \dfrac{s_\mathrm{set}}{\sum_b s_b} \approx 0.65 \quad (0.51 \ldots 1.00)
```

Example: aes V4409 + nw V4401, the optimum co-resident pair (slide backup B29) (column `u_max_pct`):

```
η = 20.74 / (9.68 + 20.74)
  = 0.682
```

Over all sets of 2 to 9 members (α = 0.5, optimum):

- median η = 0.64 in both modes, i.e. sharing saves about a third of the area
  (one shared FPGA instead of several separate ones; the interface once).
- Bottleneck of the set: BRAM in 297, LUT in 150, DSP in 55 sets (B; A: 293, 153, 56).
- That is why low-BRAM designs (like aes V4409)
  become the best only in a set.

### 6.5 Reprogramming against "all together"

The cost of reprogramming is taken as zero (time, power and energy).
So we only put the two NCF side by side
(formulas: [`../README.md`](../README.md), section "Several benchmarks on one FPGA"; example: slide backup B31).

Example: aes, gemm and spmv_ellpack with α = 0.5,
the `min_ncf` rows of `data/sets_full_B_detail.csv` (A in brackets):

```
NCF_co = 1.3730   (A 1.4270; s 22.50 %)
NCF_rp = 1.0986   (A 1.2001; s 12.42 %)
```

In reprogramming the FPGA is only as large as the largest design,
not the sum of the designs, so NCF is lower.

Over all 511 sets and all three α (1533 cases),
reprogramming is better or equal in all 1533 cases, in both modes.

### Overall result

In all these scenarios the area sets the upper limit (the embodied part alone),
but in A and B the energy term is large: op ≈ 0.37 (B) to 0.51 (A) on average, which lowers the area budget
by about a third (B) to a half (A). So both the area and the energy of a design decide.


## 7. Files

- search script: `scripts/make_sets_full.py` (`ACCT=A` / `ACCT=B`)
- `data/sets_full_A_detail.csv`, `data/sets_full_B_detail.csv`: every scenario × set × α × choice

Columns of `data/sets_full_A_detail.csv` and `data/sets_full_B_detail.csv` (energies and NCF in the file's mode):

- `scenario`: `coresident` (all on the FPGA), `reprogram`
- `policy`: `own` (one by one), `min_fabric`, `min_ncf` (optimum), `best_rule`
- `fits`: `yes` when s_set ≤ 1 (the set fits on one XC7K70T); sets with s_set > 1 are kept, they size a larger FPGA
- `s_set`, `A_fpga_mm2`, `embodied`, `operational`,
  `NCF_fw`, `NCF_ft`, `gap_pct`, `worst_kernel_NCF`
