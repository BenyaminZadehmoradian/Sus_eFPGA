# Slides

One slide per folder, in presentation order. Each folder has:

- `slide.pptx`: the slide (one page, same template)
- `slide.png`: a picture of it (LibreOffice render, 110 dpi; fonts can differ slightly from PowerPoint)

| # | folder | title |
|---|---|---|
| 1 | `01_title` | Sustainability Comparison of CPU, CPU + eFPGA |
| 2 | `02_soc_model` | SoC model |
| 3 | `03_comparing_scenario` | Comparing Scenario (aes V3301, CPU alone vs SoC, energy A and B) |
| 4 | `04_dse_rules` | Choosing a Design (our rule) |
| 5 | `05_benchmarks` | Benchmarks (faster than the CPU or not) |
| 6 | `06_one_benchmark` | One Benchmark Scenario (NCF of the best design, α 0.2 / 0.5 / 0.8) |
| 7 | `07_one_benchmark_smax` | One Benchmark: Largest eFPGA (α vs s_max, embodied part only) |
| 8 | `08_critical_power` | Critical Consumption (P_c vs α for A_n 0.01 to 2, as Figure 2 of the ICCAD paper) |
| 9 | `09_intermittent` | Intermittent Scenario (f_c) |
| 10 | `10_coresident` | Co-Resident Scenario (own best design vs designs chosen together) |
| 11 | `11_coresident_ncf` | Co-Resident: NCF per Set Size (as slide 6, one bar group per k, A and B) |
| 12 | `12_coresident_smax` | Co-Resident: Largest eFPGA (smallest s_set per k vs the limit) |
| 13 | `13_coresident_ratio` | Co-Resident: Run Ratio (aes V3809 + gemm_blocked V2002, A and B) |
| 14 | `14_reprogramming` | Reprogramming Scenario (own best design vs designs chosen together) |
| 15 | `15_reprogram_ncf` | Reprogramming: NCF per Set Size (as slide 6, one bar group per k, A and B) |
| 16 | `16_reprogram_smax` | Reprogramming: Largest eFPGA (smallest s_set per k vs the limit) |
| 17 | `17_reprogram_ratio` | Reprogramming: Run Ratio (aes V3301 + gemm_blocked V3201, A and B) |

Data (2026-12-01, rebuilt, 199 designs): the current tables of this repository (worst case R-U__W-full-U-dw, CPU control path
counted). Slides 3, 6, 9, 10, 11, 13, 14, 15 and 17 show the two ways to count the SoC energy side by side
(`../soc/sustainability/accounting_modes.md`): DRAM dynamic and static counted on both sides; **A** adds the CPU's static
power (without DRAM) while the FPGA runs, **B** does not (CPU power-gated). Slides 7, 12 and 16 use the embodied part only,
the same for A and B. Slide 5 lists the design with the lowest NCF (same in A and B) of each benchmark.
Slides 13 and 17 use the k = 2 pair with the smallest FPGA of each scenario (same pair in A and B).

Scripts (`scripts/`, run from the repository root): `make_slide03.py`, `make_slide05.py`, `make_ab_slides.py`
(slides 6, 7, 9, 10, 11, 12, 14, 15, 16; data helper `ab_data.py`, template frame `frame.pptx`), `make_ratio_slides.py` (slides 13, 17), `merge_slides.py . all_slides.pptx`.
The pictures (`slide.png`) are LibreOffice renders at 110 dpi.

All slides in one deck: `all_slides.pptx` (+ `all_slides.pdf`), merged from the folders in order (one slide per folder).
