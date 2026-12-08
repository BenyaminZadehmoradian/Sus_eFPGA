# Scenario 1: all benchmarks on the FPGA, one used at a time

Name of this scenario: `co-resident`

> **Data:** the tables of this repository (2026-12-07, generic names; 328 designs with power, 279 faster than the CPU): memory case "input in DRAM, output written straight
> to DRAM" (R-U__W-full-U-dw) and the CPU command path;
> the SoC time runs from the first CPU command to the moment the CPU learns of the end.
> Every result is given in the two SoC accounting modes (2026-12-06): **B** = DRAM static counted while the FPGA runs
> (CPU power-gated), **A** = also the CPU's static power without DRAM. The worked example uses B and gives A next to it.
> The common model and the symbols are in the [guide file](README.md).

## 1. The machine

- All accelerators sit on one FPGA (they are **implemented** together).
- Nothing is ever changed (no reprogramming).
- **Only one works at a time.**
  Reason: we built only **one** interface to the processor:
  one m_axi for reading, one m_axi for writing and one AXI-Lite for commands.
  So two accelerators cannot read or write data at the same time.
- This interface is **shared** by all:
  its resources are counted only once.
- One run of each benchmark, one after the other.
- One CPU does the same jobs one after the other
  (the baseline).

Example under every formula of this file:
design **V4409** of aes and design **V4401** of nw, with **α = 0.2**, mode **B** (A in brackets where it differs).
They are the best pair for the set (the optimum of the full search).
The full example of section 5 uses the same two designs and the same α.
Every number comes from one row of `../../3_fpga/implementation/data/implementation_results.csv`.

Why not the best design of each on its own (aes V3301, nw V4600)?
V4409 has no BRAM, and V4401 needs BRAM but few LUTs and DSPs.
So together they lead to a smaller FPGA (section 5).

## 2. Formulas

### Size of the FPGA

This FPGA must hold all designs together.
We add up each resource separately,
then the worst resource sets the size.

There are four resources: LUT, FF, BRAM and DSP.
The share of design b in resource r is `u_b(r)`,
and the share of the interface of the same design is `i_b(r)`.
The interface is built only once,
so we subtract its interface from every design
and add the largest interface once:

```math
s_\mathrm{set} = \max_r \left[\, \sum_b \left( u_b(r) - i_b(r) \right) + \max_b i_b(r) \,\right]
A_\mathrm{fpga} = s_\mathrm{set} \times A_\mathrm{die}
```

**Where does the interface come from?**
From the `utilization_hier` report Vivado gives for the routed design.
The interface is the sum of these three parts:

```
read_port_m_axi_U
write_port_m_axi_U
control_s_axi_U
```

It was measured for all 328 designs (runs sus_gn and gn2 of the eFPGA-CPU repository, 2026-12-03, k107 and k108,
2026-12-05, and k109b to k123, 2026-12-07).
Its file is `data/interface_measured.csv`.

Range:

```
LUT   1372 .. 1565
FF    2252 .. 2672
BRAM  0
DSP   0
```

The interface is the same for all in HLS;
in some designs Vivado removes a part that never changes
(e.g. in aes the second half of every output line is always zero).
knn (fixed-point version) has a slightly larger interface (more pointers).
If the interface is locked so that it is exactly the same for all (study k98 of eFPGA-CPU, dont_touch),
the NCF of the best designs rises by only 0 to 0.75 % (aes about 3 %)
and the best design of no benchmark changes.
So here the real interface of every design, the one Vivado built, is counted.

Example. The columns are `LUT_pct`, `FF_pct`, `BRAM_pct` and `DSP_pct`,
and the interface of every design comes from `data/interface_measured.csv`
(aes V4409: 1377 LUT, 2254 FF; nw V4401: 1442 LUT, 2513 FF):

```
        aes    nw   ifc_aes  ifc_nw  total
LUT    9.68  9.01    3.36     3.52   15.33
FF     4.77  6.67    2.75     3.06    8.69
BRAM   0.00 20.74    0.00     0.00   20.74
DSP    0.00  0.00    0.00     0.00    0.00

total = aes + nw − ifc_aes − ifc_nw + max(ifc_aes, ifc_nw)
s_set = 20.74 %   (BRAM)
A_fpga = 0.2074 × 57.983
       = 12.026 mm²
```

Why the worst resource? An FPGA is a uniform array.
If BRAM runs short, the whole array must grow,
even if the LUTs stay empty.

**An important simplification:** one shared FPGA is never
larger than the sum of separate FPGAs:

```math
s_\mathrm{set} \;\leq\; \sum_b \max_r u_b(r) = \sum_b s_b
```

Example for aes and nw:

```
separate FPGAs:  9.68 + 20.74 = 30.42 %
one FPGA:                      20.74 %
```

### Time and energy

**Starting point:** every design was implemented and simulated **alone**.
The numbers of every design are in one row of `../../3_fpga/implementation/data/implementation_results.csv`.
There is no simulation with two designs together on one FPGA.
So the time and energy of the set are built from the single numbers.
This is an **estimate**, not a simulation.

Every run is counted **end to end** (2026-11-30):
the accelerator does the job and then the CPU reads the result once from DRAM.

The columns used, for these two designs:

```
T_soc_us  (accelerator time with the command path, µs)
  aes 2.383     nw 129.623
T_soc_e2e_us  (the same + the CPU reading the result)
  aes 2.528     nw 130.284
E_accel_dyn_uJ
  aes 0.0375    nw 12.2343
E_L2_DRAM_dyn_uJ
  aes 0.0123    nw 0.0492
E_soc_total_uJ  (accelerator, total)
  aes 0.0681    nw 14.4503
E_soc_e2e_total_uJ  (the same + reading the result)
  aes 0.2000    nw 15.1915
P_fpga_static_W
  aes 0.07961   nw 0.08060
```

The name of every column says which part it belongs to,
and whether it is dynamic (`dyn`), static or leakage (`static`),
or the sum of both (`total`).
The full list of columns is in `../csv_columns.md`.

- Column `E_accel_dyn_uJ`:
  the **dynamic** energy of the accelerator
  (there is no crossbar: the two ports are only wired together).
  It comes from the Vivado report with the simulation activity.
- Column `E_L2_DRAM_dyn_uJ`:
  the **dynamic** energy of the L2 and DRAM reads and writes on the processor side.
- Column `P_fpga_static_W`:
  the **static** (leakage) power of the **whole** xc7k70t chip in the Vivado report.
  This chip is a plain FPGA and has no processor.
  The leakage belongs to every transistor of the chip, used or not.
- Column `E_efpga_static_uJ`:
  the **static** energy of the eFPGA, i.e. only the share s of the chip for this design.
  It equals the leakage power of the whole chip × s × T.
- Column `E_soc_total_uJ`:
  the sum of the energy of the accelerator, L2/DRAM and the eFPGA leakage (dynamic and static).
- Column `E_soc_e2e_total_uJ`:
  the same, plus the energy of the whole CPU while it reads the result from DRAM
  (`../../4_soc/cpu_reads_result.md`). The difference of these two columns, `E_read`, is the energy of that read:
  aes 0.1319 and nw 0.7412 µJ. This column has no DRAM or CPU static power for the time the FPGA runs; the mode adds
  it (next item).
- Columns `E_dram_static_fpga_run_uJ` and `E_cpu_static_fpga_run_uJ` of `../data/single_design_ncf.csv`:
  the static energy of the DRAM (0.5 W) and of the CPU without DRAM (0.3597 W) during `T_soc_us`
  (aes 2.383 µs, nw 129.623 µs): aes 1.1915 / 0.8572 µJ, nw 64.8115 / 46.6266 µJ.
  Mode B counts the first, mode A both: `E_st,run`.

**Step 1: time.**
Only one works at a time, so the times add up:

```math
T_\mathrm{set} = \sum_b T_b
```

The time of every design is end to end (`T_soc_e2e_us`):

```
T_set = 2.528 + 130.284
      = 132.812 µs
```

**Step 2: the energy of the work.**
The work each accelerator does does not change in the set.
So the dynamic energy of the accelerator, the L2 and DRAM energy,
the energy of the CPU reading the result (`E_read`) and the static energy of the mode while the FPGA runs
(`E_st,run`) of every design are taken from the tables as they are:

```math
E_{\mathrm{work},b} = E_{\mathrm{accel,\,dyn},b} + E_{\mathrm{L2/DRAM,\,dyn},b} + E_{\mathrm{read},b} + E_{\mathrm{st,run},b}
E_{\mathrm{st,run},b} = P_\mathrm{DRAM,st}\, T_{\mathrm{fpga},b} \;\; (\mathrm{B}), \quad (P_\mathrm{DRAM,st} + P_\mathrm{CPU,st})\, T_{\mathrm{fpga},b} \;\; (\mathrm{A})
```

```
B: aes: 0.0375 + 0.0123 + 0.1319 + 1.1915
      = 1.3732 µJ
   nw:  12.2343 + 0.0492 + 0.7412 + 64.8115
      = 77.8362 µJ
   sum = 79.2094 µJ
A: + 0.8572 (aes) + 46.6266 (nw)
   sum = 126.6932 µJ
```

**Step 3: the leakage power of the device.**
The leakage cannot be taken from the table,
because in the set the FPGA size and the time it is on both change.
We take only the leakage power of the device.
The two Vivado reports give almost the same number (same chip);
we take the larger one (against the FPGA; owner 2026-12-01):

```math
P_\mathrm{st,max} = \max_b\; P_{\mathrm{fpga,\,static},b}
```

```
P_max = max(0.07961, 0.08060)
      = 0.08060 W
```

**Step 4: the energy of the set.**
The work energy of all, plus the leakage of one FPGA of size s_set
during the whole time T_set.
The whole FPGA is on and leaking during all that time,
even the parts that are idle at the moment:

```math
E_\mathrm{soc} = \sum_b E_{\mathrm{work},b} + s_\mathrm{set}\, P_\mathrm{st,max}\, T_\mathrm{set}
```

```
leak = 0.2074 × 0.08060 × 132.812
     = 2.2201 µJ
E_soc B = 79.2094 + 2.2201
        = 81.4295 µJ
E_soc A = 126.6932 + 2.2201
        = 128.9133 µJ
```

(While the CPU reads the result, the FPGA is on and leaking; this is included in `T_set`.)

0.2074 is the s_set of the previous section.

**Unmeasured assumption:** an idle accelerator only leaks
and has no dynamic power, because its clock is gated (clock gating).
The multiplexer and arbiter the shared interface needs
are not in the area or the energy either; neither was implemented.

**Compared with two separate FPGAs:**
the leakage of each is its own `s × P_fpga_static_W × T_soc_e2e_us`:

```
0.0968 × 0.07961 × 2.528   = 0.0195
0.2074 × 0.08060 × 130.284 = 2.1779
sum                        = 2.1974 µJ
```

One shared FPGA leaks about the same, 2.2201 µJ.
During the nw run, which is most of the time, the shared area equals the area of nw.
Only during the 2.53 µs of aes does the larger whole FPGA leak.
But the area (embodied) is much smaller: 20.74 % instead of 30.42 %.

### The CPU side

```math
E_\mathrm{cpu} = \sum_b E_{\mathrm{cpu},b}, \quad T_\mathrm{cpu} = \sum_b T_{\mathrm{cpu},b}
```

Example, from the columns `E_cpu_e2e_total_uJ` and `T_cpu_e2e_us` of `../data/single_design_ncf.csv`
(the CPU runs the kernel and then reads the result from its own cache):

```
E_cpu = 6.8838 + 261.3350
      = 268.2188 µJ
T_cpu = 5.150 + 164.217
      = 169.367 µs
```

### NCF of the set

```math
\mathrm{NCF} = \alpha\,\dfrac{A_\mathrm{cpu} + s_\mathrm{set} A_\mathrm{die}}{A_\mathrm{cpu}} + (1-\alpha)\,\dfrac{E_\mathrm{soc}}{E_\mathrm{cpu}}
```

Example:

```
NCF B = 0.2 × (8.5187 + 12.026)
        / 8.5187
      + 0.8 × 81.4295 / 268.2188
      = 0.4823 + 0.2429
      = 0.7252
NCF A = 0.4823 + 0.8 × 128.9133 / 268.2188
      = 0.4823 + 0.3845
      = 0.8668
```

The same numbers are in `data/sets_full_B.csv` and `data/sets_full_A.csv`:

```
scenario  coresident
set       aes nw
alpha     0.2
policy    min_ncf
```

### Ceiling on the number of benchmarks

With the simplification of the [guide file](README.md):

```math
\mathrm{NCF} < 1 \;\Leftrightarrow\; s_\mathrm{set} < \dfrac{(1-\alpha)(1-\mathrm{op})}{6.807\,\alpha}
```

Example:

```
B: op = 81.4295 / 268.2188
      = 0.3036
   s_set < 0.8 × (1 − 0.3036)
           / (6.807 × 0.2)
         = 0.4093   (40.9 %)
A: op = 128.9133 / 268.2188 = 0.4806
   s_set < 0.3052   (30.5 %)
```

The s_set of this pair is 20.74 %, below both ceilings,
so this pair is sustainable at α = 0.2 in both modes.
This is the same result as the NCF, which came out below 1 (0.7252 and 0.8668).
At α = 0.5 the ceiling becomes 10.2 % (B) / 7.6 % (A) and the same pair is not sustainable (NCF 1.3576 / 1.4462).

s_set grows with every added benchmark.
So there is a ceiling, and α sets where it is.

**The embodied term alone:**
if we leave the energy out (op = 0), the ceiling depends only on α.
The same figure for one design is `../figures/s_max_limit_embodied.png`.

```
s < (1 − α) / α × A_cpu / A_die
  = (1 − α) / α / 6.807

α = 0.2:
s < 0.8 / 0.2 / 6.807
  = 0.588   (58.8 %)
```

Conversely: the largest α at which a given s is still below this line:

```
α = 1 / (1 + 6.807 s)

s = 11.9 %:
α = 1 / (1 + 6.807 × 0.1192)
  = 0.55
```

![embodied limit](figures/coresident/embodied_limit.png)

*Figure 1: the black line is the ceiling; green = sustainable, red = not sustainable (embodied only).
A dashed line is the smallest s_set among all sets of k members
(column `s_set` in the `min_fabric` rows of `data/sets_full_B.csv`; the same in `_A`).
The dot is the largest α at which that set is still below the ceiling.
The same figure for reprogramming is in [scenario 2](02_reprogram.md), section 2.*

**What is k in the figure?** The number of benchmarks together on one FPGA.
k = 1 means only one, and k = 9 means all 9.
Every dashed line is the best possible case for that k:
among all sets of k members, the one that needs the smallest s
(every benchmark with the best combination of its designs).

Example for k = 2: 36 pairs can be built from 9 benchmarks.
The pair aes and gemm_blocked has the smallest s, 11.9 %.
So the k = 2 line is at 11.9 % and every other pair is above it.

The larger k, the higher the line and the further left the dot:
to keep more benchmarks on the FPGA, α must be smaller.

- With 2 benchmarks (aes and gemm_blocked, s 11.9 %) it is sustainable up to α = 0.55.
  With 4 benchmarks only up to 0.36.
  9 benchmarks (111.5 %) do not fit at all.
- This ceiling is optimistic, because the operational term is not added yet.
  At α = 0.2 all 36 pairs are below this line,
  but with the full NCF only 24 (B) / 17 (A) pairs stay sustainable (section 4).
  At α = 0.5 at most two pairs are below the line, and with the full NCF none of them is sustainable in either mode.

## 3. Observations

**The best design of each benchmark on its own is not the best for the set.**

If for every benchmark we take the design that **on its own** has the lowest NCF
and put them together, we get one s for the set.
But the combination that gives the lowest NCF for the **set**
is not necessarily made of those designs.

Example: aes and nw with α = 0.2.

| Choice | aes design | nw design | s of the set | NCF of the set, B | NCF of the set, A |
|---|---|---|---|---|---|
| best of each on its own | V3301 | V4600 | 25.19 % (BRAM) | 0.8048 | 0.9549 |
| best for the set | **V4409** | **V4401** | 20.74 % (BRAM) | **0.7252** | **0.8668** |

Data: `data/coresident_k1to3_all_designs_B.csv` (and `_A`), the rows of these two:

```
naive (own NCF)
optimum (min_ncf)
```

- aes V3301 is better on its own (its NCF alone at α = 0.2 is 0.466 in B, 0.566 in A, and its s 7.67 %).
  But it has 7.41 % BRAM, and BRAM is the bottleneck of nw.
- nw V4600 is the best nw on its own (s 18.43 %, bottleneck LUT, with 17.78 % BRAM and 10.83 % DSP).
  With aes V3301 the BRAM sum becomes 17.78 + 7.41 = 25.19 %.
- The optimum swaps both: aes V4409 has no BRAM (s 9.68 %, bottleneck LUT),
  and nw V4401 needs more BRAM (20.74 %) but few LUTs and no DSP; it is also faster and needs less energy than V4600.
  The BRAM of the set stays at 20.74 %.
- So the combination of the "single bests" is **11.0 % (B) / 10.2 % (A) worse** than the best for the set.
  At α = 0.5 the same combinations are 12.1 % (B) / 11.8 % (A) apart
  (at α = 0.5 the nw of the single best is V4602; section 5 computes α = 0.2).

Over all designs faster than the CPU and all sets of 2 and 3 members (120 sets),
the optimum was found by counting all combinations.
We tested two "one by one" methods: the lowest NCF for each benchmark on its own,
and the smallest area for each benchmark on its own.

| Choice, α = 0.2 | within 1 % of the optimum, B | largest gap, B | within 1 %, A | largest gap, A |
|---|---|---|---|---|
| lowest NCF on its own | 22 of 120 | 17.2 % | 13 of 120 | 27.2 % |
| smallest area on its own | 9 of 120 | 25.2 % | 10 of 120 | 36.6 % |

At α = 0.5 the four numbers are 17 and 16 of 120 (B), 17 and 17 (A).
Data: `data/coresident_policy_summary_B.csv`, `_A.csv`

With the [full search](04_full_search.md) (all 511 sets, 1 to 9 benchmarks),
the one-by-one choice at α = 0.2 is within 1 % of the optimum in only 34 (B) / 22 (A) of the 511 sets
(9 of them are one-member sets).
In 2-member sets 14 (B) / 10 (A) of 36, in 3-member sets 8 / 3 of 84, in 4-member sets 3 / 0 of 126,
and from 5 members up none.
The larger the set, the worse.

## 4. Results

Full search, all 511 sets:

| α | sustainable, optimum: B / A | sustainable, one by one: B / A | largest: B / A |
|---|---|---|---|
| 0.2 | 76 / 39 | 52 / 25 | 4 / 4 benchmarks |
| 0.5 | 2 / 1 | 2 / 1 | 1 / 1 |
| 0.8 | 0 / 0 | 0 / 0 | — |

- At α = 0.5 no set of two or more benchmarks is sustainable:
  B keeps aes (V3301, NCF 0.862) and gemm_blocked (V4473, 0.969), each alone; A only aes (V3301, 0.925).
- At α = 0.2 the number of sustainable sets by size,
  for 1 to 4 benchmarks: B 8, 24, 31, 13; A 6, 17, 14, 2.
- The static energy of the mode does not depend on the FPGA size, so it is part of the work energy of every design
  (`data/sets_full_B.csv`, `data/sets_full_A.csv`, `../data/multi_design_ncf_B.csv`, `../data/multi_design_ncf_A.csv`;
  [`../README.md`](../README.md), section "The model").

## 5. Full example: the pair aes and nw

In this section α = 0.2, mode B (A in brackets).
Data of the four designs, share of each resource of the xc7k70t chip:

```
aes V3301  LUT 7.67  FF 4.53
           BRAM 7.41  DSP 0
           T 2.538 µs
           E_work 1.3758 µJ (A 2.2366)
nw  V4600  LUT 18.43  FF 7.09
           BRAM 17.78  DSP 10.83
           T 138.234 µs
           E_work 83.5532 µJ (A 133.0395)
aes V4409  LUT 9.68  FF 4.77
           BRAM 0  DSP 0
           T 2.528 µs
           E_work 1.3732 µJ (A 2.2304)
nw  V4401  LUT 9.01  FF 6.67
           BRAM 20.74  DSP 0
           T 130.284 µs
           E_work 77.8362 µJ (A 124.4628)
```

Each benchmark on its own picks V3301 and V4600
(NCF alone at α = 0.2: aes 0.466, nw 0.713 in B; 0.566 and 0.864 in A).
V4409 and V4401 on their own are worse (aes 0.494, nw 0.727 in B).

Interfaces (`data/interface_measured.csv`), LUT share:
aes V3301 and V4409 3.36 %, nw V4600 3.50 %, nw V4401 3.52 %.
With two designs the shared interface = the larger one; so only the smaller one is subtracted from the sum.

**With V3301 + V4600 (each the best on its own):**

```
BRAM = 17.78 + 7.41         = 25.19 %
LUT  = 18.43 + 7.67 − 3.36  = 22.74 %
DSP  = 10.83                = 10.83 %
s_set = 25.19 %
```

Bottleneck: BRAM.

**With V4409 + V4401 (the optimum):**

```
BRAM = 20.74 + 0            = 20.74 %
LUT  =  9.01 + 9.68 − 3.36  = 15.33 %
DSP  = 0
s_set = 20.74 %
```

The bottleneck is still BRAM, but smaller.

The NCF of the optimum, step by step:

```
A_cpu  = 8.5187 mm²
A_fpga = 0.2074 × 57.983
       = 12.026 mm²

embodied
 = 0.2 × (8.5187 + 12.026) / 8.5187
 = 0.4823

E_soc B
 = 1.3732 + 77.8362
   + 0.2074 × 0.08060 W × 132.812 µs
 = 79.2094 + 2.2201
 = 81.4295 µJ   (A 128.9133)

E_cpu = 6.8838 + 261.3350
      = 268.2188 µJ

operational
 = 0.8 × 81.4295 / 268.2188
 = 0.2429       (A 0.3845)

NCF = 0.4823 + 0.2429 = 0.7252   (A 0.8668)
```

With V3301 + V4600 the same calculation gives:

```
A_fpga       0.2519 × 57.983 = 14.606 mm²
T_set        2.538 + 138.234 = 140.772 µs
leak         0.2519 × 0.08061 × 140.772 = 2.8585 µJ
E_soc B      1.3758 + 83.5532 + 2.8585 = 87.7875 µJ   (A 138.1346)
embodied     0.5429
operational  0.2618   (A 0.4120)
NCF          0.8048   (A 0.9549)
```

So in this set the single bests are **11.0 % (B) / 10.2 % (A) worse**.
At α = 0.5 the gap is 12.1 % (B): 1.5221 (V3301 + V4602) against 1.3576,
and 11.8 % (A): 1.6165 against 1.4462.
Both designs that were worse on their own are better together.
The reason is the bottleneck: the set is limited by BRAM, so the aes design without BRAM
and the nw design with few LUTs and no DSP fit into the same 20.74 %.

## 6. Files

Every set of 1 to 3 members, for every α and every choice method, per mode:

```
data/
  coresident_k1to3_all_designs_A.csv
  coresident_k1to3_all_designs_B.csv
```

Summary of the table of section 3:

```
data/
  coresident_policy_summary_A.csv
  coresident_policy_summary_B.csv
```

All 511 sets; the rows of this scenario have `coresident` in column `scenario`:

```
data/sets_full_A.csv
data/sets_full_B.csv
```

The measured interface of the 328 designs:

```
data/interface_measured.csv
```

Important columns:

- FPGA size of the set: `s_set`
- time of the set: `T_set_us`
- energy of the set, end to end, in the mode of the file: `E_soc_e2e_total_uJ` (CPU side: `E_cpu_e2e_total_uJ`)
- share of the leakage in the energy: `static_share_of_E_soc`
- area term: `embodied`
- energy term: `operational`
- final value: `NCF`
- how many % above the optimum: `gap_pct`
- whether the designs are the optimum ones: `same_as_optimum`
