# Scenario 3: the FPGA works only part of the time (intermittent)

> **Data:** the tables of this repository (2026-12-05, generic names): memory case "input in DRAM, output written
> straight to DRAM" (R-U__W-full-U-dw) and the CPU command path.
> Only the designs faster than the CPU (191 of 227) are in this scenario.
> This scenario is built only with the earlier way of counting the energy (not A and B; `../accounting_modes.md`).
> Common model and symbols: [README.md](README.md).

## 1. The machine

- One design is on the FPGA.
- Over the lifetime of the system, only part of the runs of this job
  are done on the FPGA. The CPU does the other runs.
- The manufacturing footprint of the FPGA (embodied) is paid once,
  whether it works or not.
- The energy saving comes only when it works.

Question: **what share of the runs must at least be on the FPGA
for CPU + FPGA to be more sustainable than the CPU alone?**
This share is called `f_c`.

## 2. Formulas

### The ideal model (an idle FPGA costs nothing)

Of N runs, n are on the FPGA and `f = n / N`:

<img src="figures/formulas/in_ncf.png" width="350" alt="in ncf">

Example (aes V3301; column `u_max_pct` in `../../3_fpga/implementation/data/implementation_results.csv`,
columns `E_soc_e2e_total_uJ` and `E_cpu_e2e_total_uJ` in `../data/single_design_ncf.csv`;
every run is end to end, i.e. with the CPU reading the result):

```
A_n = 0.0767 × 57.983 / 8.5187
    = 0.5221
E_n = 0.1929 / 6.8876
    = 0.02801
```

If half of the runs are on the FPGA (f = 0.5, α = 0.2):

```
NCF = 0.2 × 1.5221
    + 0.8 × (0.5 × 0.02801 + 0.5)
    = 0.3044 + 0.4112
    = 0.7156
```

Solving NCF < 1 for f:

<img src="figures/formulas/in_fc.png" width="292" alt="in fc">

Example (aes V3301, α = 0.2):

```
f_c = 0.2 × 0.5221
      / (0.8 × (1 − 0.02801))
    = 0.1343   (13.4 %)
```

The same number is in column `fc_energy_ideal` of `data/intermittent_fc.csv`.

- If `E_n ≥ 1`: the FPGA does not work more cheaply; never.
- If `f_c > 1`: it would have to work more than all the time; never.

### The leaky model (an idle FPGA leaks too)

While the CPU does the job, the FPGA is on and leaks:

<img src="figures/formulas/in_leaky.png" width="217" alt="in leaky">

Example (aes V3301, α = 0.2; `P_st` = 0.0806 W
from column `P_fpga_static_W`):

```
L_n = 0.0767 × 0.0806
      × 5.15 / 6.8876
    = 0.00462
f_c = (0.10441 + 0.8 × 0.00462)
      / (0.8 × (1 + 0.00462
                − 0.02801))
    = 0.10811 / 0.78129
    = 0.1384   (13.8 %)
```

(column `fc_energy_leaky`)

With `L_n = 0` it is the ideal model.

### Two bases: share of the runs or share of the time

The formulas above use the **energy of one run** (`E_n`).
This means f = the share of the **number of runs**.

If f is taken as the share of the **time**, the power ratio
replaces E_n:

<img src="figures/formulas/in_power.png" width="212" alt="in power">

Example (aes V3301, `T_soc_e2e_us` = 2.538, `T_cpu_e2e_us` = 5.15):

```
P_n = 0.02801 × 5.15 / 2.538
    = 0.05683
f_c = 0.10441
      / (0.8 × (1 − 0.05683))
    = 0.1384   (13.8 %)
```

In our designs the FPGA is faster than the CPU (T_soc < T_cpu),
so `P_n > E_n` and the two bases differ.

## 3. Observations

### 3.1 Share of the runs or share of the time?

f can be defined in two ways, and in our designs the two differ,
because one run on the FPGA is shorter than on the CPU (T_soc < T_cpu):

- "share of the runs" → energy basis (`fc_ideal`, `fc_leaky` in the table)
- "share of the time" → power basis (`fc_ideal_ft`)

![two bases](figures/intermittent/energy_vs_power_basis.png)

*Figure 6: the f_c of every design with the two bases (α = 0.2). Dashed = equal.*

![fc models](figures/intermittent/fc_models.png)

*Figure 6b: the lowest f_c of every benchmark with three ways of counting (α = 0.2).
The differences are small; the largest is stencil3d (71.4 % against 76.7 %).*

For small f_c the two bases are almost the same.
For large f_c the power basis says "never" more often:
at α = 0.2, 42 designs against 37 (of 191).

### 3.2 Area decides, not power

In our designs E_n is between 0.028 and 0.51, so:

<img src="figures/formulas/in_approx.png" width="211" alt="in approx">

i.e. f_c is almost proportional to A_n, i.e. to s.

### 3.3 The choice of pragmas moves f_c several times

At α = 0.2, between the lowest and the highest f_c of every benchmark:

| Benchmark | lowest | highest |
|---|---|---|
| aes | 13.4 % | 27.3 % |
| gemm | 17.5 % | 78.4 % |
| gemm_blocked | 16.1 % | 67.2 % |
| knn | 44.7 % | 98.8 % |
| nw | 37.5 % | 50.6 % |
| spmv_ellpack | 25.6 % | 94.7 % |
| stencil2d | 60.6 % | 81.5 % |
| stencil3d | 71.4 % | 76.1 % |
| viterbi | 53.9 % | 77.9 % |

Largest ratio: gemm 4.5 times, gemm_blocked 4.2 times.

The f_c of the design each rule R1..R25 picks:

![fc by rule](figures/intermittent/fc_by_rule.png)

*Figure 7b: f_c for the design of every rule. Red hatching = no share is enough.
viterbi has no design in any rule; α = 0.8 is "never" for all.*

- Rule R25 (smallest s among the designs faster than the CPU)
  gives the lowest f_c of the rules at α = 0.2 in 7 of 8 benchmarks
  (in knn and nw other rules reach the same design too);
  in aes the R25 design (V156) is no longer faster than the CPU with the command path.
- The rules that put speed first (R1..R6) give large designs in gemm, gemm_blocked,
  stencil2d and stencil3d that never pay off.

![fc range](figures/intermittent/fc_range.png)

*Figure 7: the range of f_c of all designs of every benchmark
(α = 0.2, energy basis, ideal model). Dot = the best design.*

### 3.4 Leakage of an idle FPGA

If an idle FPGA has a base leakage (the leaky model, section 2), f_c
grows by at most 3.1 % and no result changes.

### 3.5 Never at α = 0.8

s would have to be below 3.7 % (README), and our smallest s is 7.67 %.

## 4. Results

| α | possible designs (of 191) | lowest f_c |
|---|---|---|
| 0.2 | 154 | 13.4 % (aes) |
| 0.5 | 34 | 53.7 % (aes) |
| 0.8 | 0 | — |

- At α = 0.5 six benchmarks (knn, nw, spmv_ellpack, stencil2d, stencil3d, viterbi)
  are not possible with any design.
- At α = 0.2 every benchmark has at least one possible design.

### The best design does not change

In our data the best design of every benchmark in this scenario is the best design of the single-design NCF
(α = 0.2 and 0.5), except one near-tie: knn at α = 0.2
(lowest f_c with V231, 44.70 % against V0 44.74 %;
lowest NCF with V0, 0.6065 against V231 0.6069).
f_c and NCF both depend almost only on s.
So this scenario does not change the choice of design.
It only says how much that design must be used.

## 5. Full example: aes V3301

```
s     = 7.67 %
A_fpga = 0.0767 × 57.983
       = 4.4473 mm²
A_n   = 4.4473 / 8.5187
       = 0.5221
E_soc = 0.1929 µJ   T_soc 2.538 µs   (end to end)
E_cpu = 6.8876 µJ   T_cpu 5.15 µs    (end to end)
E_n   = 0.1929 / 6.8876
       = 0.02801
```

**Energy basis, ideal, α = 0.2:**

```
f_c = 0.2 × 0.5221
      / (0.8 × (1 − 0.02801))
    = 0.10441 / 0.77759
    = 0.1343   (13.4 %)
```

**Power basis:**

```
P_n = 0.02801 × 5.15 / 2.538
    = 0.05683
f_c = 0.10441 / (0.8 × 0.94317)
    = 0.1384   (13.8 %)
```

**Leaky:**

```
L_n = 0.0767 × 0.0806 W
      × 5.15 µs / 6.8876 µJ
    = 0.00462
f_c = (0.10441 + 0.8 × 0.00462)
      / (0.8 × (1 + 0.00462 − 0.02801))
    = 0.10811 / 0.78129
    = 0.1384   (13.8 %)
```

So aes must run on the FPGA in at least 13 % of the runs.
At α = 0.5 this number reaches 53.7 %,
and at α = 0.8 it is never possible.

## 6. Files

- `data/intermittent_fc.csv`:
  every design × α: A_n, E_n, P_n and the three f_c
- `data/intermittent_fc_summary.csv`:
  the lowest and highest f_c of every benchmark

In `data/intermittent_fc.csv`, the value `never` means
no share is enough.
