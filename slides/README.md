# Slides

One slide per folder, in presentation order. Each folder has:

- `slide.pptx`: the slide (one page, same template)
- `slide.png`: a picture of it (LibreOffice render, 110 dpi; fonts can differ slightly from PowerPoint)

| # | folder | title |
|---|---|---|
| 1 | `01_title` | Sustainability Comparison of CPU, CPU + eFPGA |
| 2 | `02_background_carbon` | Background: Carbon Footprint (embodied + operational) |
| 3 | `03_background_ncf` | Background: the NCF metric (fixed work / fixed time) |
| 4 | `04_project` | Project: CPU vs CPU + eFPGA, single / growing set / several at once |
| 5 | `05_soc_model` | SoC model (sources 1-5, computed in green, not computed in red) |
| 6 | `06_latency_model` | Latency model: config -> coherency path -> FPGA cycles (R-U + W-full-U-dw, 6 + 6 cycles) |
| 7 | `07_top_module` | Top module: gemm_top read all -> compute -> write all, 16 outstanding, 32-bit addresses |
| 8 | `08_top_code` | Top code: skeleton of the accelerator top + why each interface number |
| 9 | `09_pragmas` | Pragmas: the HLS pragmas of the design space exploration, by group |
| 10 | `10_benchmark_changes` | Benchmarks: what we changed in MachSuite (none / number type only / knn) |
| 11 | `11_output_check` | Output check: 5 checks against the golden output, extra data sets, broken designs |
| 12 | `12_fpga_area` | FPGA Area: A_FPGA = 5.99 × 9.68 = 57.98 mm² from AMD UG475 Figure 4-26 (screenshot) |
| 13 | `13_soc_accounting` | SoC A and SoC B (what each side counts, aes V3301 example) |
| 14 | `14_comparing_scenario` | Comparing Scenario (aes V3301, CPU alone vs SoC, energy A and B) |
| 15 | `15_dse_rules` | Choosing a Design (our rule) |
| 16 | `16_benchmarks` | Benchmarks (faster than the CPU or not, designs tried) |
| 17 | `17_one_benchmark` | One Benchmark Scenario (NCF of the best design, α 0.2 / 0.5 / 0.8) |
| 18 | `18_one_benchmark_smax` | One Benchmark: Largest eFPGA (α vs s_max, embodied part only) |
| 19 | `19_critical_power` | Critical Energy Ratio (largest E_SoC / E_CPU vs α, + band of our designs) |
| 20 | `20_intermittent_formulas` | Intermittent Scenario: formulas (NCF < 1 -> f > f_c) |
| 21 | `21_intermittent` | Intermittent Scenario (f_c) |
| 22 | `22_coresident_formulas` | Co-Resident Scenario: formulas |
| 23 | `23_coresident` | Co-Resident Scenario (own best design vs designs chosen together) |
| 24 | `24_coresident_ncf` | Co-Resident: NCF per Set Size |
| 25 | `25_coresident_smax` | Co-Resident: Largest eFPGA (smallest s_set per k, exact search) |
| 26 | `26_coresident_ratio` | Co-Resident: Run Ratio (aes V3809 + gemm_blocked V2002, A and B) |
| 27 | `27_reprogram_formulas` | Reprogramming Scenario: formulas |
| 28 | `28_reprogramming` | Reprogramming Scenario (own best design vs designs chosen together) |
| 29 | `29_reprogram_ncf` | Reprogramming: NCF per Set Size |
| 30 | `30_reprogram_smax` | Reprogramming: Largest eFPGA (smallest s_set per k) |
| 31 | `31_reprogram_ratio` | Reprogramming: Run Ratio (aes V3301 + gemm_blocked V3201, A and B) |
| 32 | `32_git_repository` | GIT Repository (link + proposed folder structure, incl. 6_paper) |

Data (2026-12-01, rebuilt, 199 designs): the current tables of this repository (worst case R-U__W-full-U-dw, CPU control path
counted). Slides 14, 17, 21, 23, 24, 26, 28, 29 and 31 show the two ways to count the SoC energy side by side
(`../soc/sustainability/accounting_modes.md`): DRAM dynamic and static counted on both sides; **A** adds the CPU's static
power (without DRAM) while the FPGA runs, **B** does not (CPU power-gated). Slide 13 explains A and B. Slides 18, 25 and 30 use
the embodied part only, the same for A and B. Slide 16 lists the design with the lowest NCF (same in A and B) of each benchmark.
Slides 26 and 31 use the k = 2 pair with the smallest FPGA of each scenario (same pair in A and B). Slides 2-4 come
from the owner's earlier deck (`scripts/background_src.pptx`) with every number updated to this repository.

Scripts (`scripts/`, run from the repository root): `make_slides_bg.py` (slides 2-4), `make_slide_git.py` (slide 32), `make_slide_pragmas.py` (slide 9), `make_slide_bench_changes.py` (slide 10), `make_slide_output_check.py` (slide 11), `make_slide_top_code.py` (slide 8), `make_slide_latency.py` (slide 6), `make_slide_top.py` (slide 7), `make_slide_area.py` (slide 12), `make_slide_acct.py` (slide 13),
`make_slide03.py` (slide 14), `make_slide05.py` (slide 16), `make_slide09.py` (slide 19), `make_ab_slides.py` (slides 17, 18,
20-25, 27-30; data helper `ab_data.py`, template frame `frame.pptx`), `make_ratio_slides.py` (slides 26, 31), then
`theme_teal.py` (colour theme: CPU side teal, one green, one red, darker grey text; owner 2026-12-01), `renumber.py` (slide number = folder number) and `merge_slides.py . all_slides.pptx`.
The pictures (`slide.png`) are LibreOffice renders at 110 dpi.

All slides in one deck: `all_slides.pptx` (+ `all_slides.pdf`), merged from the folders in order (one slide per folder).
