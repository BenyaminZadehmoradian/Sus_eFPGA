# Accelerator wrapper (data interface + kernel call) and test bench, per benchmark

Byte-identical copies of the eFPGA-CPU project's `benchmarks/<benchmark>/study_src/generic_names/` (the wrapper `src/`
and the C test bench `tb/`). Every benchmark uses the SAME names (since 2026-12-03): top function `accel_top`, AXI master
ports `read_port` (reads) and `write_port` (writes), AXI-Lite port `control`, arguments `in1` .. `inN` (inputs, in the
order of the kernel's arguments) and `result` (the output). Only the names differ from the project's own wrappers
(`benchmarks/<benchmark>/src/`); the first two comment lines of each file give the old name of every renamed item. Every
number of this repository comes from runs of these files.

They are used with the unchanged kernel of `../../1_benchmarks/<folder>/` and `../../1_benchmarks/common/support.c`. The
wrapper is the part around the kernel: its `INTERFACE` pragmas define the data interface to the processor; it reads all
inputs, calls the kernel and writes all outputs. The rest of the fixed interface is set outside these files:
`-DNUM_OUTSTANDING=16` (16 outstanding reads and writes) and three `config_interface` lines (32-bit addresses, port
buffers in LUT RAM, conservative mode off), see `../../4_soc/worked_example.md` step 2. How they are compiled and run:
`../../4_soc/worked_example.md`. Comments in the files that point to `docs/report_fa.md` refer to the eFPGA-CPU project's
report.

| folder | top function | wrapper | test bench | arguments (inputs ... -> result) |
|---|---|---|---|---|
| `gemm/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | m1, m2 -> prod |
| `gemm_blocked/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | m1, m2 -> prod |
| `stencil2d/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | orig, filter -> sol |
| `stencil3d/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | C, orig -> sol |
| `viterbi/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | obs, init, transition, emission -> path |
| `knn/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | position x, y, z, NL -> force x, y, z |
| `aes/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | key, text -> ciphertext |
| `nw/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | SEQA, SEQB -> alignedA, alignedB |
| `spmv_ellpack/` | `accel_top` | `src/accel_top.cpp`, `src/accel_top.h` | `tb/tb_accel.cpp` | nzval, cols, vec -> out |

Check without Vitis (g++ with the open-source AMD `ap_int` headers, these files, the kernel and data of
`../../1_benchmarks/<folder>/`): all nine print their PASS line with 0 mismatches (gemm 4096, gemm_blocked 4096, stencil2d
8192, stencil3d 16384, viterbi 140, knn 768, aes 16, nw 512, spmv_ellpack 494); the command is in
`../../4_soc/worked_example.md` (step 1).

`../../4_soc/data/stall_R-U__W-full-U-dw.json` = the memory latencies of the case "everything in DRAM" for the Vitis HLS co-simulation
(`cosim_design -user_stall`): read 6 cycles (`read_port rd`, address to first data), write 6 cycles (`write_port wr`, last
data to the write response: the line is written to DRAM, no cache is involved), every other channel 0.
