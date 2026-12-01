# Slides

One slide per folder, in presentation order. Each folder has:

- `slide.pptx`: the slide (one page, same template)
- `slide.png`: a picture of it (LibreOffice render, 110 dpi; fonts can differ slightly from PowerPoint)

| # | folder | title |
|---|---|---|
| 1 | `01_title` | Sustainability Comparison of CPU, CPU + eFPGA |
| 2 | `02_soc_model` | SoC model |
| 3 | `03_soc_accounting` | SoC A and SoC B (what each side counts, aes V3301 example) |
| 4 | `04_comparing_scenario` | Comparing Scenario (aes V3301, CPU alone vs SoC, energy A and B) |
| 5 | `05_dse_rules` | Choosing a Design (our rule) |
| 6 | `06_benchmarks` | Benchmarks (faster than the CPU or not) |
| 7 | `07_one_benchmark` | One Benchmark Scenario (NCF of the best design, α 0.2 / 0.5 / 0.8) |
| 8 | `08_one_benchmark_smax` | One Benchmark: Largest eFPGA (α vs s_max, embodied part only) |
| 9 | `09_critical_power` | Critical Energy Ratio (largest E_SoC / E_CPU vs α for s·A_FPGA/A_cpu 0.01 to 2, as Figure 2 of the ICCAD paper, + band of our designs) |
| 10 | `10_intermittent_formulas` | Intermittent Scenario: formulas (NCF < 1 -> f > f_c) |
| 11 | `11_intermittent` | Intermittent Scenario (f_c) |
| 12 | `12_coresident_formulas` | Co-Resident Scenario: formulas (s_set, E_run, E_SoC, E_CPU, NCF) |
| 13 | `13_coresident` | Co-Resident Scenario (own best design vs designs chosen together) |
| 14 | `14_coresident_ncf` | Co-Resident: NCF per Set Size (as slide 7, one bar group per k, A and B) |
| 15 | `15_coresident_smax` | Co-Resident: Largest eFPGA (smallest s_set per k vs the limit, exact search) |
| 16 | `16_coresident_ratio` | Co-Resident: Run Ratio (aes V3809 + gemm_blocked V2002, A and B) |
| 17 | `17_reprogram_formulas` | Reprogramming Scenario: formulas (s_set, E_run, E_SoC, E_CPU, NCF) |
| 18 | `18_reprogramming` | Reprogramming Scenario (own best design vs designs chosen together) |
| 19 | `19_reprogram_ncf` | Reprogramming: NCF per Set Size (as slide 7, one bar group per k, A and B) |
| 20 | `20_reprogram_smax` | Reprogramming: Largest eFPGA (smallest s_set per k vs the limit) |
| 21 | `21_reprogram_ratio` | Reprogramming: Run Ratio (aes V3301 + gemm_blocked V3201, A and B) |

Data (2026-12-01, rebuilt, 199 designs): the current tables of this repository (worst case R-U__W-full-U-dw, CPU control path
counted). Slides 4, 7, 11, 13, 14, 16, 18, 19 and 21 show the two ways to count the SoC energy side by side
(`../soc/sustainability/accounting_modes.md`): DRAM dynamic and static counted on both sides; **A** adds the CPU's static
power (without DRAM) while the FPGA runs, **B** does not (CPU power-gated). Slide 3 explains A and B. Slides 8, 15 and 20 use the embodied part only,
the same for A and B. Slide 6 lists the design with the lowest NCF (same in A and B) of each benchmark.
Slides 16 and 21 use the k = 2 pair with the smallest FPGA of each scenario (same pair in A and B).

Scripts (`scripts/`, run from the repository root): `make_slide_acct.py` (slide 3), `make_slide03.py` (slide 4), `make_slide05.py` (slide 6), `make_slide09.py` (slide 9), `make_ab_slides.py`
(slides 7, 8, 10-15, 17-20; data helper `ab_data.py`, template frame `frame.pptx`), `make_ratio_slides.py` (slides 16, 21), `merge_slides.py . all_slides.pptx`.
The pictures (`slide.png`) are LibreOffice renders at 110 dpi.

All slides in one deck: `all_slides.pptx` (+ `all_slides.pdf`), merged from the folders in order (one slide per folder).
