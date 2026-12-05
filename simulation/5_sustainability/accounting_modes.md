# Two ways to count the SoC energy (accounting modes A and B)

Both modes: DRAM dynamic AND static counted (DRAM static also while the FPGA runs). A = the CPU's static power without DRAM is also counted while the FPGA runs; B = it is not. Data: data/single_design_ncf.csv of this folder (162 designs, memory case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), the CPU's control path included: the SoC time runs from the CPU's first command to the moment the CPU knows the result is ready). The same numbers for every design are the columns E_soc_e2e_A_uJ / E_soc_e2e_B_uJ and NCF_fw_A / NCF_fw_B of single_design_ncf.csv.

Powers: DRAM static 0.5 W (the DRAM model of the CPU-side Sniper run), CPU static without DRAM from the same cold -O3 run (McPAT). NCF_fw = α (1 + A_fpga / A_cpu) + (1 − α) E_soc / E_cpu. Sets use each benchmark's own best design (lowest NCF_fw at α = 0.5 among the designs faster than the CPU), one shared interface in the co-resident case. "published E_soc" below = E_soc_e2e_total_uJ (neither static counted during the FPGA run).

## Best design of each benchmark (lowest NCF_fw)

| benchmark | A: a=0.2 | A: a=0.5 | A: a=0.8 | B: a=0.2 | B: a=0.5 | B: a=0.8 |
|---|---|---|---|---|---|---|
| aes | 0.5656 (V3301) | 0.9240 (V3301) | 1.2824 (V3301) | 0.4656 (V3301) | 0.8615 (V3301) | 1.2574 (V3301) |
| gemm | 0.6679 (V1018) | 1.1033 (V3001) | 1.4346 (V3001) | 0.5845 (V1018) | 1.0016 (V3001) | 1.3939 (V3001) |
| gemm_blocked | 0.6212 (V255) | 1.0686 (V3201) | 1.3905 (V3201) | 0.5791 (V255) | 0.9699 (V3201) | 1.3510 (V3201) |
| knn | 0.8133 (V266) | 1.1480 (V266) | 1.4827 (V266) | 0.6543 (V266) | 1.0486 (V266) | 1.4430 (V266) |
| nw | 0.8739 (V3703) | 1.4506 (V3703) | 2.0272 (V3703) | 0.7295 (V3703) | 1.3603 (V3703) | 1.9911 (V3703) |
| spmv_ellpack | 0.8647 (V3738) | 1.2708 (V3001) | 1.6429 (V3001) | 0.7328 (V3738) | 1.1685 (V3001) | 1.6020 (V3001) |
| stencil2d | 1.1153 (V295) | 1.6464 (V295) | 2.1774 (V295) | 0.9845 (V295) | 1.5646 (V295) | 2.1447 (V295) |
| stencil3d | 1.1177 (V184) | 1.6785 (V184) | 2.2393 (V184) | 1.0151 (V184) | 1.6144 (V184) | 2.2136 (V184) |
| viterbi | 1.0098 (V1013) | 1.7659 (V1018) | 2.4258 (V1018) | 0.9008 (V1013) | 1.6547 (V1018) | 2.3813 (V1018) |

## Most benchmarks kept with NCF < 1 (sets of each benchmark's own best design)

| scenario | A: a=0.2 | A: a=0.5 | A: a=0.8 | B: a=0.2 | B: a=0.5 | B: a=0.8 |
|---|---|---|---|---|---|---|
| coresident | 3 (aes gemm knn) | 1 (aes) | 0 | 4 (aes gemm knn spmv_ellpack) | 1 (aes) | 0 |
| reprogram | 9 (aes gemm gemm_blocked knn nw spmv_ellpack stencil2d stencil3d viterbi) | 1 (aes) | 0 | 9 (aes gemm gemm_blocked knn nw spmv_ellpack stencil2d stencil3d viterbi) | 3 (aes gemm gemm_blocked) | 0 |

## Energy added to the published SoC energy (best design at a=0.5, mode A)

| benchmark | design | T_soc (us) | published E_soc (uJ) | + DRAM static (uJ) | + CPU static (uJ) | E_cpu (uJ) |
|---|---|---|---|---|---|---|
| aes | V3301 | 2.393 | 0.1927 | 1.1965 | 0.8608 | 6.8876 |
| gemm | V3001 | 672.413 | 77.5006 | 336.2065 | 241.8730 | 1189.5732 |
| gemm_blocked | V3201 | 676.863 | 74.4045 | 338.4315 | 243.4737 | 1233.6583 |
| knn | V266 | 50.813 | 10.5890 | 25.4065 | 18.2779 | 91.9594 |
| nw | V3703 | 131.163 | 15.1808 | 65.5815 | 47.1805 | 261.4130 |
| spmv_ellpack | V3001 | 25.373 | 7.1973 | 12.6865 | 9.1269 | 44.5830 |
| stencil2d | V295 | 62.343 | 50.8175 | 31.1715 | 22.4253 | 137.1636 |
| stencil3d | V184 | 70.203 | 86.0479 | 35.1015 | 25.2527 | 196.8165 |
| viterbi | V1018 | 1854.783 | 403.0795 | 927.3915 | 667.1821 | 2998.6776 |
