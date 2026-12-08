# Several benchmarks on one FPGA: three scenarios

> **2026-12-08:** 22 more designs (344 with power, 295 faster than the CPU; `../CHANGES.md`). The exact search was run
> again: the optimum of many sets with gemm_blocked (and some with gemm) is lower, most at alpha 0.2 (B: up to -10.9 %). The numbers written in the
> texts below are of 2026-12-07; the tables in `data/` are of 2026-12-08 (the slides, B27-B35, are tied to them).
>
> **2026-12-07:** 115 more designs (rounds k109b to k123 of the eFPGA-CPU repository, same flow): 328 designs with power,
> 279 faster than the CPU. New best single designs in nw, stencil3d, spmv_ellpack, viterbi and gemm_blocked (`../CHANGES.md`).
> The exact search was run again over all designs: the largest sustainable set did not change for any α or mode; the
> optimum of many sets became slightly lower (largest change: reprogramming k = 5, −5 % to −6 %). Every number below and in
> files 01 to 04 is of these tables.

> **2026-12-06: only the two SoC accounting modes A and B.** In both, the DRAM's static power (0.5 W) is counted while
> the FPGA runs, as it is on the CPU-alone side; **A** also counts the CPU's static power (without DRAM, CPU on and idle),
> **B** does not (CPU power-gated) ([`../README.md`](../README.md), section "The model"). The earlier third accounting
> (no static power of the DRAM or the CPU while the FPGA runs) is removed from every table, figure and text here. Every
> data file and every figure that depends on the energy now comes in two versions, `_A` and `_B`.
> The notes below this one are the history; their numbers are of the removed accounting.

<details><summary>History (earlier accounting, before 2026-12-06)</summary>

> **2026-12-05, second (latest):** 9 new designs added with the same flow (k108): 227 designs with power, 191 of them
> faster than the CPU. The best single design of spmv_ellpack is now V3710 (instead of V3001); the other benchmarks did not change.
> The optimum of the sets became slightly better in 29 to 37 "all on the FPGA" sets and 8 reprogramming sets (of 511)
> (at most 1.7 %); the number of sustainable sets and the largest set did not change for any of the three α or the three
> accounting methods.
>
> **2026-12-05, first:** 33 new designs added with the same flow (k107): 218 designs with power, 184 of them faster than
> the CPU. The best single design of no benchmark changed. In "all on the FPGA" the optimum of 13 to 21 of the 511 sets
> became slightly better (at most 4.2 %); the number of sustainable sets and the largest set did not change for any of the
> three α or the three accounting methods; reprogramming did not change.
>
> **2026-12-03:** every design was run again with the generic wrapper names (`accel_top`, `read_port`, `write_port`),
> and knn is now the fixed-point version (the output of the int32 version was all zero).
> 185 designs with power, 159 of them faster than the CPU. Cycles, BRAM and DSP stayed the same for all; the NCF of the
> other designs changed by at most 3.1 %.
> Three designs no longer reach 100 MHz (among them nw V3703; the best nw is now V3726 with the same NCF).
> The new knn is more expensive (its lowest NCF is 1.350 at α = 0.5), so "all on the FPGA" became less sustainable
> (at α = 0.2 sustainable sets 207 → 168).
>
> **2026-12-01:** 37 new designs added (k100, rebuilt with the same flow as k103): 199 designs, 173 of them faster than
> the CPU. The best single design of every benchmark did not change; "all on the FPGA" improved (at α = 0.2 sustainable
> sets 183 → 207); reprogramming did not change.
>
> **2026-11-30:** the data was rebuilt with the memory case "input in DRAM, output written straight to DRAM"
> (R-U__W-full-U-dw, no L2 access), and the CPU command path (register writes and the end notice) is counted too.
> 22 designs are no longer faster than the CPU (140 of 162 remain). The best NCF of every benchmark hardly changed.
> Two more ways of counting the energy (A and B, with the static power of the DRAM and the CPU while the FPGA runs)
> were added next to the earlier one: the A/B description in `../README.md` (until 2026-12-08 also `../accounting_modes.md`) and the A/B sections in files 01, 02 and 04.
>
> **Data status (2026-11-29):**
> every number in this folder comes from the current tables of this repository:
> the two files `../data/single_design_ncf_detail.csv` and `../../3_fpga/implementation/data/implementation_results_detail.csv`
> (162 designs, 9 benchmarks).
> The power of every design was measured again
> (SAIF net names corrected; `../README.md`).
> The numbers, tables and figures of this folder were rebuilt with the new data.
> The changes are small: NCF at most 0.5 %, and the best design of every benchmark did not change.
>
> **2026-11-30: NCF is now end to end.**
> The energy and time of every run include the CPU reading the result:
> on the SoC from DRAM, plus the leakage of the eFPGA during that time;
> on the CPU alone from its own cache.
> Columns: `E_soc_e2e_total_uJ`, `E_cpu_e2e_total_uJ`, `T_soc_e2e_us`, `T_cpu_e2e_us`
> in `../data/single_design_ncf_detail.csv`.
> The NCF of the designs rose by 0 to 40 % (median 4.4 % at α = 0.2);
> the largest change is in stencil2d and stencil3d, which have large outputs.
> The best design of every benchmark did not change.

</details>

## What this folder says

When we have several jobs (benchmarks) and one FPGA, there are three ways to use it:
all accelerators stay on the FPGA together,
they are loaded onto it one at a time,
or the FPGA works only part of the time and the CPU does the rest.
This folder builds all three from scratch on the designs of this repository
and asks: in each of them, when is CPU + FPGA more sustainable than the CPU alone?
Every result is given for the two SoC accounting modes, A and B.

| Scenario | File |
|---|---|
| All on the FPGA, one used at a time (one shared interface) | [`../README.md`](../README.md), section "Several benchmarks on one FPGA"; the slides, backups B29 (worked example aes + nw) and B30 (size ceiling and assumptions) |
| One at a time, with reprogramming | [`../README.md`](../README.md), section "Several benchmarks on one FPGA"; the slides, backups B31 (worked example aes + gemm + spmv_ellpack), B32 (all 9 benchmarks: one by one vs together) and B33 (gap over all 511 sets, assumptions) |
| FPGA only part of the time | [`../README.md`](../README.md), section on intermittent use (columns `fc_*`); the slides, backups B34 (ideal and leaky f_c, example aes V3301) and B35 (f_c of every faster design) |
| Full search over all 511 sets | [04_full_search.md](04_full_search.md) |

Under every formula there is a **numerical example**,
with the file and column each number comes from.
The main example of this file: design aes V3301 at α = 0.5.

## Common model

This model is the model of `../README.md`.
Only a summary is given here, so that each file can be read on its own.

### Symbols

- CPU area (from McPAT): `A_cpu` = 8.519 mm²
- die area of the xc7k70t: `A_die` = 5.99 × 9.68 = 57.983 mm²
- largest share of the FPGA resources (LUT, FF, BRAM or DSP): `s`
- FPGA area: `A_fpga = s × A_die`
- SoC energy of one run, end to end, in mode A or B: `E_soc`; CPU energy of the same run, end to end: `E_cpu`
  (end to end = including the CPU reading the result)
- share of the embodied (manufacturing) footprint in the total footprint of the CPU: `α` = 0.2, 0.5 or 0.8

Where from:

- 8.519: column `A_cpu_mm2` in `../data/single_design_ncf_detail.csv`
  (8.51866, the Processor area in McPAT).
- 57.983: column `A_die_mm2` of the same file.

### Example for s

Row aes V3301 in `../../3_fpga/implementation/data/implementation_results_detail.csv`:

```
LUT_pct 7.67   FF_pct 4.53
BRAM_pct 7.41  DSP_pct 0.00

s = max(7.67, 4.53, 7.41, 0)
  = 7.67 %
A_fpga = 0.0767 × 57.983
       = 4.4473 mm²
```

The same number is in column `u_max_pct`.

### NCF formula

```math
\mathrm{NCF} = \mathrm{embodied} + \mathrm{operational}
\mathrm{embodied} = \alpha\,\dfrac{A_\mathrm{cpu} + A_\mathrm{fpga}}{A_\mathrm{cpu}}
```

Example (aes V3301, α = 0.5):

```
embodied
 = 0.5 × (8.5187 + 4.4473)
   / 8.5187
 = 0.5 × 1.5221
 = 0.7610
```

### The SoC energy in modes A and B

Columns of `../../3_fpga/implementation/data/implementation_results_detail.csv` and `../data/single_design_ncf_detail.csv`
(aes V3301):

```
E_soc_e2e_total_uJ (kernel + CPU reads the result from DRAM)   0.1940
+ eFPGA leak while the CPU reads:
  s × P_fpga_static_W × (T_soc_e2e_us − T_soc_us)
  = 0.0767 × 0.0806 × (2.538 − 2.393)                         0.0009
+ DRAM static while the FPGA runs (A and B):
  0.5 W × T_soc_us = 0.5 × 2.393                               1.1965
= E_soc, mode B   (column E_soc_e2e_B_uJ)                      1.3914
+ CPU static without DRAM while the FPGA runs (A only):
  0.3597 W × 2.393                                             0.8608
= E_soc, mode A   (column E_soc_e2e_A_uJ)                      2.2522
```

On the CPU-alone side the DRAM and the CPU are on for the whole run, so `E_cpu` (column `E_cpu_e2e_total_uJ`,
6.8838 µJ) has both static powers in it already.

### Fixed work (fw)

```math
\mathrm{operational} = (1-\alpha)\,\dfrac{E_\mathrm{soc}}{E_\mathrm{cpu}}
```

```
operational B = 0.5 × 1.3914 / 6.8838 = 0.1011
NCF_fw_B      = 0.7610 + 0.1011       = 0.8621
operational A = 0.5 × 2.2522 / 6.8838 = 0.1636
NCF_fw_A      = 0.7610 + 0.1636       = 0.9246
```

The same numbers are in columns `NCF_fw_B` and `NCF_fw_A` of
`../data/single_design_ncf_detail.csv` (row aes V3301, α = 0.5).

### Fixed time (ft), with `P = E / T`

```math
\mathrm{operational} = (1-\alpha)\,\dfrac{P_\mathrm{soc}}{P_\mathrm{cpu}}, \quad P = E/T
```

Times from columns `T_soc_e2e_us` = 2.538 and `T_cpu_e2e_us` = 5.15:

```
P_cpu   = 6.8838 / 5.15  = 1.3367 W
P_soc B = 1.3914 / 2.538 = 0.5482 W
NCF_ft_B = 0.7610 + 0.5 × 0.5482 / 1.3367 = 0.9661
P_soc A = 2.2522 / 2.538 = 0.8874 W
NCF_ft_A = 0.7610 + 0.5 × 0.8874 / 1.3367 = 1.0929
```

(Microjoules per microsecond are watts.) Columns `NCF_ft_B`, `NCF_ft_A`.

If NCF is below 1,
CPU + FPGA is more sustainable than the CPU alone.

### A simplification used everywhere

Expanding the embodied term:

```math
\mathrm{embodied} = \alpha + \alpha\, s\, \dfrac{A_\mathrm{die}}{A_\mathrm{cpu}}
\qquad\quad\; = \alpha + 6.807\,\alpha\, s
```

Example: `6.807 = 57.983 / 8.5187`.
For aes V3301: `0.5 + 0.5 × 0.0767 × 6.807 = 0.7610`
(the same number as above).

For NCF < 1 we need:

```math
\alpha\,(1 + 6.807\, s) + (1-\alpha)\,\mathrm{op} < 1
\Leftrightarrow\; s < \dfrac{(1-\alpha)(1-\mathrm{op})}{6.807\,\alpha}
```

Here `op = E_soc / E_cpu` (without the factor).
Example (aes V3301, α = 0.5):

```
B: op = 1.3914 / 6.8838 = 0.2021
   s < 0.5 × (1 − 0.2021) / (6.807 × 0.5) = 0.1172   (11.7 %)
A: op = 2.2522 / 6.8838 = 0.3272
   s < 0.5 × (1 − 0.3272) / (6.807 × 0.5) = 0.0988   (9.9 %)
```

So aes V3301 with s = 7.67 % is below the ceiling in both modes.

The operational term is not small in A and B:
over the designs faster than the CPU it is 0.030 to 0.366 in B and 0.039 to 0.447 in A (α = 0.5).
So NCF depends on s AND on the energy.
The ceiling with op = 0 (the embodied part alone) is an upper limit that no design can pass:

| α | largest s (with op = 0) |
|---|---|
| 0.2 | 58.8 % |
| 0.5 | 14.7 % |
| 0.8 | 3.7 % |

Our smallest s is 7.59 % (aes V4472).
So at α = 0.8 no design is sustainable,
whatever the scenario and the mode.

## Files of this folder

```
multi_workload/
  README.md            this page
  04_full_search.md    all 511 sets
  data/                every table (csv), _A and _B
  scripts/             makes data/
```

- Folder `data/` (every file once per mode, `_A` and `_B`):
  - scenario 1: `coresident_*_A.csv`, `coresident_*_B.csv` (sets of 1 to 3 members)
  - scenario 2: `reprogram_*_A.csv`, `reprogram_*_B.csv`
  - scenario 3: `intermittent_*_A.csv`, `intermittent_*_B.csv`
  - full search, all 511 sets: `sets_full_A_detail.csv`, `sets_full_B_detail.csv`
    (the same rows as `../data/multi_design_ncf_A_detail.csv`, `../data/multi_design_ncf_B_detail.csv`)
  - `interface_measured.csv`: the measured interface of every design (no mode)
- Folder `scripts/` (each with `ACCT=A` or `ACCT=B`):
  - tables of the scenarios (sets of 1 to 3 members, intermittent): `make_multi_workload.py`
  - full search: `make_sets_full.py` → `data/sets_full_<mode>_detail.csv` (+ short `sets_full_<mode>.csv`)

Rebuild, from inside this folder:

```
for m in A B; do
  ACCT=$m python3 scripts/make_multi_workload.py
  ACCT=$m python3 scripts/make_sets_full.py
done
```

The first script checks that its single-design NCF
equals `../data/single_design_ncf_detail.csv` (`NCF_fw_A` / `NCF_fw_B`, difference < 1e-4: the table keeps 4 decimals).
Its output is the same every time.

## Summary of the results

1. **All on the FPGA, one used at a time** (model: `../README.md`; example and assumptions: slide backups B29, B30):
   this project has only one interface, so one design works at a time
   and the interface is counted once.
   The best design of each benchmark on its own is not the best for the set:
   with the full search (511 sets × 3 α) it is within 1 % of the optimum in only 5 % to 6 % of the cases
   (B 87, A 75 of 1533), and it is up to 30 % worse.
   At α = 0.2, B: 81 sets are sustainable with the joint choice against 58 one by one;
   A: 50 against 30. The largest sustainable set has 5 benchmarks (B) / 4 (A).
   At α = 0.5 no set of two or more benchmarks is sustainable.
2. **The tables `../data/multi_design_ncf_A_detail.csv` and `_B_detail.csv`** are this full search
   (all designs, one shared interface, one used at a time; and reprogramming).
3. **One at a time, with reprogramming** (model: `../README.md`; examples, gaps and assumptions: slide backups B31-B33):
   the cost of reprogramming (time, power and energy) is taken as zero.
   The FPGA is only as large as the largest design.
   At α = 0.2, 507 (B) and 433 (A) of the 511 sets are sustainable, up to all 9 benchmarks.
   At α = 0.5, 5 sets in B (the largest: aes, gemm, gemm_blocked, NCF 0.998) and only aes alone in A.
   The designs should be chosen together; choosing each one alone is at most 9.5 % (B) / 3.0 % (A) worse at α = 0.2
   and 7.3 % / 11.8 % at α = 0.5.
4. **FPGA part of the time** (slide backups B34, B35; data `data/intermittent_fc_A/B.csv`):
   at α = 0.2, 208 (B) / 169 (A) of the 295 faster designs can pay off; the lowest required share is aes V3301,
   16.4 % (B) / 19.4 % (A) of the runs. At α = 0.5 only 28 (B) / 17 (A) designs, aes and gemm_blocked (B) or aes (A).
   The choice of pragmas moves the required share by up to 3.7 times (gemm_blocked, B).
5. **Full search** ([04_full_search.md](04_full_search.md)):
   one DSE rule for all is near the optimum in only about 3 % of the cases (all on the FPGA).
   Of the 76 (B) / 39 (A) sustainable sets at α = 0.2 (all on the FPGA), 36 / 21 have a member that alone is not sustainable.
6. **Formulas** (section 6 of [04_full_search.md](04_full_search.md)):
   area still decides at α ≥ 0.5, but the energy term is large (mean op ≈ 0.37 in B, 0.51 in A).
   From the resource table, without a search, a ceiling on the number of benchmarks is found
   (α = 0.2: 8, α = 0.5: 3; search: 4 and 1 in both modes).
   Reprogramming (at zero cost) is more sustainable than or equal to "all on the FPGA" in every case.
7. **A against B**: A (CPU on and idle while the FPGA runs) is always the worse of the two for the SoC;
   B is the case of a CPU that is power-gated while its accelerator works.
