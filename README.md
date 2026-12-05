# Sus_eFPGA

Research results of the eFPGA-CPU project: the same integer benchmarks run on two systems, compared in time, power and
energy, in ONE memory case only, "everything in DRAM": at the start the inputs are only in DRAM (no copy in any cache),
and on the SoC the FPGA writes the result straight to DRAM (`soc/method/estimation_method_dram_case.md`). Every number
in this repository is for this memory case ("scenario" in this repository means only a way the FPGA is used: one
benchmark, intermittent, reprogrammed, co-resident). The two systems:

1. **CPU alone:** an Arm Cortex-A510-class CPU at 2 GHz (28 nm, 1.0 V), simulated with Sniper [1] + McPAT [2].
2. **SoC:** the same CPU with an FPGA accelerator (AMD Kintex-7 xc7k70tfbg676-1, 100 MHz) on the processor's coherent port.

## Folders

| folder | content | start with |
|---|---|---|
| `benchmarks/` | the integer kernels that are faster on the SoC than on the CPU alone, their input data and expected output (the same on both systems) | `README.md`, then `input_range_LIM.md` (allowed input range) and `coverage_sets.md` (data sets that cover the range) |
| `cpu_alone/` | system 1: the CPU-alone simulation, time, power and energy per benchmark | `README.md` (results), `worked_example.md` (one run step by step), then `cpu_model_and_technology.md`, `time_power_energy_method.md`, `csv_columns.md` |
| `soc/` | system 2: the SoC; how its numbers are estimated, the FPGA designs, the CPU reading the result | `README.md`, then `method/estimation_method_dram_case.md` and `method/worked_example.md` (one design step by step) |

```
benchmarks/             kernels and data
cpu_alone/              system 1: CPU alone
soc/                    system 2: CPU + FPGA
  method/                 how it is estimated
  accelerator_wrapper/    HLS wrapper + tb
  fpga_designs/           design search + picks
  cpu_reads_result/       CPU reads the result
  sustainability/         carbon footprint
    multi_workload/       several benchmarks
```

## Status (2026-11-25)

Benchmarks (all faster on the SoC than on the CPU alone): gemm, gemm_blocked, stencil2d, stencil3d, viterbi, knn, aes,
nw and spmv_ellpack.

| part | status |
|---|---|
| CPU alone, every benchmark of `benchmarks/` | done |
| Vivado synthesis and implementation settings | fixed and default for every design in this repository: `synth_design -mode out_of_context`, `opt_design`, `place_design`, `route_design` with no directive or option (`soc/fpga_designs/README.md`) |
| data interface (one fixed interface for all designs) | done: no crossbar, 16 outstanding reads and writes, 32-bit addresses, port buffers in LUT RAM, conservative mode off (`soc/method/estimation_method_dram_case.md` §4, §5) |
| FPGA designs, fixed interface + data of `benchmarks/`: gemm, gemm_blocked, stencil2d, stencil3d, aes, knn | done, all 39 selected designs (`soc/fpga_designs/`) |
| FPGA designs: stencil3d | now faster than the CPU with the fixed interface (`soc/fpga_designs/where_the_time_goes_stencil3d.md`) |
| FPGA designs: viterbi | done: 4 designs chosen by hand (the search table has no eligible design, `soc/fpga_designs/README.md`), all faster than the CPU |
| FPGA designs: nw, spmv_ellpack | done, all 8 selected designs, plus the later round `extra_int32_k82` (`soc/fpga_designs/README.md`) |
| sustainability | done for every implemented design of the nine benchmarks (`soc/sustainability/`) |

## Benchmarks tested but not included

These MachSuite kernels were also tested in the same way (integer version, the same data on both sides, design-space
search on xc7k70tfbg676-1), but no FPGA design was faster than the CPU alone, so they are not in this repository:
fft/strided, sort/radix, sort/merge, kmp, bfs/bulk, bfs/queue, spmv/crs and md/grid.

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
