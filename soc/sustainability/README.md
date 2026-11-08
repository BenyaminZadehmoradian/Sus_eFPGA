# Sustainability of one design on the FPGA, and the implementation results of every design

Two tables and their figures, all for the FPGA **xc7k70tfbg676-1** (AMD Kintex-7, 28 nm) at 100 MHz, in the scenario
"everything in DRAM":

| file | one row per | content |
|---|---|---|
| `single_design_ncf.csv` | design × α | normalised carbon footprint (NCF) of CPU + FPGA against the CPU alone when ONE design is on the FPGA |
| `implementation_results.csv` | design | every design that reached the FPGA flow: status of each step, timing, resources of the routed design, power and energy of every part |
| `figures/ncf_single_<benchmark>.png` | benchmark | NCF of every design with power results, fixed work / fixed time × α |
| `figures/ncf_single_best.png` | — | lowest NCF per benchmark among the designs faster than the CPU |
| `figures/implementation_<benchmark>.png` | benchmark | resources (%), WNS at 100 MHz and the SoC energy split of every routed design |
| `multi_design_ncf.csv` | set × policy × α × basis | NCF when SEVERAL benchmarks use the FPGA (all at once, or one at a time) |
| `figures/multi_coresident.png`, `figures/multi_reprogram.png` | — | lowest NCF of a set and its shared fabric, by number of benchmarks |

The column guide of both tables is `csv_columns.md`.

## The model

NCF compares the carbon footprint of the SoC (CPU + FPGA) with that of the CPU alone. It has an embodied part (chip
area) and an operational part (energy or power), weighted by α (FOCAL-style first-order model):

```
NCF_fw = α · (A_cpu + A_fpga) / A_cpu  +  (1 − α) · E_soc / E_cpu          fixed work: the same job, compare energy
NCF_ft = α · (A_cpu + A_fpga) / A_cpu  +  (1 − α) · P_soc / P_cpu          fixed time: compare average power (P = E / T)
A_fpga = s · A_die
```

- **NCF < 1**: CPU + FPGA has the smaller footprint. **NCF > 1**: the CPU alone is better.
- **α** = share of the embodied (manufacturing) footprint: 0.2, 0.5, 0.8.
- **s** = the largest utilization among LUT, FF, BRAM and DSP of the routed FPGA design (accelerator + crossbar).
  The design uses only this fraction of the chip, so only this fraction of the area is charged to it.
- **A_die = 5.99 mm × 9.68 mm = 57.98 mm²**, the measured die of the XC7K70T. Source: AMD UG475 *7 Series FPGAs
  Packaging and Pinout* v1.20 (March 13, 2024), page 280, "Figure 4-26: XC7K70T FB676, FBG676, and FBV676 Die
  Dimensions with Capacitor Locations"; the drawing gives the "DIE" as 5.99 × 9.68 (mm). This is the whole die
  (programmable logic, I/O, transceivers, clocking, configuration), not only the logic, so it charges the FPGA its
  full silicon.
- **A_cpu = 8.52 mm²**, the area McPAT reports for the CPU system ("Processor: Area") of the CPU-alone run
  (`../../cpu_alone/`).
- **E_soc** = SoC energy of the kernel, "low" estimate: FPGA dynamic energy (accelerator + crossbar, from Vivado
  `report_power` with the switching activity of a simulation of the routed netlist) + FPGA static power × s × time +
  the L2 / DRAM events of the transfers. The clock converter and the ACE5-Lite adapter are processor-side logic and are
  not counted (they are listed in `implementation_results.csv`, columns `E_cdc_*` and `E_adapter_*`, and in `E_soc_high_uJ`).
  The method is `../estimation_method_dram_case.md`.
- **E_cpu** = CPU-alone energy of the same kernel with cold caches, `-O3`, dynamic + static of the whole CPU system
  (core, L1, L2, DRAM), from `../../cpu_alone/`.
- **Faster than the CPU** (`faster_than_cpu_e2e`) uses the same test as the design selection
  (`../fpga_designs/how_variants_are_selected.md`): end to end, SoC time + the CPU reading the result from DRAM, against
  CPU time + the CPU reading the result from its cache. A design that is slower than the CPU is not an accelerator; its
  NCF is listed for completeness only.
- **Intermittent use** (`fc_*`): if the FPGA design is used for only a fraction f of the runs (the CPU runs the rest),
  NCF < 1 only when f > f_c. `fc_ideal` ignores the idle FPGA's leakage, `fc_leaky` counts it, `fc_ideal_ft` is the
  fixed-time version. Empty = NCF > 1 even at f = 1 (column `intermittent` = `never`).

## Results

![lowest NCF per benchmark](figures/ncf_single_best.png)

Among the designs faster than the CPU:

| benchmark | best design | s (resource) | E_soc / E_cpu | NCF_fw α=0.2 | α=0.5 | α=0.8 |
|---|---|---|---|---:|---:|---:|
| aes | V1700 | 0.122 (LUT) | 0.020 | **0.38** | **0.93** | 1.47 |
| gemm | V144 | 0.207 | 0.095 | **0.56** | 1.25 | 1.95 |
| gemm_blocked | V800 | 0.369 | 0.064 | **0.75** | 1.79 | 2.82 |
| stencil2d | V1002 | 0.800 | 0.173 | 1.43 | 3.31 | 5.19 |
| stencil3d | — | — | — | no design faster than the CPU | | |

- The SoC uses far less energy than the CPU (E_soc / E_cpu 0.02 to 0.17), so the operational part is small.
- NCF is decided mostly by the **area**: A_die / A_cpu = 6.8, so a design that uses a fraction s of the FPGA adds
  6.8 · s to the area ratio. Only designs with small s stay below 1, and only at α = 0.2 (and aes at α = 0.5).
- Several designs that are slower than the CPU have a lower NCF (e.g. gemm_blocked V261, stencil2d V198): they are
  small, but they do not accelerate.

## Several benchmarks on one FPGA

`multi_design_ncf.csv` uses the same model for a SET of benchmarks that share the FPGA, with only designs that are
faster than the CPU. The CPU alone runs the same benchmarks one after another (energy and time summed), and the CPU area
is counted once.

- **co-resident**: all designs are on the FPGA at the same time. The shared fabric is
  s_set = the largest, over LUT / FF / BRAM / DSP, of the SUM of the designs' utilizations; time = the slowest design;
  energy = the designs' dynamic energy + device static × s_set × time.
- **reprogrammed**: one design at a time, the FPGA is reprogrammed between them (reprogramming time and energy taken
  as 0). s_set = the largest s of the designs; time and energy are summed.
- **Policies**: `best_sustainable` = each benchmark keeps its own lowest-NCF design; `min_fabric` = the combination
  with the smallest s_set; `min_ncf` = the combination with the lowest NCF (exhaustive search, the optimum).

![co-resident](figures/multi_coresident.png)
![reprogrammed](figures/multi_reprogram.png)

Result (policy `min_ncf`, fixed work): adding benchmarks makes NCF worse, because every new design adds fabric while
the CPU area stays the same. Co-resident at α = 0.2: aes 0.38, aes + gemm 0.60, + gemm_blocked 1.05; reprogrammed
at α = 0.2: 0.38, 0.56, 0.76, + stencil2d 1.32. Reprogramming is better because the fabric is only as large as the
largest design (aes + gemm co-resident s_set 24.1 %, reprogrammed 20.7 %).

## Status (2026-11-08)

- Power is measured for every design that passed timing at 100 MHz on this FPGA: aes 4, gemm 6, gemm_blocked 6,
  stencil2d 7, stencil3d 5. Every selected design with power results is in the tables.
- Still running, added when done: the designs of rule R25 (smallest s among those faster than the CPU: gemm V1015
  V1017 V1128, gemm_blocked V127 V178 V281, stencil2d V276 V1121, aes V1215), a round of new directive sets made
  for the smallest s, and gemm_blocked V210 V246 V275 V1127, stencil2d V194 V243 V1012 V1013 V1109 V1501,
  aes V156 (the designs the `-O3` selection added).
- fft: no design reached the power step (none is faster than the CPU, `../why_stencil3d_and_fft_are_not_faster.md`).
- The FPGA power of these runs comes from three activity files per run (read, compute, write phases) summed; the
  simulation is functional (no glitch activity, AMD UG907). Between 48 % and 91 % of the design nets get their activity
  from the simulation (column `saif_nets_annotated_pct_min`); Vivado gives the rest default rates. How the activity is
  extracted and why the coverage is below 100 %: `../estimation_method_dram_case.md` §8.1–8.2.
- The clock converter and the ACE5-Lite adapter (processor-side logic at 2 GHz) are in the time (simulated cycles) but
  not in the NCF's energy or area: their 2 GHz timing is not met in FPGA fabric, so only a fabric estimate exists
  (`E_soc_high_uJ`, columns `cdc_*` / `adapter_*`); see `../estimation_method_dram_case.md` §7.
