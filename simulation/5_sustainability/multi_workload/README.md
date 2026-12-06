# Several benchmarks on one FPGA: three scenarios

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
> were added next to the earlier one: `../accounting_modes.md` and the A/B sections in files 01, 02 and 04.
>
> **Data status (2026-11-29):**
> every number in this folder comes from the current tables of this repository:
> the two files `../data/single_design_ncf.csv` and `../../3_fpga/implementation/data/implementation_results.csv`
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
> in `../data/single_design_ncf.csv`.
> The NCF of the designs rose by 0 to 40 % (median 4.4 % at α = 0.2);
> the largest change is in stencil2d and stencil3d, which have large outputs.
> The best design of every benchmark did not change.

## What this folder says

When we have several jobs (benchmarks) and one FPGA, there are three ways to use it:
all accelerators stay on the FPGA together,
they are loaded onto it one at a time,
or the FPGA works only part of the time and the CPU does the rest.
This folder builds all three from scratch on the designs of this repository
and asks: in each of them, when is CPU + FPGA more sustainable than the CPU alone?

| Scenario | File |
|---|---|
| All on the FPGA, one used at a time (one shared interface) | [01_coresident.md](01_coresident.md) |
| One at a time, with reprogramming | [02_reprogram.md](02_reprogram.md) |
| FPGA only part of the time | [03_intermittent.md](03_intermittent.md) |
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
- SoC energy of one run, end to end: `E_soc`; CPU energy of the same run, end to end: `E_cpu`
  (end to end = including the CPU reading the result)
- share of the embodied (manufacturing) footprint in the total footprint of the CPU: `α` = 0.2, 0.5 or 0.8

Where from:

- 8.519: column `A_cpu_mm2` in `../data/single_design_ncf.csv`
  (8.51866, the Processor area in McPAT).
- 57.983: column `A_die_mm2` of the same file.

### Example for s

Row aes V3301 in `../../3_fpga/implementation/data/implementation_results.csv`:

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

<img src="figures/formulas/ncf_def.png" width="258" alt="ncf def">

Example (aes V3301, α = 0.5):

```
embodied
 = 0.5 × (8.5187 + 4.4473)
   / 8.5187
 = 0.5 × 1.5221
 = 0.7610
```

Fixed work (fw):

<img src="figures/formulas/op_fw.png" width="219" alt="op fw">

Example: columns `E_soc_e2e_total_uJ` = 0.1929
and `E_cpu_e2e_total_uJ` = 6.8876 of the same design in `../data/single_design_ncf.csv`:

```
operational
 = 0.5 × 0.1929 / 6.8876
 = 0.0140
NCF = 0.7610 + 0.0140
    = 0.7750
```

Where 0.1929 comes from (columns of `../../3_fpga/implementation/data/implementation_results.csv`):

```
E_soc_e2e_total_uJ (kernel + CPU reads the result from DRAM)   0.1920
+ eFPGA leak while the CPU reads:
  s × P_fpga_static_W × (T_soc_e2e_us − T_soc_us)
  = 0.0767 × 0.0806 × (2.538 − 2.393)                         0.0009
= 0.1929
```

The same 0.7750 is in column `NCF_fw` of
`../data/single_design_ncf.csv` (row aes V3301, α = 0.5).

Fixed time (ft), with `P = E / T`:

<img src="figures/formulas/op_ft.png" width="308" alt="op ft">

Example: times from columns `T_soc_e2e_us` = 2.538
and `T_cpu_e2e_us` = 5.15:

```
P_soc = 0.1929 / 2.538
      = 0.0760 W
P_cpu = 6.8876 / 5.15
      = 1.3374 W
operational
 = 0.5 × 0.0760 / 1.3374
 = 0.0284
NCF_ft = 0.7610 + 0.0284
       = 0.7894
```

(Microjoules per microsecond are watts.)

If NCF is below 1,
CPU + FPGA is more sustainable than the CPU alone.

### With the two other ways of counting: A and B

Both add the static power of the DRAM (0.5 W) during the FPGA run to E_soc;
A also adds the static power of the idle CPU (without DRAM) ([`../accounting_modes.md`](../accounting_modes.md)).
Example (aes V3301, α = 0.5; columns `E_soc_e2e_A_uJ`, `E_soc_e2e_B_uJ`, `NCF_fw_A`, `NCF_fw_B`):

```
DRAM static  0.5 W × 2.393 µs     = 1.1965 µJ
CPU static   0.3597 W × 2.393 µs  = 0.8608 µJ

E_A = 0.1929 + 1.1965 + 0.8608 = 2.2502 µJ
E_B = 0.1929 + 1.1965          = 1.3894 µJ

NCF_A = 0.7610 + 0.5 × 2.2502 / 6.8876 = 0.9244
NCF_B = 0.7610 + 0.5 × 1.3894 / 6.8876 = 0.8619
```

So with A and B the operational term is no longer small, and the ceiling on s comes down.

### A simplification used everywhere

Expanding the embodied term:

<img src="figures/formulas/emb_lin.png" width="206" alt="emb lin">

Example: `6.807 = 57.983 / 8.5187`.
For aes V3301: `0.5 + 0.5 × 0.0767 × 6.807 = 0.7610`
(the same number as above).

The operational term is small in our designs
(0.014 to 0.26 at α = 0.5, designs faster than the CPU).
So NCF depends almost only on s.
For NCF < 1 we need:

<img src="figures/formulas/s_ceiling.png" width="254" alt="s ceiling">

Here `op = E_soc / E_cpu` (without the factor).
Example (aes V3301, α = 0.5, op = 0.1929/6.8876 = 0.0280):

```
s < 0.5 × (1 − 0.0280)
    / (6.807 × 0.5)
  = 0.1428   (14.3 %)
```

So aes V3301 with s = 7.67 % is below the ceiling.

| α | largest s (with op = 0) |
|---|---|
| 0.2 | 58.8 % |
| 0.5 | 14.7 % |
| 0.8 | 3.7 % |

Our smallest s is 7.67 % (aes V3301).
So at α = 0.8 no design is sustainable,
whatever the scenario.

## Files of this folder

```
multi_workload/
  README.md            this page
  01_coresident.md     all resident, one used
  02_reprogram.md      one at a time
  03_intermittent.md   part of the time
  04_full_search.md    all 511 sets
  data/                every table (csv)
  figures/
    coresident/
    reprogram/
    intermittent/
    formulas/          formula pictures
  scripts/             makes data/, figures/
```

- Folder `data/`:
  - scenario 1: `coresident_*.csv` (sets of 1 to 3 members)
  - scenario 2: `reprogram_*.csv`
  - scenario 3: `intermittent_*.csv`
  - full search, all 511 sets: `sets_full.csv`
  - the same search with methods A and B: `sets_full_A.csv`, `sets_full_B.csv`
    (and `../data/multi_design_ncf_A.csv`, `../data/multi_design_ncf_B.csv`)
- Folder `scripts/`:
  - tables and figures of files 1 to 3: `make_multi_workload.py`
  - full search: `make_sets_full.py` → `data/sets_full.csv`
  - figures: `make_figures.py`
  - formula pictures: `make_formula_images.py` → `figures/formulas/`

Rebuild, from inside this folder:

```
python3 scripts/make_multi_workload.py
python3 scripts/make_sets_full.py
ACCT=A python3 scripts/make_sets_full.py
ACCT=B python3 scripts/make_sets_full.py
python3 scripts/make_figures.py
python3 scripts/make_formula_images.py
```

The first script checks that its single-design NCF
equals `../data/single_design_ncf.csv` (difference < 1e-5).
Its output is the same every time.

## Summary of the results

1. **All on the FPGA, one used at a time** ([01_coresident.md](01_coresident.md)):
   this project has only one interface, so one design works at a time
   and the interface is counted once.
   The best design of each benchmark on its own is not the best for the set:
   with the full search (511 sets) it is within 1 % of the optimum in only 4 % of the cases,
   and it is up to 32 % worse.
   At α = 0.2, 70 sets are sustainable only with the joint choice
   (168 against 98); the largest sustainable set has 5 benchmarks.
2. **The table `../data/multi_design_ncf.csv`** is now this full search
   (all designs, one shared interface, one used at a time).
   The earlier version had a few designs per benchmark and showed this effect
   only up to 1.3 %.
3. **One at a time, with reprogramming** ([02_reprogram.md](02_reprogram.md)):
   the cost of reprogramming (time, power and energy) is taken as zero.
   The FPGA is only as large as the largest design, so at α = 0.2
   all 511 sets are sustainable.
   The designs must be chosen together:
   the optimum fills the free room under the largest design with a lower-energy design.
   Choosing each one alone is at most 2.5 % worse.
4. **FPGA part of the time** ([03_intermittent.md](03_intermittent.md)):
   area decides, not power.
   The choice of pragmas moves the required share by up to 4.5 times.
5. **Full search** ([04_full_search.md](04_full_search.md)):
   one DSE rule for all is near the optimum in only 4 % of the cases.
   In 71 sustainable sets (α = 0.2) one member alone is not sustainable.
6. **New formulas** (section 6 of [04_full_search.md](04_full_search.md)):
   sustainability is set almost only by s (op ≈ 0.15, end to end).
   From the resource table, without a search, a ceiling on the number of benchmarks is found
   (α = 0.2: 8, α = 0.5: 3; search: 5 and 2).
   Reprogramming (at zero cost) is almost always
   more sustainable than "all on the FPGA".
7. **Methods A and B** (section 2.2 of [04_full_search.md](04_full_search.md)):
   with the static power of the DRAM (and, in A, of the CPU) during the FPGA run, fewer sets are sustainable.
   At α = 0.2, "all on the FPGA" goes from 168 to 39 (A) and 74 (B),
   and reprogramming from 511 to 426 and 507.
   At α = 0.5 only 1 (A) and 5 (B) reprogramming sets stay sustainable.
