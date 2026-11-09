# Sus_eFPGA

Research results of the eFPGA-CPU project: the same integer benchmarks run on two systems, compared in time, power and
energy, in the scenario "everything in DRAM" (at the start the inputs are only in DRAM):

1. **CPU alone:** an Arm Cortex-A510-class CPU at 2 GHz (28 nm, 1.0 V), simulated with Sniper [1] + McPAT [2].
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
  accelerator_wrapper/              data interface (HLS wrapper) + test bench per benchmark
  sustainability/                   carbon footprint + implementation/power (one SAIF per run)
  why_stencil3d_and_fft_are_not_faster.md
```

## Status (2026-11-09)

| part | status |
|---|---|
| CPU alone, all eight benchmarks | done |
| FPGA designs: gemm, gemm_blocked, stencil2d, aes | done (`soc/fpga_designs/`) |
| FPGA designs: stencil3d, fft | done; no design faster than the CPU (`soc/why_stencil3d_and_fft_are_not_faster.md`) |
| FPGA designs: knn | search done (`soc/fpga_designs/dse/knn_dse.csv`); selected designs with the main data set **in progress** |
| FPGA designs: viterbi | **in progress**: reference design re-running (`soc/fpga_designs/README.md`) |
| every result on the data of `benchmarks/` | done for CPU alone and for the selected FPGA designs of gemm, gemm_blocked, aes, stencil2d (2); the rest **in progress** |
| stencil2d: designs replacing Vivado-rejected picks | **in progress** |
| data interface (one fixed interface for all designs) | **in progress**: being evaluated |
| sustainability | done for gemm, gemm_blocked, aes, stencil2d (2); knn, stencil2d (7), viterbi **in progress** (`soc/sustainability/`) |

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
