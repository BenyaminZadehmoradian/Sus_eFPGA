# Scenario 2: one at a time, with reprogramming

Name of this scenario: `reprogrammed`

> **Data:** the tables of this repository (2026-12-07: 328 designs with power, 279 of them faster than the CPU; generic wrapper
> names, fixed-point knn): memory case "input in DRAM, output written straight to DRAM" (R-U__W-full-U-dw) and the CPU command path.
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
the three designs **aes V3301**, **gemm V1018** and **spmv_ellpack V4414** (the best of each on its own at α = 0.2 in B),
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
s_set = max(7.67, 16.25, 12.42)
      = 16.25 %   (gemm, DSP)
```

If all were on the FPGA together, we would have to add them up:

```
BRAM = 7.41 + 9.63 + 7.41
     = 24.45 %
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

Example for k = 2: the best pair is aes V4471 and gemm_blocked V4473.
The numbers come from column `u_max_pct`:

```
s_set = max(8.70, 8.89)
      = 8.89 %
α     = 1 / (1 + 6.807 × 0.0889)
      = 0.62
```

- Because the resources do not add up, s rises slowly.
  Even all 9 benchmarks (s 27.0 %) are below the ceiling up to α = 0.35.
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
aes:  1.3757 + 0.0332
gemm: 238.0282 + 4.6854
spmv: 19.7397 + 0.3547
e1 = 264.217 µJ   (A 398.212)
```

The CPU side from column `E_cpu_e2e_total_uJ` of `../data/single_design_ncf.csv`
(the CPU runs the kernel and then reads the result from its own cache):

```
ec1 = 6.8838 + 1189.5164
    + 44.5159
    = 1240.916 µJ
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
    + 0.8 × 264.217 / 1240.916
    = 0.4212 + 0.1703
    = 0.5916   (A 0.4212 + 0.2567 = 0.6779)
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
One by one, the largest design is viterbi V1015 (33.3 %).
The optimum makes two kinds of moves: it takes a smaller viterbi design (V1017, 28.8 %, more energy) so the whole
FPGA becomes smaller, and it fills the room under 28.8 % with larger, lower-energy designs of other benchmarks.
The numbers are from the column `u_max_pct` and the work energy (mode B):

| Benchmark | One by one | Optimum |
|---|---|---|
| viterbi | V1015 | V1017 |
| size | 33.3 % | 28.8 % |
| work energy | 858.3 µJ | 1099.9 µJ |
| aes | V3301 | V4476 |
| size | 7.7 % | 8.9 % |
| work energy | 1.4 µJ | 1.4 µJ |
| gemm | V1018 | V2108 |
| size | 16.2 % | 16.7 % |
| work energy | 238.0 µJ | 234.2 µJ |
| gemm_blocked | V1004 | V255 |
| size | 14.8 % | 20.7 % |
| work energy | 234.8 µJ | 146.2 µJ |
| knn | V0 | V266 |
| size | 23.4 % | 26.2 % |
| work energy | 45.1 µJ | 44.0 µJ |
| nw | V4600 | V4401 |
| size | 18.4 % | 20.7 % |
| work energy | 83.5 µJ | 77.8 µJ |
| spmv | V4414 | V3726 |
| size | 12.4 % | 27.7 % |
| work energy | 19.7 µJ | 16.6 µJ |
| stencil2d | V3010 | V3016 |
| size | 22.5 % | 23.7 % |
| work energy | 80.0 µJ | 79.6 µJ |

stencil3d keeps V1110 (23.7 %) in both.

From the 9-member rows of this scenario in `data/sets_full_B.csv`:

```
own:     s 33.3 %  NCF 0.8766
optimum: s 28.8 %  NCF 0.8326
gap = 100 × (0.8766/0.8326 − 1)
    = 5.3 %
```

In A the optimum keeps viterbi V1015 (s 33.3 %) and only fills the room: own 0.9566, optimum 0.9363, gap 2.2 %.

![own vs optimum](figures/reprogram/ncf_vs_k_B.png)

*Figure 2 (mode B; mode A: `figures/reprogram/ncf_vs_k_A.png`): the best set of every size, with two methods and three values of α.
Orange is the one-by-one choice and green the optimum of the set.
The number above every dot is the gap from orange to green.
The red line is where NCF equals 1.*

**Over all 511 sets:**

- At α = 0.2 the one-by-one choice is the optimum in only 12 (B) / 22 (A) of the 511 sets.
- Most swaps take a larger design with a lower work energy (B 1511 swaps, A 1147, over all sets at α = 0.2);
  some take a smaller design so the whole FPGA shrinks (B 462, A 228).
  Swaps happen in all 9 benchmarks; in A only rarely in viterbi (12) and gemm_blocked (4).
- The gap stays below 12 %:

| α | median gap, B | largest gap, B | median gap, A | largest gap, A |
|---|---|---|---|---|
| 0.2 | 2.64 % | 9.51 % | 0.58 % | 2.99 % |
| 0.5 | 1.93 % | 7.27 % | 3.04 % | 11.81 % |
| 0.8 | 0.53 % | 1.91 % | 0.86 % | 3.15 % |

The gap is below 1 % in 143 (B) / 307 (A) of the 511 sets at α = 0.2, and in 139 / 135 at α = 0.5.
In B the gap at α = 0.2 grew with the new designs (median 0.39 % before 2026-12-07): there are more designs
of every size now, so the room under the largest design can be filled better.

A common rule is much worse:
at α = 0.2 only 36 (B) / 29 (A) of 255 sets are within 1 % of the optimum,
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
| 0.2 | 507 / 433 | 9 / 9 benchmarks |
| 0.5 | 5 / 1 | 3 / 1 benchmarks |
| 0.8 | 0 / 0 | — |

The numbers are for the optimum of the set (`data/sets_full_B.csv`, `_A.csv`;
[`../accounting_modes.md`](../accounting_modes.md)).
The best set of every size is in figure 2.

- At α = 0.5 mode A keeps only aes (V3301, NCF 0.925);
  the largest sustainable set of mode B is aes, gemm and gemm_blocked (V4476, V3001, V4473; NCF 0.998).
- The static energy of the mode grows with the time of the design, so a faster, larger design is worth more;
  that is why the one-by-one choice is further from the optimum at α = 0.5 than at α = 0.2.

## 5. Full example: three benchmarks

The three benchmarks aes, gemm and spmv_ellpack, with α = 0.2, mode B (A in brackets).
The design of every benchmark is its own best at α = 0.2.
Here one by one is almost the optimum: the optimum (aes V4476, gemm V1018, spmv V4471) is only 0.02 % lower.

```
aes  V3301  s 7.67 %   T 2.538 µs
gemm V1018  s 16.25 %  T 357.730 µs
spmv V4414  s 12.42 %  T 27.082 µs
```

**Size and the embodied term:**

```
s_set = max(7.67, 16.25, 12.42)
      = 16.25 %
A_fpga = 0.1625 × 57.983
       = 9.422 mm²
emb = 0.2 × (8.5187 + 9.422)
      / 8.5187
    = 0.4212
```

**One run of each:**

```
e1  = (1.3757 + 0.0332)
    + (238.0282 + 4.6854)
    + (19.7397 + 0.3547)
    = 264.217 µJ   (A 398.212)
ec1 = 6.8838 + 1189.5164 + 44.5159
    = 1240.916 µJ
```

In every bracket: the work energy (with reading the result and the static energy of the mode), plus the leakage of
s_set during the end-to-end time of that design. The times are end to end (`T_soc_e2e_us`).

**The operational term and NCF:**

```
op  = 264.217 / 1240.916
    = 0.21292      (A 0.32090)
NCF = 0.4212 + 0.8 × 0.21292
    = 0.4212 + 0.1703
    = 0.5916       (A 0.6779)
```

So this set is sustainable at α = 0.2 in both modes, because NCF is below 1.
The same numbers are in `data/reprogram_k1to3_all_designs_B.csv` and `_A.csv`.

For comparison, at α = 0.5 the best designs for this set are aes V4476, gemm V4415 and spmv V4414, and NCF becomes
1.0986 (B) / 1.2001 (A): not sustainable.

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
