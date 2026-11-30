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
| 7 | `07_intermittent` | Intermittent Scenario (f_c) |
| 8 | `08_coresident` | Co-Resident Scenario (several benchmarks together) |
| 9 | `09_reprogramming` | Reprogramming Scenario |
| 10 | `10_alpha_smax` | Largest eFPGA (α vs s_max, embodied part only) |

Slides 3 and 6-9 use the accounting of 2026-11-30: DRAM not counted on either side, the CPU's static power
(without DRAM) counted on the SoC side while the FPGA runs. The tables in `../soc/sustainability/` do not use it yet.
