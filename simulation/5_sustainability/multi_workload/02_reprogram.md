# Scenario 2: one at a time, with reprogramming

Name of this scenario: `reprogrammed`

> **Data:** the tables of this repository (2026-12-05: every design with the generic wrapper names, fixed-point knn):
> memory case "input in DRAM, output written straight to DRAM" (R-U__W-full-U-dw) and the CPU command path.
> Every result is given in the two SoC accounting modes (2026-12-06): **B** = DRAM static counted while the FPGA runs
> (CPU power-gated), **A** = also the CPU's static power without DRAM. The worked example uses B and gives A next to it.
> The common model and the symbols are in the [guide file](README.md).

## 1. The machine

- Only one accelerator is on the FPGA at any moment.
- When the job changes, the FPGA is reprogrammed
  with another bitstream.
- **The cost of reprogramming is zero:**
  its time, power and energy are taken as zero,
  because we have no board to measure it (decision of 2026-11-29).
- The leakage of the FPGA while the accelerators work is not zero
  and is counted.

Example under every formula of this file:
the three designs **aes V3301**, **gemm V1018** and **spmv_ellpack V3710** (the best of each on its own at α = 0.2 in B),
with **α = 0.2**, mode **B** (A in brackets).
The full example of section 5 uses the same three designs and the same α.
The numbers come from `../../3_fpga/implementation/data/implementation_results.csv`.

## 2. Formulas

### Size of the FPGA

There is only one design at any moment.
So the FPGA must be as large as the largest design:

<img src="figures/formulas/rp_sset.png" width="114" alt="rp sset">

Example, from column `u_max_pct`:

```
s_set = max(7.67, 16.25, 12.61)
      = 16.25 %   (gemm, DSP)
```

If all were on the FPGA together, we would have to add them up:

```
BRAM = 7.41 + 9.63 + 11.85
     = 28.89 %
```

### Ceiling, with the embodied term alone

It is the same ceiling as in [scenario 1](01_coresident.md),
this time with s equal to the largest design:

```
s < (1 − α) / α / 6.807
```

The largest α at which a given s is still below the ceiling:

```
α = 1 / (1 + 6.807 s)
```

![embodied limit, reprogram](figures/reprogram/embodied_limit.png)

*Figure 1: the black line is the ceiling; green = sustainable, red = not sustainable (embodied only).
k is the number of benchmarks loaded onto the FPGA one at a time.
A dashed line is the smallest s_set among all sets of k members
(column `s_set` in the `reprogram` and `min_fabric` rows of `data/sets_full_B.csv`; the same in `_A`).
The dot is the largest α at which that set is still below the ceiling.*

Example for k = 2: the best pair is aes V3301 and gemm_blocked V3201.
The numbers come from column `u_max_pct`:

```
s_set = max(7.67, 8.89)
      = 8.89 %
α     = 1 / (1 + 6.807 × 0.0889)
      = 0.62
```

- Because the resources do not add up, s rises slowly.
  Even all 9 benchmarks (s 27.4 %) are below the ceiling up to α = 0.35.
  In scenario 1 (all on the FPGA) 9 benchmarks do not fit at all.
- This figure is optimistic, because the operational term is not in it.

### Energy of one run of each benchmark

<img src="figures/formulas/rp_round.png" width="245" alt="rp round">

Every run is counted **end to end** (2026-11-30): the accelerator does the job
and then the CPU reads the result once from DRAM.

Work energy of every design:
the sum of the columns `E_accel_dyn_uJ` and `E_L2_DRAM_dyn_uJ`,
plus `E_read` = `E_soc_e2e_total_uJ` − `E_soc_total_uJ` (the CPU reads the result from DRAM),
plus the static energy of the mode while the FPGA runs (`E_dram_static_fpga_run_uJ`, in A also
`E_cpu_static_fpga_run_uJ`, `../data/single_design_ncf.csv`).
Leakage of every design: s_set × the leakage power of the chip × the end-to-end time of that design (`T_soc_e2e_us`).
The leakage power of the chip comes from column `P_fpga_static_W`.

Example (every line: work energy + leakage):

```
aes:  1.3737 + 0.0332
gemm: 238.0229 + 4.6854
spmv: 19.6055 + 0.3548
e1 = 264.076 µJ   (A 398.074)
```

The CPU side from column `E_cpu_e2e_total_uJ` of `../data/single_design_ncf.csv`
(the CPU runs the kernel and then reads the result from its own cache):

```
ec1 = 6.8876 + 1189.5732
    + 44.5830
    = 1241.044 µJ
```

(The CPU-alone energy is the same in both modes: its DRAM and its own static power are on during its whole run.)

### NCF

<img src="figures/formulas/rp_ncf.png" width="304" alt="rp ncf">

Example:

```
A_fpga = 0.1625 × 57.983
       = 9.422 mm²

NCF = 0.2 × (8.5187 + 9.422)
      / 8.5187
    + 0.8 × 264.076 / 1241.044
    = 0.4212 + 0.1702
    = 0.5914   (A 0.4212 + 0.2566 = 0.6778)
```

Because reprogramming costs nothing,
the number of runs has no effect:
if every benchmark runs ten times,
the energy of the FPGA and of the CPU both become ten times larger and NCF stays the same.

## 3. Observations

### 3.1 The right method: choose the designs together

There are two ways to choose the design of every benchmark:

- **One by one:** for every benchmark the design that on its own has the lowest NCF.
- **Optimum of the set:** the designs are chosen together
  so that the NCF of the whole set is lowest
  (full search, [file 4](04_full_search.md)).

The right method is the second.
The reason:

- Only the largest design sets the FPGA size.
- So the other benchmarks can take a larger design,
  as long as it is smaller than the largest design.
  This extra room is free and does not raise the embodied term.
- A larger design often has lower energy and finishes sooner,
  so the leakage is lower too.
- The one-by-one choice does not see this,
  because for a design on its own a larger size has a cost.

Example for all 9 benchmarks, with α = 0.2, mode B.
One by one, the largest design is viterbi V1013 (33.3 %).
The optimum makes two kinds of moves: it takes a smaller viterbi design (V1018, 27.4 %, more energy) so the whole
FPGA becomes smaller, and it fills the room under 27.4 % with larger, lower-energy designs of other benchmarks.
The numbers are from the column `u_max_pct` and the work energy (mode B):

| Benchmark | One by one | Optimum |
|---|---|---|
| viterbi | V1013 | V1018 |
| size | 33.3 % | 27.4 % |
| work energy | 892.1 µJ | 1288.0 µJ |
| aes | V3301 | V3809 |
| size | 7.7 % | 9.7 % |
| work energy | 1.4 µJ | 1.4 µJ |
| gemm | V1018 | V2108 |
| size | 16.2 % | 16.7 % |
| work energy | 238.0 µJ | 234.2 µJ |
| knn | V0 | V266 |
| size | 23.4 % | 26.2 % |
| work energy | 45.2 µJ | 44.0 µJ |
| spmv | V3710 | V3738 |
| size | 12.6 % | 16.5 % |
| work energy | 19.6 µJ | 16.9 µJ |
| stencil2d | V295 | V3016 |
| size | 22.5 % | 23.7 % |
| work energy | 80.1 µJ | 79.6 µJ |

From the 9-member rows of this scenario in `data/sets_full_B.csv`:

```
own:     s 33.3 %  NCF 0.8683
optimum: s 27.4 %  NCF 0.8380
gap = 100 × (0.8683/0.8380 − 1)
    = 3.6 %
```

In A the optimum keeps viterbi V1013 (s 33.3 %) and only fills the room: own 0.9600, optimum 0.9407, gap 2.0 %.

![own vs optimum](figures/reprogram/ncf_vs_k_B.png)

*Figure 2 (mode B; mode A: `figures/reprogram/ncf_vs_k_A.png`): the best set of every size, with two methods and three values of α.
Orange is the one-by-one choice and green the optimum of the set.
The number above every dot is the gap from orange to green.
The red line is where NCF equals 1.*

**Over all 511 sets:**

- At α = 0.2 the one-by-one choice is the optimum in only 23 (B) / 43 (A) of the 511 sets.
- Most swaps take a larger design with a lower work energy (B 1078 swaps, A 955, over all sets at α = 0.2);
  some take a smaller design so the whole FPGA shrinks (B 198, A 62).
  Swaps happen in aes, gemm, knn, spmv_ellpack and stencil2d, and in B also in viterbi (and twice gemm_blocked).
- The gap stays small:

| α | median gap, B | largest gap, B | median gap, A | largest gap, A |
|---|---|---|---|---|
| 0.2 | 0.39 % | 3.61 % | 0.10 % | 2.97 % |
| 0.5 | 1.93 % | 7.32 % | 3.03 % | 11.86 % |
| 0.8 | 0.53 % | 1.92 % | 0.85 % | 3.17 % |

The gap is below 1 % in 325 (B) / 383 (A) of the 511 sets at α = 0.2, and in 139 / 139 at α = 0.5.

A common rule is much worse:
at α = 0.2 only 52 (B) / 44 (A) of 255 sets are within 1 % of the optimum,
and the largest gap is 71.7 % (B) / 76.2 % (A).
A common rule means the best of the rules R01 to R25,
one rule for all benchmarks.

### 3.2 All benchmarks have the same weight

One run of each benchmark is counted.
If one runs more often than the others, its share of the energy grows and NCF changes.
We have no real measurement of the job mix, so the weights are equal.

## 4. Results

Full search, all 511 sets (1 to 9 benchmarks):

| α | sustainable (of 511): B / A | largest: B / A |
|---|---|---|
| 0.2 | 507 / 426 | 9 / 9 benchmarks |
| 0.5 | 5 / 1 | 3 / 1 benchmarks |
| 0.8 | 0 / 0 | — |

The numbers are for the optimum of the set (`data/sets_full_B.csv`, `_A.csv`;
[`../accounting_modes.md`](../accounting_modes.md)).
The best set of every size is in figure 2.

- At α = 0.5 mode A keeps only aes (V3301, NCF 0.924);
  the largest sustainable set of mode B is aes, gemm and gemm_blocked (V3301, V3001, V3201; NCF 0.998).
- The static energy of the mode grows with the time of the design, so a faster, larger design is worth more;
  that is why the one-by-one choice is further from the optimum at α = 0.5 than at α = 0.2.

## 5. Full example: three benchmarks

The three benchmarks aes, gemm and spmv_ellpack, with α = 0.2, mode B (A in brackets).
The design of every benchmark is its own best at α = 0.2.
Here one by one is almost the optimum: the optimum (aes V3809, gemm V1018, spmv V3001) is only 0.002 % lower.

```
aes  V3301  s 7.67 %   T 2.538 µs
gemm V1018  s 16.25 %  T 357.730 µs
spmv V3710  s 12.61 %  T 27.091 µs
```

**Size and the embodied term:**

```
s_set = max(7.67, 16.25, 12.61)
      = 16.25 %
A_fpga = 0.1625 × 57.983
       = 9.422 mm²
emb = 0.2 × (8.5187 + 9.422)
      / 8.5187
    = 0.4212
```

**One run of each:**

```
e1  = (1.3737 + 0.0332)
    + (238.0229 + 4.6854)
    + (19.6055 + 0.3548)
    = 264.076 µJ   (A 398.074)
ec1 = 6.8876 + 1189.5732 + 44.5830
    = 1241.044 µJ
```

In every bracket: the work energy (with reading the result and the static energy of the mode), plus the leakage of
s_set during the end-to-end time of that design. The times are end to end (`T_soc_e2e_us`).

**The operational term and NCF:**

```
op  = 264.076 / 1241.044
    = 0.21279      (A 0.32076)
NCF = 0.4212 + 0.8 × 0.21279
    = 0.4212 + 0.1702
    = 0.5914       (A 0.6778)
```

So this set is sustainable at α = 0.2 in both modes, because NCF is below 1.
The same numbers are in `data/reprogram_k1to3_all_designs_B.csv` and `_A.csv`.

For comparison, at α = 0.5 the best designs for this set are aes V3809, gemm V3001 and spmv V3710, and NCF becomes
1.1051 (B) / 1.2066 (A): not sustainable.

## 6. Files

Every set of 1 to 3 members, for every α and every choice method:

```
data/
  reprogram_k1to3_all_designs_A.csv
  reprogram_k1to3_all_designs_B.csv
```

All 511 sets; the rows of this scenario have `reprogram` in column `scenario`:

```
data/sets_full_A.csv
data/sets_full_B.csv
```

Important columns:

- chip size: `s_set`
- final value: `NCF`
- energy of one run of each benchmark, end to end, SoC side: `E_soc_e2e_per_round_uJ`
- the same energy, processor side: `E_cpu_e2e_per_round_uJ`
