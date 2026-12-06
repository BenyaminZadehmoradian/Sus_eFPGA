# Full search and new scenarios

> **Data:** the tables of this repository (2026-12-05, 227 designs with power (191 of them faster than the CPU), all run
> again with the generic wrapper names; knn = fixed-point version): memory case "input in DRAM, output written straight
> to DRAM" (R-U__W-full-U-dw) and the CPU command path.
> The result of the search with the two other ways of counting the energy (A and B) is in section 2.2.
> Common model and symbols: [README.md](README.md).

Files 1 and 2 computed only the sets of 1 to 3 members
by counting all combinations.
This file covers six new pieces of work:

1. an **exact** search over all 511 sets (1 to 9 benchmarks)
2. the "all on the FPGA" model and the comparison with reprogramming
3. a test of every benchmark separately on the shared FPGA
4. one DSE rule for all benchmarks
5. the table `../data/multi_design_ncf.csv` is now this search
6. five new formulas that came out of these results (section 6)

The reprogramming time is **zero** in the whole file
(decision of 2026-11-29: we have no board to measure it).

## 1. Exact search

### Size of the problem

Every benchmark has several designs faster than the CPU:

```
aes 19   gemm 26   gemm_blocked 42
knn 11   nw 6      spmv_ellpack 28
stencil2d 17  stencil3d 29  viterbi 13

all nine:
19×26×42×11×6×28×17×29×13
 = 245,735,826,336
```

These numbers are the number of rows with `faster_than_cpu_e2e = yes`
in `../data/single_design_ncf.csv` (with α = 0.2).
Counting all 2.5 × 10^11 combinations is not possible.

### Method (exact, not approximate)

**Step 1: remove the dominated designs.**
If design x is lower than or equal to design y in all four resources (with and without the interface),
the work energy, the time and the leakage power,
y is never needed in the optimum.

<img src="figures/formulas/fs_dominance.png" width="350" alt="fs dominance">

Example: in nw 3 of the 6 designs remain.
All together: 2.5 × 10^11 goes down to 1.7 × 10^10.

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

Full run: a few minutes, 10728 rows in `data/sets_full.csv`.

## 2. The "all on the FPGA" model

All accelerators are on the FPGA and **only one works at a time**,
because this project has only one interface to the processor
(formulas and example: [01_coresident.md](01_coresident.md)).

- Every run is end to end (2026-11-30): after the accelerator, the CPU reads the result once from DRAM.
- `E_work` = column `E_accel_dyn_uJ` plus
  `E_L2_DRAM_dyn_uJ` in `../../3_fpga/implementation/data/implementation_results.csv`,
  plus the energy of that read (`E_soc_e2e_total_uJ` − `E_soc_total_uJ`).
- `T` = column `T_soc_e2e_us` of the same file.
- CPU side: columns `E_cpu_e2e_total_uJ` and `T_cpu_e2e_us` in `../data/single_design_ncf.csv`.
- `P_max` = the largest `P_fpga_static_W` of the members (against the FPGA; until 2026-11-30 it was the mean, effect
  below 0.06 %).

### 2.1 Result: all on the FPGA against reprogramming

![ways](figures/coresident/ways_compare.png)

*Figure 1: NCF of the best set of every size, in the two scenarios.*

| α = 0.2 | sustainable (of 511) | largest |
|---|---|---|
| all on the FPGA | 168 | 5 benchmarks |
| reprogramming | 511 | 9 |

| α = 0.5 | sustainable (of 511) | largest |
|---|---|---|
| all on the FPGA | 5 | 2 benchmarks |
| reprogramming | 13 | 4 |

### 2.2 With the two other ways of counting the energy: A and B

Both methods also count the static power of the DRAM (0.5 W) during the FPGA run;
method A also counts the static power of the idle CPU (without DRAM), method B does not
([`../accounting_modes.md`](../accounting_modes.md)).
The same search was run with `ACCT=A` and `ACCT=B`:
`data/sets_full_A.csv`, `data/sets_full_B.csv`, `../data/multi_design_ncf_A.csv`, `../data/multi_design_ncf_B.csv`.

| α | scenario | sustainable (of 511): earlier / A / B | largest: earlier / A / B |
|---|---|---|---|
| 0.2 | all on the FPGA | 168 / 39 / 74 | 5 / 4 / 4 |
| 0.2 | reprogramming | 511 / 426 / 507 | 9 / 9 / 9 |
| 0.5 | all on the FPGA | 5 / 1 / 2 | 2 / 1 / 1 |
| 0.5 | reprogramming | 13 / 1 / 5 | 4 / 1 / 3 |
| 0.8 | both | 0 / 0 / 0 | — |

## 3. What the full search changed

### 3.1 Gap from "the best one by one" to the optimum

<img src="figures/formulas/fs_gap.png" width="281" alt="fs gap">

Example (aes + nw, α = 0.5, all on the FPGA):

```
gap = 100 × (1.48829/1.23461 − 1)
    = 20.55 %
```

(from `data/sets_full.csv`: column `NCF_fw` of the rows
`own` and `min_ncf` of this set)

![policy gap](figures/coresident/policy_gap_all_sets.png)

*Figure 2: every dot is a set × α. Zero = optimum.*

| All on the FPGA, every k and α | within 1 % | largest |
|---|---|---|
| best one by one | 62 of 1533 (4 %) | 32.4 % |
| smallest FPGA | 1515 of 1533 (99 %) | 2.8 % |
| one rule for all | 31 of 765 (4 %) | 153.1 % |

- For k ≤ 3 "one by one" is near the optimum in 16 % of the cases (62 of 387),
  for k ≥ 4 never (0 of 1146).
  The more benchmarks, the worse the one-by-one choice.
- For all 9 benchmarks (α = 0.2): one by one 2.3397,
  optimum 1.8832, i.e. **24.2 %** worse.
  Five designs changed: aes V3301 → V3809, gemm_blocked V3201 → V2002, knn V0 → V266,
  spmv V3710 → V3703, stencil2d V295 → V1110.
  (`data/sets_full.csv`, column `variants` of the rows `own` and `min_ncf`.)

### 3.2 Sets that are sustainable only with the joint choice

At α = 0.2, all on the FPGA:

- with the one-by-one choice: 98 sets with NCF < 1
- with the optimum: 168 sets

So **70 sets** are sustainable only
when the designs are chosen together.

![subset spread](figures/coresident/subset_spread.png)

*Figure 3: the optimal NCF of all 511 sets. Green = below 1.*

The figures "NCF by number" and "area by number"
are in section 4 of [01_coresident.md](01_coresident.md).

### 3.3 The Sus table

The table `../data/multi_design_ncf.csv` is now built from this search
(all designs, this model, the same rows as `data/sets_full.csv`).
Its earlier version had only a few designs per benchmark and the old model
(concurrent, a separate interface for every design);
that is why it showed a gap from one by one to the optimum of at most 1.3 %,
while with all designs it is 32.4 %.

## 4. Test of every benchmark separately

The NCF of a set is a weighted mean.
The set can be below 1
while one of its members alone is above 1.
For every member, with the **whole** shared area and its own energy:

<img src="figures/formulas/fs_member.png" width="334" alt="fs member">

(In reprogramming P_st,b replaces P_max.)

Example: nw + stencil3d, α = 0.2, optimum:
designs V3726 and V184 (from `data/sets_full.csv`).

```
BRAM = 20.74 + 23.70
     = 44.44 %   (bottleneck)
LUT  = 8.87 + 16.39
       − 3.50 − 3.53
       + 3.53       = 21.76 %
embodied = 0.2 × (1 + 0.4444 × 6.807)
         = 0.8050
P_max = max(0.0806, 0.0816)
      = 0.0816 W
NCF_set  = 0.9895   (< 1)

stencil3d V184:
 E_b = 83.4769
     + 0.4444 × 0.0816 × 121.835
     = 87.8951 µJ
 NCF_b = 0.8050
       + 0.8 × 87.8951/196.8165
       = 0.8050 + 0.3573
       = 1.1622   (> 1)
```

- The BRAM and LUT of every design: columns `BRAM_pct` and `LUT_pct`
  in `../../3_fpga/implementation/data/implementation_results.csv`.
- The interface of nw V3726 is 3.50 % and of stencil3d V184 3.53 % LUT (`data/interface_measured.csv`).
- 83.4769: the work energy of stencil3d V184, end to end
  (accelerator, DRAM and the CPU reading the result from DRAM; the result of stencil3d is large).
- 121.835: column `T_soc_e2e_us` of stencil3d V184.
- 196.8165: column `E_cpu_e2e_total_uJ` of stencil3d V184.

So the set is sustainable, but stencil3d alone is not:
the others are paying its cost.

| α = 0.2 | sustainable sets | with an unsustainable member |
|---|---|---|
| all on the FPGA | 168 | 71 |
| reprogramming | 511 | 0 |

Column `worst_kernel_NCF` in `data/sets_full.csv` is this number.
If every job must be justified separately,
only the sets with `worst_kernel_NCF < 1` are acceptable.

## 5. One DSE rule for all

Question: if one design-selection rule is used for all benchmarks,
how far are we from the optimum?
We tested the 25 rules R01 to R25 of this repository
(`../../3_fpga/design_space/data/selected_variants.csv`, column `rules`).
For every set we took the best of the 25 rules.
viterbi has no design in any rule,
so only the 255 sets without viterbi were computed.

Example (aes + nw, α = 0.5, all on the FPGA):

```
R10: aes V1700, nw V3102
s_set = max(LUT 10.26 + 9.06 − ifc,
            BRAM 0.37 + 20.74)
      = 21.11 %   (BRAM)
NCF = 1.24746
gap = 100 × (1.24746/1.23461 − 1)
    = 1.04 %
```

| Common rule | within 1 % | largest gap |
|---|---|---|
| all on the FPGA | 4 % | 153.1 % |
| reprogramming | 40 % | 103.0 % |

- The best rule is often R25 (smallest s among the designs faster than the CPU);
  but in the sets with aes the R25 design (V156) is no longer faster than the CPU,
  so R25 drops out for those sets and the next rule (often R11 or R10) is much worse;
  the largest gaps (up to 153.1 %) come from here.
- One common rule is not enough for "all on the FPGA".
  Reason: the rules pick a design without seeing the rest of the set,
  and the bottleneck of the sets differs (BRAM, LUT or DSP).

## 6. New formulas from these results

These five formulas came out of the full search.
Each was tested on all 511 sets.
All are written for the main case (all on the FPGA, one used at a time,
shared interface), unless said otherwise.

### 6.1 A simple rule: look only at s

The energy term `op = E_soc / E_cpu` is between 0.028 and 0.44 in all sets,
with a mean of about 0.15
(end to end, with reading the result; before, without it, 0.008 to 0.25).
So it can be taken as a constant and only s_set compared with a ceiling:

<img src="figures/formulas/nf_sonly.png" width="234" alt="s only">

Example: aes + gemm + spmv_ellpack, α = 0.5, optimum
(`data/sets_full.csv`, row `coresident`, `min_ncf`):

```
s_set = 21.95 %  > 13.2 %
→ not sustainable
real NCF = 1.2841   (> 1)
```

Accuracy of this rule (with op = 0.1):

- at α = 0.5: 510 of 511 right
- at α = 0.2: 492 of 511 right
  (the wrong sets are near the border; with op = 0.13 too, 492 at α = 0.2 and 509 of 511 at α = 0.5)

### 6.2 Ceiling on the number of benchmarks, without a search

From every benchmark we take the smallest value of every resource
(among all its designs) and add them up.
No combination can go below this:

<img src="figures/formulas/nf_bound.png" width="350" alt="bound">

For the verdict "never" to be certain,
`s*` is computed here with `op = 0`
(the largest possible ceiling: 58.8 % and 14.7 %).

Example: gemm_blocked + knn + spmv_ellpack, α = 0.5.
The smallest LUT without the interface of every benchmark
(column `LUT_pct` minus the interface):

```
gemm_blocked V2002  2.08 %
knn          V231  19.54 %
spmv_ellpack V3707  5.60 %
+ interface         3.77 %
sum                30.99 %
30.99 % ≥ 14.7 %
→ never, with any design
```

The interface as in the formula: the largest of "the smallest interface of every benchmark" (here knn, 3.77 %).

Result on all sets:

- The bound was right in all 511 sets (it never exceeded the minimal s_set).
- The minimal s_set is usually 1.4 times this bound (at most 2.0).
- The largest number of benchmarks the bound allows:
  α = 0.2 → 8 (search: 5), α = 0.5 → 3 (search: 2).

### 6.3 Condition that no member loses

The condition of section 4, written as a ceiling on s_set:

<img src="figures/formulas/nf_member.png" width="348" alt="member">

So the member with the largest `op_b`
(the smallest energy saving against the CPU) sets the ceiling.

Example (the set of section 4, α = 0.2):

```
stencil3d: op_b = 87.8951/196.8165
                = 0.4466
s_set < 0.8 × (1 − 0.4466)
        / (6.807 × 0.2)
      = 0.3252
s_set = 0.4444 → stencil3d above 1
```

This condition follows directly from the formula of NCF_b
and matched column `worst_kernel_NCF` in all 1533 cases.

### 6.4 The saving of a shared FPGA

The ratio of the shared FPGA to the sum of several separate FPGAs:

<img src="figures/formulas/nf_share.png" width="252" alt="share">

Example: aes V3809 + nw V3726 (column `u_max_pct`):

```
η = 20.74 / (9.69 + 20.74)
  = 0.682
```

Over all sets of 2 to 9 members (α = 0.5, optimum):

- median η = 0.65, i.e. sharing saves about a third of the area
  (one shared FPGA instead of several separate ones; the interface once).
- Bottleneck of the set: BRAM in 291, LUT in 160, DSP in 51 sets.
- That is why low-BRAM designs (like aes V3809)
  become the best only in a set.

### 6.5 Reprogramming against "all together"

The cost of reprogramming is taken as zero (time, power and energy).
So we only put the two NCF side by side
(formulas in [scenario 2](02_reprogram.md)).

Example: aes, gemm and spmv_ellpack with α = 0.5,
the `min_ncf` rows of `data/sets_full.csv`:

```
NCF_co = 1.2841   (s 21.95 %)
NCF_rp = 0.9641   (s 12.61 %)
```

In reprogramming the FPGA is only as large as the largest design,
not the sum of the designs, so NCF is lower.

Over all 511 sets and all three α (1533 cases),
reprogramming is better or equal in all 1533 cases
(since 2026-12-01, when "all on the FPGA" counts the leakage with the largest P of the members, not the mean).

### Overall result

In all these scenarios sustainability is in practice a question of
"fitting into an area budget".
The energy moves the border by only about 10 to 15 % (op ≈ 0.1 to 0.14).


## 7. Files

- search script: `scripts/make_sets_full.py`
- `data/sets_full.csv`: every scenario × set × α × choice
- figure script: `scripts/make_figures.py`
- formula pictures: `scripts/make_formula_images.py` → `figures/formulas/`

Columns of `data/sets_full.csv`:

- `scenario`: `coresident` (all on the FPGA), `reprogram`
- `policy`: `own` (one by one), `min_fabric`, `min_ncf` (optimum), `best_rule`
- `s_set`, `A_fpga_mm2`, `embodied`, `operational`,
  `NCF_fw`, `NCF_ft`, `gap_pct`, `worst_kernel_NCF`
