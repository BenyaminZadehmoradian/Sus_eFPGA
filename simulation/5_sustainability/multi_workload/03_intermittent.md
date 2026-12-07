# Scenario 3: the FPGA works only part of the time (intermittent)

> **Data:** the tables of this repository (2026-12-07, generic names): memory case "input in DRAM, output written
> straight to DRAM" (R-U__W-full-U-dw) and the CPU command path.
> Only the designs faster than the CPU (279 of 328) are in this scenario.
> Every result is given in the two SoC accounting modes (2026-12-06, `../accounting_modes.md`): **B** = DRAM static counted
> while the FPGA runs (CPU power-gated), **A** = also the CPU's static power without DRAM. The example uses B, A in brackets.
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
columns `E_soc_e2e_B_uJ` / `E_soc_e2e_A_uJ` and `E_cpu_e2e_total_uJ` in `../data/single_design_ncf.csv`;
every run is end to end, i.e. with the CPU reading the result):

```
A_n = 0.0767 × 57.983 / 8.5187
    = 0.5221
E_n = 1.3914 / 6.8838
    = 0.2021      (A 2.2522 / 6.8838 = 0.3272)
```

If half of the runs are on the FPGA (f = 0.5, α = 0.2):

```
NCF = 0.2 × 1.5221
    + 0.8 × (0.5 × 0.2021 + 0.5)
    = 0.3044 + 0.4808
    = 0.7853      (A 0.8353)
```

Solving NCF < 1 for f:

<img src="figures/formulas/in_fc.png" width="292" alt="in fc">

Example (aes V3301, α = 0.2):

```
f_c = 0.2 × 0.5221
      / (0.8 × (1 − 0.2021))
    = 0.1636   (16.4 %;  A 0.1940 = 19.4 %)
```

The same number is in column `fc_energy_ideal` of `data/intermittent_fc_B.csv` (`_A.csv`) and in column
`fc_ideal_B` (`fc_ideal_A`) of `../data/single_design_ncf.csv`.

- If `E_n ≥ 1`: the FPGA does not work more cheaply; never.
- If `f_c > 1`: it would have to work more than all the time; never.

### The leaky model (an idle FPGA leaks too)

While the CPU does the job, the FPGA is on and leaks:

<img src="figures/formulas/in_leaky.png" width="217" alt="in leaky">

Example (aes V3301, α = 0.2; `P_st` = 0.0806 W
from column `P_fpga_static_W`):

```
L_n = 0.0767 × 0.0806
      × 5.15 / 6.8838
    = 0.00462
f_c = (0.10441 + 0.8 × 0.00462)
      / (0.8 × (1 + 0.00462
                − 0.2021))
    = 0.10811 / 0.64202
    = 0.1684   (16.8 %;  A 19.9 %)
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
P_n = 0.2021 × 5.15 / 2.538
    = 0.4101      (A 0.6639)
f_c = 0.10441
      / (0.8 × (1 − 0.4101))
    = 0.2212   (22.1 %;  A 38.8 %)
```

In our designs the FPGA is faster than the CPU (T_soc < T_cpu),
so `P_n > E_n` and the two bases differ.

## 3. Observations

### 3.1 Share of the runs or share of the time?

f can be defined in two ways, and in our designs the two differ,
because one run on the FPGA is shorter than on the CPU (T_soc < T_cpu):

- "share of the runs" → energy basis (`fc_energy_ideal`, `fc_energy_leaky` in `data/intermittent_fc_B.csv` and `_A.csv`)
- "share of the time" → power basis (`fc_ideal_ft`)

![two bases](figures/intermittent/energy_vs_power_basis_B.png)

*Figure 6 (mode B; A: `energy_vs_power_basis_A.png`): the f_c of every design with the two bases (α = 0.2). Dashed = equal.*

![fc models](figures/intermittent/fc_models_B.png)

*Figure 6b (mode B; A: `fc_models_A.png`): the lowest f_c of every benchmark with three ways of counting (α = 0.2);
hatched to 100 % = never.*

The two bases differ: the power basis needs a larger share and says "never" more often:
at α = 0.2, 119 designs against 80 (B) and 178 against 119 (A), of 279.

### 3.2 Area and energy both count

In our designs E_n is between 0.059 and 0.73 (B) and 0.078 and 0.89 (A), so:

<img src="figures/formulas/in_approx.png" width="211" alt="in approx">

f_c grows with A_n, i.e. with s, but with E_n this large the energy matters too: a design with E_n near 1 needs
almost all runs on the FPGA, whatever its area.

### 3.3 The choice of pragmas moves f_c several times

At α = 0.2, between the lowest and the highest f_c of every benchmark:

| Benchmark | lowest, B | highest, B | lowest, A | highest, A |
|---|---|---|---|---|
| aes | 16.4 % | 37.3 % | 19.4 % | 50.8 % |
| gemm | 25.1 % | 67.3 % | 36.5 % | 73.9 % |
| gemm_blocked | 22.7 % | 85.0 % | 32.2 % | 91.7 % |
| knn | 53.0 % | 99.5 % | 61.2 % | 99.9 % |
| nw | 46.5 % | 74.6 % | 64.9 % | 96.2 % |
| spmv_ellpack | 38.4 % | 96.4 % | 61.2 % | 99.4 % |
| stencil2d | 94.6 % | 99.2 % | never | never |
| stencil3d | never | never | never | never |
| viterbi | 79.0 % | 98.2 % | never | never |

Largest ratio: gemm_blocked 3.7 times (B), 2.8 times (A).
Data: `data/intermittent_fc_summary_B.csv`, `_A.csv`.

The f_c of the design each rule R1..R25 picks:

![fc by rule](figures/intermittent/fc_by_rule_B.png)

*Figure 7b (mode B; A: `fc_by_rule_A.png`): f_c for the design of every rule. Red hatching = no share is enough.
viterbi has no design in any rule; α = 0.8 is "never" for all.
In aes the R25 design (V156) is no longer faster than the CPU with the command path.*

![fc range](figures/intermittent/fc_range_B.png)

*Figure 7 (mode B; A: `fc_range_A.png`): the range of f_c of all designs of every benchmark
(α = 0.2, energy basis, ideal model). Dot = the best design.*

### 3.4 Leakage of an idle FPGA

If an idle FPGA has a base leakage (the leaky model, section 2), f_c
grows by at most 2.9 % (B) / 2.8 % (A), and no design changes from possible to never.

### 3.5 Never at α = 0.8

s would have to be below 3.7 % (README), and our smallest s is 7.59 % (aes V4472).

## 4. Results

| α | possible designs (of 279): B / A | lowest f_c: B / A |
|---|---|---|
| 0.2 | 199 / 160 | 16.4 % / 19.4 % (aes) |
| 0.5 | 28 / 17 | 65.4 % / 77.6 % (aes) |
| 0.8 | 0 / 0 | — |

- At α = 0.5 only aes and gemm_blocked (B), and only aes (A), have a possible design.
- At α = 0.2 every benchmark except stencil3d (B), and except stencil2d, stencil3d and viterbi (A),
  has at least one possible design.

### The best design can change

At α = 0.5 the design with the lowest f_c is the design with the lowest single-design NCF in every benchmark that has one.
At α = 0.2 they differ in gemm (lowest f_c V3001, lowest NCF V1018), gemm_blocked (B V4472 / V1004, A V4473 / V255) and
knn (V231 / V0) in both modes, in nw (V4602 / V4600) and viterbi (V1017 / V1015) in B, and in spmv_ellpack (V4414 / V3738) in A.
The reason: the lowest NCF at f = 1 can come from a design that saves much energy, while the lowest f_c needs a small
area first. So when the FPGA is used only part of the time, a smaller design can be the better choice.

## 5. Full example: aes V3301

```
s     = 7.67 %
A_fpga = 0.0767 × 57.983
       = 4.4473 mm²
A_n   = 4.4473 / 8.5187
       = 0.5221
E_soc = 1.3914 µJ (B), 2.2522 µJ (A)   T_soc 2.538 µs   (end to end)
E_cpu = 6.8838 µJ                      T_cpu 5.15 µs    (end to end)
E_n   = 0.2021 (B), 0.3272 (A)
```

**Energy basis, ideal, α = 0.2:**

```
B: f_c = 0.2 × 0.5221 / (0.8 × (1 − 0.2021))
       = 0.10441 / 0.63832
       = 0.1636   (16.4 %)
A: f_c = 0.10441 / (0.8 × 0.6728) = 0.1940   (19.4 %)
```

**Power basis:**

```
B: P_n = 0.2021 × 5.15 / 2.538 = 0.4101
   f_c = 0.10441 / (0.8 × 0.5899) = 0.2212   (22.1 %)
A: P_n = 0.6639,  f_c = 0.3883   (38.8 %)
```

**Leaky:**

```
L_n = 0.0767 × 0.0806 W
      × 5.15 µs / 6.8838 µJ
    = 0.00462
B: f_c = (0.10441 + 0.8 × 0.00462)
         / (0.8 × (1 + 0.00462 − 0.2021))
       = 0.10811 / 0.64202
       = 0.1684   (16.8 %)
A: f_c = 0.1995   (19.9 %)
```

So aes must run on the FPGA in at least 16 % (B) / 19 % (A) of the runs.
At α = 0.5 this number reaches 65.4 % (B) / 77.6 % (A),
and at α = 0.8 it is never possible.

## 6. Files

- `data/intermittent_fc_B.csv`, `data/intermittent_fc_A.csv`:
  every design × α: A_n, E_n, P_n and the three f_c
- `data/intermittent_fc_summary_B.csv`, `_A.csv`:
  the lowest and highest f_c of every benchmark

The value `never` means no share is enough.
