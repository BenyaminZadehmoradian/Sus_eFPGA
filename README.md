# Sus_eFPGA

Research results of the eFPGA-CPU project: the same integer benchmarks run on a CPU alone and on a CPU + FPGA SoC,
compared in time, power and energy, in the scenario "everything in DRAM".

| folder | content | start with |
|---|---|---|
| `benchmarks/` | the eight integer kernels and their input / expected-output data | `README.md`, then `input_range_LIM.md` (allowed input range) and `coverage_sets.md` (data sets that cover the range) |
| `cpu/` | the CPU-alone simulation (Sniper + McPAT, 28 nm, 1.0 V, 2 GHz): time, power, energy | `README.md` (results), `cpu_model_and_technology.md`, `time_power_energy_method.md`, `csv_columns.md` |
| `fpga/` | the accelerator designs of each benchmark on AMD Kintex-7 xc7k70tfbg676-1: every design of the search and the selected ones | `README.md` (status), `dse_csv_columns.md`, `how_variants_are_selected.md` |
| `soc/` | the CPU + FPGA SoC: how its numbers are estimated, and the CPU's part (reading the result from DRAM) | `README.md`, `estimation_method_dram_case.md`, `cpu_reads_result_from_dram.md` |
