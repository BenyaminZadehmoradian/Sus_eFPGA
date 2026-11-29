# Accelerator wrapper (data interface + kernel call) and test bench, per benchmark

Byte-identical copies of the eFPGA-CPU project's `benchmarks/<benchmark>/src/` (the wrapper) and
`benchmarks/<benchmark>/tb/` (the C test bench). They are used with the unchanged kernel of `../../benchmarks/<folder>/`
and `../../benchmarks/common/support.c`. The wrapper is the part around the unchanged kernel: its `INTERFACE` pragmas
define the data interface to the processor (two AXI master ports, `gmem_rd` reads and `gmem_wr` writes, and the
AXI-Lite control port); it reads all inputs, calls the kernel and writes all outputs. The rest of the fixed interface is set
outside these files: `-DNUM_OUTSTANDING=16` (16 outstanding reads and writes) and three `config_interface` lines
(32-bit addresses, port buffers in LUT RAM, conservative mode off), see `../method/worked_example.md` step 2. How they are compiled and run: `../method/worked_example.md`. Comments in the files
that point to `docs/report_fa.md` refer to the eFPGA-CPU project's report.

| folder | top function | wrapper | test bench |
|---|---|---|---|
| `gemm/` | `gemm_top` | `src/gemm_top.cpp`, `src/gemm_top.h` | `tb/tb_gemm.cpp` |
| `gemm_blocked/` | `bbgemm_top` | `src/bbgemm_top.cpp`, `src/bbgemm_top.h` | `tb/tb_bbgemm.cpp` |
| `stencil2d/` | `stencil2d_top` | `src/stencil2d_top.cpp`, `src/stencil2d_top.h` | `tb/tb_stencil2d.cpp` |
| `stencil3d/` | `stencil3d_top` | `src/stencil3d_top.cpp`, `src/stencil3d_top.h` | `tb/tb_stencil3d.cpp` |
| `viterbi/` | `viterbi_top` | `src/viterbi_top.cpp`, `src/viterbi_top.h` | `tb/tb_viterbi.cpp` |
| `knn/` | `md_top` | `src/md_top.cpp`, `src/md_top.h` | `tb/tb_md.cpp` |
| `aes/` | `aes_top` | `src/aes_top.cpp`, `src/aes_top.h` | `tb/tb_aes.cpp` |
| `nw/` | `nw_top` | `src/nw_top.cpp`, `src/nw_top.h` | `tb/tb_nw.cpp` |
| `spmv_ellpack/` | `spmv_ellpack_top` | `src/spmv_ellpack_top.cpp`, `src/spmv_ellpack_top.h` | `tb/tb_spmv_ellpack.cpp` |

`stall_R-U__W-full-EM-dw.json` = the memory latencies of the case "everything in DRAM" for the Vitis HLS
co-simulation (`cosim_design -user_stall`): read 6 cycles (`gmem_rd rd`), write 7 cycles (`gmem_wr wr`), every other
channel 0.
