# Two ways to count the SoC energy (accounting modes A and B)

These are the only two SoC accountings of this repository (owner 2026-12-06). In both, DRAM dynamic AND static energy is counted on both sides: the CPU alone has its DRAM on for its whole run, and the SoC has the same DRAM on while the FPGA runs. The difference is the CPU while the FPGA runs:

- **A**: the CPU stays on and idle; its static power without DRAM is counted too (`E_cpu_static_fpga_run_uJ`).
- **B**: the CPU is power-gated; only the DRAM's static power is counted (`E_dram_static_fpga_run_uJ`).

Powers: DRAM static 0.5 W (the DRAM model of the CPU-side Sniper run), CPU static without DRAM from the same cold -O3 run (McPAT). NCF_fw = α (1 + A_fpga / A_cpu) + (1 − α) E_soc / E_cpu. Data: `data/single_design_ncf.csv` (191 designs faster than the CPU, columns `E_soc_e2e_A_uJ` / `E_soc_e2e_B_uJ`, `NCF_fw_A` / `NCF_fw_B`) and the exact search over all 511 sets, `multi_workload/data/sets_full_A.csv` / `sets_full_B.csv`. Memory case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), the CPU's control path included.

## Best design of each benchmark (lowest NCF_fw)

| benchmark | A: α=0.2 | A: α=0.5 | A: α=0.8 | B: α=0.2 | B: α=0.5 | B: α=0.8 |
|---|---|---|---|---|---|---|
| aes | 0.5658 (V3301) | 0.9244 (V3301) | 1.2830 (V3301) | 0.4658 (V3301) | 0.8619 (V3301) | 1.2580 (V3301) |
| gemm | 0.6678 (V1018) | 1.1033 (V3001) | 1.4346 (V3001) | 0.5844 (V1018) | 1.0017 (V3001) | 1.3940 (V3001) |
| gemm_blocked | 0.6214 (V255) | 1.0687 (V3201) | 1.3905 (V3201) | 0.5792 (V255) | 0.9700 (V3201) | 1.3511 (V3201) |
| knn | 0.7978 (V0) | 1.4697 (V231) | 2.1411 (V231) | 0.7178 (V0) | 1.4196 (V231) | 2.1210 (V231) |
| nw | 0.8740 (V3726) | 1.4506 (V3726) | 2.0273 (V3102) | 0.7296 (V3726) | 1.3604 (V3102) | 1.9912 (V3102) |
| spmv_ellpack | 0.8649 (V3738) | 1.2545 (V3710) | 1.6168 (V3710) | 0.7284 (V3710) | 1.1521 (V3710) | 1.5758 (V3710) |
| stencil2d | 1.1137 (V295) | 1.6454 (V295) | 2.1770 (V295) | 0.9829 (V295) | 1.5636 (V295) | 2.1443 (V295) |
| stencil3d | 1.1168 (V184) | 1.6780 (V184) | 2.2391 (V184) | 1.0142 (V184) | 1.6138 (V184) | 2.2134 (V184) |
| viterbi | 1.0092 (V1013) | 1.7659 (V1018) | 2.4258 (V1018) | 0.9002 (V1013) | 1.6546 (V1018) | 2.3813 (V1018) |

## Sets of benchmarks (exact search, every design faster than the CPU, 511 sets)

Sustainable = NCF_fw < 1 with the best designs for the set (policy `min_ncf`).

| scenario | mode | sustainable sets α=0.2 / 0.5 / 0.8 | largest sustainable set α=0.2 | α=0.5 |
|---|---|---|---|---|
| coresident | A | 39 / 1 / 0 | 4 (e.g. aes gemm gemm_blocked spmv_ellpack, 0.919805) | 1 (e.g. aes, 0.924385) |
| coresident | B | 74 / 2 / 0 | 4 (e.g. aes gemm gemm_blocked spmv_ellpack, 0.797781) | 1 (e.g. aes, 0.861896) |
| reprogram | A | 426 / 1 / 0 | 9 (e.g. aes gemm gemm_blocked knn nw spmv_ellpack stencil2d stencil3d viterbi, 0.940748) | 1 (e.g. aes, 0.924385) |
| reprogram | B | 507 / 5 / 0 | 9 (e.g. aes gemm gemm_blocked knn nw spmv_ellpack stencil2d stencil3d viterbi, 0.838037) | 3 (e.g. aes gemm gemm_blocked, 0.998262) |

## What each mode adds (best design of mode B at α = 0.5)

| benchmark | design | T_soc (µs) | SoC energy without the two static parts (µJ) | + DRAM static (µJ) | = E_soc B (µJ) | + CPU static (µJ) | = E_soc A (µJ) | E_cpu (µJ) |
|---|---|---|---|---|---|---|---|---|
| aes | V3301 | 2.393000 | 0.1929 | 1.1965 | 1.3894 | 0.8608 | 2.2502 | 6.887600 |
| gemm | V3001 | 672.413000 | 77.5806 | 336.2065 | 413.7871 | 241.8730 | 655.6601 | 1189.573200 |
| gemm_blocked | V3201 | 676.863000 | 74.7638 | 338.4315 | 413.1953 | 243.4737 | 656.6690 | 1233.658300 |
| knn | V231 | 51.633000 | 20.6746 | 25.8165 | 46.4911 | 18.5729 | 65.0639 | 185.555300 |
| nw | V3102 | 131.163000 | 15.2386 | 65.5815 | 80.8201 | 47.1805 | 128.0007 | 261.413000 |
| spmv_ellpack | V3710 | 25.383000 | 7.1893 | 12.6915 | 19.8808 | 9.1305 | 29.0113 | 44.583000 |
| stencil2d | V295 | 62.343000 | 50.5443 | 31.1715 | 81.7158 | 22.4253 | 104.1411 | 137.163600 |
| stencil3d | V184 | 70.203000 | 85.8331 | 35.1015 | 120.9346 | 25.2527 | 146.1873 | 196.816500 |
| viterbi | V1018 | 1854.783000 | 402.6010 | 927.3915 | 1329.9925 | 667.1821 | 1997.1746 | 2998.677562 |
