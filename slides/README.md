# Slides

One slide per folder, in presentation order. Each folder has:

- `slide.pptx`: the slide (one page, same template)
- `slide.png`: a picture of it (LibreOffice render, 110 dpi; fonts can differ slightly from PowerPoint)

| # | folder | title |
|---|---|---|
| 1 | `01_title` | Sustainability Comparison of CPU, CPU + eFPGA |
| 2 | `02_soc_model` | SoC model |
| 3 | `03_comparing_scenario` | Comparing Scenario (aes V3301, CPU alone vs SoC) |
| 4 | `04_dse_rules` | Choosing a Design (our rule) |
| 5 | `05_benchmarks` | Benchmarks (faster than the CPU or not) |
| 6 | `06_one_benchmark` | One Benchmark Scenario (NCF of the best design, α 0.2 / 0.5 / 0.8) |
| 7 | `07_one_benchmark_smax` | One Benchmark: Largest eFPGA (α vs s_max, embodied part only) |
| 8 | `08_critical_power` | Critical Consumption (P_c vs α for A_n 0.01 to 2, as Figure 2 of the ICCAD paper) |
| 9 | `09_intermittent` | Intermittent Scenario (f_c) |
| 10 | `10_coresident` | Co-Resident Scenario (own best design vs designs chosen together) |
| 11 | `11_coresident_smax` | Co-Resident: Largest eFPGA (smallest s_set per k vs the limit) |
| 12 | `12_coresident_ratio` | Co-Resident: Run Ratio (4 panels, aes V2115 + gemm_blocked V3201) |
| 13 | `13_reprogramming` | Reprogramming Scenario (own best design vs designs chosen together) |
| 14 | `14_reprogram_smax` | Reprogramming: Largest eFPGA (smallest s_set per k vs the limit) |
| 15 | `15_reprogram_ratio` | Reprogramming: Run Ratio (4 panels, aes V3301 + gemm_blocked V3201) |

Slides 3, 6, 9, 10 and 13 use the accounting of 2026-11-30: DRAM not counted on either side, the CPU's static power
(without DRAM) counted on the SoC side while the FPGA runs. The tables in `../soc/sustainability/` do not use it yet.
Slides 12 and 15 still use the earlier accounting (published Sus tables).

All slides in one deck: `all_slides.pptx` (+ `all_slides.pdf`), merged from the folders in order (one slide per folder).
