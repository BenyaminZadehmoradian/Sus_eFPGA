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
  where_the_time_goes_stencil3d_fft.md
```

## Status (2026-11-09)

| part | status |
|---|---|
| CPU alone, all eight benchmarks | done |
| data interface (one fixed interface for all designs) | done: no crossbar, 16 outstanding reads and writes, 32-bit addresses, port buffers in LUT RAM, conservative mode off (`soc/estimation_method_dram_case.md` §4, §5) |
| FPGA designs, fixed interface + data of `benchmarks/`: gemm, aes, knn | done (`soc/fpga_designs/`) |
| FPGA designs, fixed interface + data of `benchmarks/`: gemm_blocked, stencil2d, stencil3d | 8 of 9, 4 of 7, 4 of 8 selected designs done; the rest **in progress** |
| FPGA designs: stencil3d | now faster than the CPU with the fixed interface (`soc/where_the_time_goes_stencil3d_fft.md`) |
| FPGA designs: fft | done; no design faster than the CPU |
| FPGA designs: viterbi | **in progress**: reference design finished, checks of the other designs being redone (`soc/fpga_designs/README.md`) |
| sustainability | done for every selected design run so far (32 of 40); the 8 still running and viterbi **in progress** (`soc/sustainability/`) |

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
