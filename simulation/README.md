# Simulation: every run and every result of the project

The two systems (CPU alone, CPU + FPGA) simulated on the same benchmarks and the same data, in ONE memory case,
"everything in DRAM": at the start the inputs are only in DRAM, and on the SoC the FPGA writes the result straight to
DRAM (`4_soc/estimation_method_dram_case.md`). Folders numbered in the order of the work. Each has a `README.md` (what is
there and why), and where it has them a `data/` folder (the CSV tables), `scripts/` (what the results were made with)
and `figures/`.

```
simulation/
  1_benchmarks/             the kernels, their input data and expected output (the same on both systems)
  2_cpu_alone/              system 1: the CPU alone
    data/                     time, power, energy per benchmark
    scripts/                  Sniper configuration + the program that runs each benchmark
  3_fpga/                   the FPGA accelerator
    interface/                the top code (wrapper + test bench), the same interface for every benchmark
    design_space/             every design tried, and the selected ones
      data/
    implementation/           routed designs: timing, resources, power, output checks
      data/
  4_soc/                    system 2: CPU + FPGA; how its numbers are estimated, CPU reads the result
    data/
  5_sustainability/         normalised carbon footprint (NCF)
    data/  figures/           one design on the FPGA
    multi_workload/           several benchmarks on one FPGA
```

| question | where |
|---|---|
| which kernels, which data? | `1_benchmarks/README.md`, `1_benchmarks/input_range_LIM.md`, `1_benchmarks/coverage_sets.md` |
| how fast and how much energy on the CPU alone? | `2_cpu_alone/README.md`, `2_cpu_alone/data/cpu_dram_case_end_to_end.csv` |
| which FPGA designs were tried, which were selected? | `3_fpga/design_space/README.md`, `3_fpga/design_space/data/` |
| timing, resources, power and energy of each routed design? | `3_fpga/implementation/data/implementation_results.csv` (short), `..._detail.csv` (every column) |
| how is a SoC number estimated, step by step? | `4_soc/estimation_method_dram_case.md`, `4_soc/worked_example.md` |
| is CPU + FPGA greener than the CPU alone? | `5_sustainability/README.md`, `5_sustainability/data/single_design_ncf.csv` (short), `..._detail.csv` (every column) |
| several benchmarks sharing one FPGA? | `5_sustainability/multi_workload/README.md` |
