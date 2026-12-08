# Two ways to count the SoC energy (accounting modes A and B)

These are the only two SoC accountings of this repository (owner 2026-12-06). In both, DRAM dynamic AND static energy is counted on both sides: the CPU alone has its DRAM on for its whole run, and the SoC has the same DRAM on while the FPGA runs. The difference is the CPU while the FPGA runs:

- **A**: the CPU stays on and idle; its static power without DRAM is counted too (`E_cpu_static_fpga_run_uJ`).
- **B**: the CPU is power-gated; only the DRAM's static power is counted (`E_dram_static_fpga_run_uJ`).

Powers: DRAM static 0.5 W (the DRAM model of the CPU-side Sniper run), CPU static without DRAM from the same cold -O3 run (McPAT). NCF_fw = α (1 + A_fpga / A_cpu) + (1 − α) E_soc / E_cpu. Data: `data/single_design_ncf.csv` (295 designs faster than the CPU, columns `E_soc_e2e_A_uJ` / `E_soc_e2e_B_uJ`, `NCF_fw_A` / `NCF_fw_B`) and the exact search over all 511 sets, `multi_workload/data/sets_full_A.csv` / `sets_full_B.csv`. Memory case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), the CPU's control path included.

## Best design of each benchmark (lowest NCF_fw)

| benchmark | A: α=0.2 | A: α=0.5 | A: α=0.8 | B: α=0.2 | B: α=0.5 | B: α=0.8 |
|---|---|---|---|---|---|---|
| aes | 0.5661 (V3301) | 0.9246 (V3301) | 1.2821 (V4472) | 0.4661 (V3301) | 0.8621 (V3301) | 1.2557 (V4472) |
| gemm | 0.6679 (V1018) | 1.1033 (V3001) | 1.4346 (V3001) | 0.5844 (V1018) | 1.0017 (V3001) | 1.3940 (V3001) |
| gemm_blocked | 0.5743 (V5401) | 1.0678 (V4472) | 1.3902 (V4472) | 0.5119 (V5401) | 0.9692 (V4472) | 1.3507 (V4472) |
| knn | 0.7978 (V0) | 1.4696 (V231) | 2.1411 (V231) | 0.7177 (V0) | 1.4196 (V231) | 2.1210 (V231) |
| nw | 0.8644 (V4600) | 1.3836 (V4602) | 1.9016 (V4602) | 0.7130 (V4600) | 1.2884 (V4602) | 1.8635 (V4602) |
| spmv_ellpack | 0.8655 (V3738) | 1.2500 (V4414) | 1.6072 (V4414) | 0.7287 (V4414) | 1.1475 (V4414) | 1.5662 (V4414) |
| stencil2d | 1.1135 (V3010) | 1.6452 (V3010) | 2.1770 (V3010) | 0.9826 (V3010) | 1.5634 (V3010) | 2.1443 (V3010) |
| stencil3d | 1.1168 (V1110) | 1.6646 (V4470) | 2.1884 (V4470) | 1.0141 (V1110) | 1.5922 (V4470) | 2.1594 (V4470) |
| viterbi | 1.0002 (V1015) | 1.7597 (V4470) | 2.4082 (V4470) | 0.8912 (V1015) | 1.6484 (V4470) | 2.3637 (V4470) |

## Sets of benchmarks (exact search, every design faster than the CPU, 511 sets)

Sustainable = NCF_fw < 1 with the best designs for the set (policy `min_ncf`).

| scenario | mode | sustainable sets α=0.2 / 0.5 / 0.8 | largest sustainable set α=0.2 | α=0.5 |
|---|---|---|---|---|
| coresident | A | 50 / 1 / 0 | 4 (e.g. aes gemm gemm_blocked spmv_ellpack, 0.891837) | 1 (e.g. aes, 0.92462) |
| coresident | B | 81 / 2 / 0 | 5 (e.g. aes gemm gemm_blocked nw spmv_ellpack, 0.981342) | 1 (e.g. aes, 0.862097) |
| reprogram | A | 433 / 1 / 0 | 9 (e.g. aes gemm gemm_blocked knn nw spmv_ellpack stencil2d stencil3d viterbi, 0.93589) | 1 (e.g. aes, 0.92462) |
| reprogram | B | 507 / 5 / 0 | 9 (e.g. aes gemm gemm_blocked knn nw spmv_ellpack stencil2d stencil3d viterbi, 0.832055) | 3 (e.g. aes gemm gemm_blocked, 0.997828) |

## What each mode adds (best design of mode B at α = 0.5)

| benchmark | design | T_soc (µs) | SoC energy without the two static parts (µJ) | + DRAM static (µJ) | = E_soc B (µJ) | + CPU static (µJ) | = E_soc A (µJ) | E_cpu (µJ) |
|---|---|---|---|---|---|---|---|---|
| aes | V3301 | 2.393000 | 0.1949 | 1.1965 | 1.3914 | 0.8608 | 2.2522 | 6.883800 |
| gemm | V3001 | 672.413000 | 77.5859 | 336.2065 | 413.7924 | 241.8730 | 655.6654 | 1189.516400 |
| gemm_blocked | V4472 | 676.863000 | 72.6255 | 338.4315 | 411.0570 | 243.4737 | 654.5307 | 1233.609000 |
| knn | V231 | 51.633000 | 20.6704 | 25.8165 | 46.4869 | 18.5729 | 65.0597 | 185.558800 |
| nw | V4602 | 138.363000 | 17.0206 | 69.1815 | 86.2021 | 49.7704 | 135.9725 | 261.335000 |
| spmv_ellpack | V4414 | 25.373000 | 7.3243 | 12.6865 | 20.0108 | 9.1269 | 29.1377 | 44.515900 |
| stencil2d | V3010 | 62.343000 | 50.4430 | 31.1715 | 81.6145 | 22.4253 | 104.0398 | 137.081800 |
| stencil3d | V4470 | 79.233000 | 87.5996 | 39.6165 | 127.2161 | 28.5008 | 155.7169 | 196.718400 |
| viterbi | V4470 | 1854.783000 | 440.9389 | 927.3915 | 1368.3304 | 667.1821 | 2035.5125 | 2998.699163 |
