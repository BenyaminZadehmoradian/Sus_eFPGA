# FPGA implementation: routed designs, timing, resources, power, output checks

Every design of `../design_space/` that went on to the FPGA flow (the selected designs and the later rounds), implemented
on the AMD Kintex-7 **xc7k70tfbg676-1** at 100 MHz with the default Vivado settings, in the memory case "everything in
DRAM" (inputs only in DRAM, result written straight to DRAM).

| file | content |
|---|---|
| `data/implementation_results_detail.csv` | one row per design (467 rows): status of every flow step, timing (worst setup / hold slack at 100 MHz), resources of the routed design (LUT, FF, BRAM, DSP and their share of the chip), power and energy of every part, SoC time, the HLS-versus-routed resource check |
| `data/implementation_results.csv` | the same rows, only the 18 columns behind the paper and slide numbers (copied by `tools/short_csv.py`) |
| `csv_columns.md` | what every column means, with units |

Of the 467 rows, 344 designs passed every step and have power and energy; 123 were stopped by a check (100 MHz not met,
or the design does not fit the FPGA). For the designs of the search tables the reason is in
`../design_space/data/dse/<benchmark>/`, column `vivado_rejected`; the 115 designs added on 2026-12-07 (rounds of
2026-12-06) come from DSE rounds that are not in those tables yet, so their reason is only the `status_*` columns here.

## The steps of every row

1. **C/RTL co-simulation** (Vitis HLS) with the memory latencies of this case (`../../4_soc/data/stall_R-U__W-full-U-dw.json`);
   the output must equal the expected result of `../../1_benchmarks/` (`status_cosim`).
2. **Simulation with the path to the processor**: accelerator + clock converter + ACE5-Lite adapter + memory model; the
   output rebuilt from the AXI write channel must equal the expected result (`status_acp`).
3. **Place and route** of the accelerator at 100 MHz (`status_path_timing`, `WNS_100MHz_ns`, `WHS_100MHz_ns`); a design
   with negative slack or one that does not fit stops here.
4. **Power**: simulation of the routed netlist, its output compared with the RTL edge by edge, one activity file (SAIF)
   of the whole run, Vivado `report_power` (`status_power`, `E_*`, `P_*`).

How each step is run, with the exact commands: `../../4_soc/worked_example.md`. How the numbers are estimated:
`../../4_soc/estimation_method_dram_case.md`. The normalised carbon footprint of these designs is in
`../../5_sustainability/`.
