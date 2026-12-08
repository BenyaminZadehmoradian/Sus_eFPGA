# Sus_eFPGA

Research results of the eFPGA-CPU project: the same integer benchmarks run on two systems, compared in time, power and
energy, in ONE memory case only, "everything in DRAM": at the start the inputs are only in DRAM (no copy in any cache),
and on the SoC the FPGA writes the result straight to DRAM (`simulation/4_soc/estimation_method_dram_case.md`). Every number
in this repository is for this memory case ("scenario" in this repository means only a way the FPGA is used: one
benchmark, intermittent, reprogrammed, co-resident). The two systems:

1. **CPU alone:** an Arm Cortex-A510-class CPU at 2 GHz (28 nm, 1.0 V), simulated with Sniper [1] + McPAT [2].
2. **SoC:** the same CPU with an FPGA accelerator (AMD Kintex-7 xc7k70tfbg676-1, 100 MHz) on the processor's coherent port.

## Folders

```
Sus_eFPGA/
  README.md          this page
  simulation/        every run and every result: benchmarks, CPU alone, FPGA, SoC, sustainability
  paper/             the paper: text, references, figures and charts (made from simulation/)
  slides/            the presentation (PDF)
```

`simulation/` is numbered in the order of the work (details and a "where do I find ..." table in
`simulation/README.md`):

```
simulation/
  1_benchmarks/        the kernels, their input data and expected output (the same on both systems)
  2_cpu_alone/         system 1: the CPU alone (data/, scripts/)
  3_fpga/              the FPGA accelerator: interface/, design_space/, implementation/
  4_soc/               system 2: CPU + FPGA; how its numbers are estimated, CPU reads the result
  5_sustainability/    normalised carbon footprint (NCF): one design, and several benchmarks on one FPGA
```

## Status (2026-12-05)

Benchmarks (all faster on the SoC than on the CPU alone): gemm, gemm_blocked, stencil2d, stencil3d, viterbi, knn, aes,
nw and spmv_ellpack.

| part | status |
|---|---|
| CPU alone, every benchmark of `simulation/1_benchmarks/` | done |
| Vivado synthesis and implementation settings | fixed and default for every design in this repository: `synth_design -mode out_of_context`, `opt_design`, `place_design`, `route_design` with no directive or option (`simulation/3_fpga/design_space/README.md`) |
| data interface (one fixed interface for all designs) | done: no crossbar, 16 outstanding reads and writes, 32-bit addresses, port buffers in LUT RAM, conservative mode off (`simulation/4_soc/estimation_method_dram_case.md` §4, §5) |
| FPGA designs, fixed interface + data of `simulation/1_benchmarks/`: gemm, gemm_blocked, stencil2d, stencil3d, aes, knn | done, all 39 selected designs (`simulation/3_fpga/design_space/`) |
| FPGA designs: stencil3d | now faster than the CPU with the fixed interface (`simulation/3_fpga/design_space/where_the_time_goes_stencil3d.md`) |
| FPGA designs: viterbi | done: 4 designs chosen by hand (the search table has no eligible design, `simulation/3_fpga/design_space/README.md`), all faster than the CPU |
| FPGA designs: nw, spmv_ellpack | done, all 8 selected designs, plus the later round `extra_int32_k82` (`simulation/3_fpga/design_space/README.md`) |
| implemented designs | 330 runs in `simulation/3_fpga/implementation/data/implementation_results.csv`: 227 met 100 MHz and have power, 191 of them faster than the CPU alone; every design re-run with the generic wrapper names; knn = the fixed-point version |
| sustainability | done for every implemented design of the nine benchmarks (`simulation/5_sustainability/`) |

## Short and detailed tables

Every wide table has two files with the same rows: `<name>_detail.csv` has every column (the scripts read and write it), and
`<name>.csv` keeps only the columns behind the numbers of the paper and the slides, copied from the `_detail.csv` by
`tools/short_csv.py` (`python3 tools/short_csv.py --check` confirms they match). The search tables of each benchmark follow the
same rule: `simulation/3_fpga/design_space/data/dse/<benchmark>/overview.csv` (short) and `overview_detail.csv` (every column).

## Benchmarks tested but not included

These MachSuite kernels were also tested in the same way (integer version, the same data on both sides, design-space
search on xc7k70tfbg676-1), but no FPGA design was faster than the CPU alone, so they are not in this repository:
fft/strided, sort/radix, sort/merge, kmp, bfs/bulk, bfs/queue, spmv/crs and md/grid.

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
