# Sus_eFPGA

Research results of the eFPGA-CPU project: the same integer benchmarks run on two systems, compared in time, power and
energy, in the scenario "everything in DRAM" (at the start the inputs are only in DRAM):

1. **CPU alone:** an Arm Cortex-A510-class CPU at 2 GHz (28 nm, 1.0 V), simulated with Sniper + McPAT.
2. **SoC:** the same CPU with an FPGA accelerator (AMD Kintex-7 xc7k70tfbg676-1, 100 MHz) on the processor's coherent port.

## Folders

| folder | content | start with |
|---|---|---|
| `benchmarks/` | the eight integer kernels, their input data and expected output (the same on both systems) | `README.md`, then `input_range_LIM.md` (allowed input range) and `coverage_sets.md` (data sets that cover the range) |
| `cpu_alone/` | system 1: the CPU-alone simulation, time, power and energy per benchmark | `README.md` (results), `worked_example.md` (one run step by step), then `cpu_model_and_technology.md`, `time_power_energy_method.md`, `csv_columns.md` |
| `soc/` | system 2: the SoC; how its numbers are estimated, the FPGA designs, the CPU reading the result | `README.md`, then `estimation_method_dram_case.md` and `worked_example.md` (one design step by step) |

```
benchmarks/                       kernels and data
cpu_alone/                        system 1: CPU alone
soc/                              system 2: CPU + FPGA
  estimation_method_dram_case.md    the method
  fpga_designs/                     design-space search and selected designs per benchmark
  cpu_reads_result/                 CPU reading the result from DRAM
  worked_example.md                 one design, every step and command
  hls_sources/                      HLS wrapper + test bench per benchmark
  sustainability/                   carbon footprint + implementation/power (being regenerated with one SAIF)
  why_stencil3d_and_fft_are_not_faster.md
```
