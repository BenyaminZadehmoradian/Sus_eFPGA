# Scenario 2: one at a time, with reprogramming

Name of this scenario: `reprogrammed`

> **Data:** the tables of this repository (2026-12-05: every design with the generic wrapper names, fixed-point knn):
> memory case "input in DRAM, output written straight to DRAM" (R-U__W-full-U-dw) and the CPU command path.
> The two other ways of counting the energy (A and B) are given side by side in section 4.
> The best spmv_ellpack design is now V3710 (new designs of 2026-12-05); the example uses this design.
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
the three designs **aes V3301**, **gemm V3001** and **spmv_ellpack V3710**,
with **α = 0.2**.
The full example of section 5 uses the same three designs and the same α.
The numbers come from `../../3_fpga/implementation/data/implementation_results.csv`.

## 2. Formulas

### Size of the FPGA

There is only one design at any moment.
So the FPGA must be as large as the largest design:

<img src="figures/formulas/rp_sset.png" width="114" alt="rp sset">

Example, from column `u_max_pct`:

```
s_set = max(7.67, 9.63, 12.61)
      = 12.61 %   (spmv)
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
(column `s_set` in the `reprogram` and `min_fabric` rows of `data/sets_full.csv`).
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
plus `E_read` = `E_soc_e2e_total_uJ` − `E_soc_total_uJ` (the CPU reads the result from DRAM).
Leakage of every design: s_set × the leakage power of the chip × the end-to-end time of that design (`T_soc_e2e_us`).
The leakage power of the chip comes from column `P_fpga_static_W`.

Example (every line: work energy + leakage):

```
aes:  0.1772 + 0.0258
gemm: 72.2607 + 6.9662
spmv: 6.9139 + 0.2753
e1 = 86.619 µJ
```

The CPU side from column `E_cpu_e2e_total_uJ` of `../data/single_design_ncf.csv`
(the CPU runs the kernel and then reads the result from its own cache):

```
ec1 = 6.8876 + 1189.5732
    + 44.5830
    = 1241.044 µJ
```

### NCF

<img src="figures/formulas/rp_ncf.png" width="304" alt="rp ncf">

Example:

```
A_fpga = 0.1261 × 57.983
       = 7.312 mm²

NCF = 0.2 × (8.5187 + 7.312)
      / 8.5187
    + 0.8 × 86.619 / 1241.044
    = 0.3717 + 0.0558
    = 0.4275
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

Example for all 9 benchmarks, with α = 0.2.
The largest design belongs to viterbi
and sets the size at 27.4 %.
The optimum changes five designs.
The numbers are from the columns `u_max_pct` and the work energy of `../../3_fpga/implementation/data/implementation_results.csv`:

| Benchmark | One by one | Optimum |
|---|---|---|
| gemm | V3001 | V2108 |
| size | 9.6 % | 16.7 % |
| work energy | 72.3 µJ | 61.8 µJ |
| gemm_blocked | V3201 | V255 |
| size | 8.9 % | 20.7 % |
| work energy | 69.8 µJ | 55.8 µJ |
| knn | V0 | V266 |
| size | 23.4 % | 26.2 % |
| work energy | 19.3 µJ | 18.2 µJ |
| spmv | V3710 | V3738 |
| size | 12.6 % | 16.5 % |
| work energy | 6.9 µJ | 6.7 µJ |
| stencil2d | V295 | V3016 |
| size | 22.5 % | 23.7 % |
| work energy | 48.9 µJ | 48.5 µJ |

All five new designs stay below 27.4 %,
so the size does not change and only the energy goes down.
From the 9-member rows of this scenario in `data/sets_full.csv`:

```
own:     s 27.4 %  NCF 0.6699
optimum: s 27.4 %  NCF 0.6642
gap = 100 × (0.6699/0.6642 − 1)
    = 0.86 %
```

![own vs optimum](figures/reprogram/ncf_vs_k.png)

*Figure 2: the best set of every size, with two methods and three values of α.
Orange is the one-by-one choice and green the optimum of the set.
The number above every dot is the gap from orange to green.
The red line is where NCF equals 1.*

**Over all 511 sets:**

- Only in 35 sets is the one-by-one choice the optimum.
- All the swaps are of one kind:
  a larger design with a lower work energy,
  and only in gemm, gemm_blocked, knn, spmv and stencil2d.
- The gap is small,
  because a swap only lowers the operational term:

| α | median gap | largest gap |
|---|---|---|
| 0.2 | 0.70 % | 2.46 % |
| 0.5 | 0.20 % | 0.64 % |
| 0.8 | 0.05 % | 0.16 % |

At α = 0.2 the gap is below 1 % in 331 of the 511 sets.
For the two other values of α it is below 1 % in every set.

A common rule is much worse:
at α = 0.2 only 61 of 255 sets are within 1 % of the optimum,
and the largest gap is 93.6 %.
A common rule means the best of the rules R01 to R25,
one rule for all benchmarks.

### 3.2 All benchmarks have the same weight

One run of each benchmark is counted.
If one runs more often than the others, its share of the energy grows and NCF changes.
We have no real measurement of the job mix, so the weights are equal.

## 4. Results

Full search, all 511 sets (1 to 9 benchmarks):

| α | sustainable (of 511) | largest |
|---|---|---|
| 0.2 | 511 | 9 benchmarks |
| 0.5 | 13 | 4 benchmarks |
| 0.8 | 0 | — |

The numbers are for the optimum of the set.
The best set of every size is in figure 2.

### The two other ways of counting the energy: A and B

Both methods count the static power of the DRAM (0.5 W) during the FPGA run;
method A also counts the static power of the idle CPU (without DRAM), method B does not
([`../accounting_modes.md`](../accounting_modes.md); full search: `data/sets_full_A.csv`, `data/sets_full_B.csv`).

| α | sustainable (of 511): earlier / A / B | largest set: earlier / A / B |
|---|---|---|
| 0.2 | 511 / 426 / 507 | 9 / 9 / 9 |
| 0.5 | 13 / 1 / 5 | 4 / 1 / 3 |
| 0.8 | 0 / 0 / 0 | — |

- At α = 0.5 method A keeps only aes (V3301, NCF 0.924);
  the largest sustainable set of method B is aes, gemm and gemm_blocked (V3301, V3001, V3201; NCF 0.998).
- In these two methods the one-by-one choice is further from the optimum (α = 0.5, largest gap: A 11.9 %,
  B 7.3 %; earlier 0.64 %), because the extra static energy grows with the time of the design, and a faster,
  larger design is worth more.

## 5. Full example: three benchmarks

The three benchmarks aes, gemm and spmv_ellpack, with α = 0.2.
The design of every benchmark is its own best.
Here one by one is the optimum:
the largest design is spmv with 12.61 %,
and the lower-energy gemm design (V2108, 16.7 %) is larger than that,
so there is no free room for it.

```
aes  V3301  s 7.67 %   T 2.538 µs
gemm V3001  s 9.63 %   T 685.400 µs
spmv V3710  s 12.61 %  T 27.091 µs
```

**Size and the embodied term:**

```
s_set = max(7.67, 9.63, 12.61)
      = 12.61 %
A_fpga = 0.1261 × 57.983
       = 7.312 mm²
emb = 0.2 × (8.5187 + 7.312)
      / 8.5187
    = 0.3717
```

**One run of each:**

```
e1  = (0.1772 + 0.0258)
    + (72.2607 + 6.9662)
    + (6.9139 + 0.2753)
    = 86.619 µJ
ec1 = 6.8876 + 1189.5732 + 44.5830
    = 1241.044 µJ
```

In every bracket: the work energy (with reading the result), plus the leakage of s_set during the end-to-end time of
that design. The times are end to end (`T_soc_e2e_us`).

**The operational term and NCF:**

```
op  = 86.619 / 1241.044
    = 0.06980
NCF = 0.3717 + 0.8 × 0.06980
    = 0.3717 + 0.0558
    = 0.4275
```

So this set is sustainable at α = 0.2, because NCF is below 1.
The same number is in `data/reprogram_k1to3_all_designs.csv`.

For comparison, at α = 0.5 NCF becomes 0.9641.
This is sustainable too, but close to 1.

## 6. Files

Every set of 1 to 3 members, for every α and every choice method:

```
data/
  reprogram_k1to3_all_designs.csv
```

All 511 sets; the rows of this scenario have `reprogram` in column `scenario`:

```
data/sets_full.csv
```

Important columns:

- chip size: `s_set`
- final value: `NCF`
- energy of one run of each benchmark, end to end, SoC side: `E_soc_e2e_per_round_uJ`
- the same energy, processor side: `E_cpu_e2e_per_round_uJ`
