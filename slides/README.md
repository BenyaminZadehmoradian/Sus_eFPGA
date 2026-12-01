# Slides

One slide per folder, in presentation order. Each folder has:

- `slide.pptx`: the slide (one page, same template)
- `slide.png`: a picture of it (LibreOffice render, 110 dpi; fonts can differ slightly from PowerPoint)

| # | folder | title |
|---|---|---|
| 1 | `01_title` | Sustainability Comparison of CPU, CPU + eFPGA |
| 2 | `02_contents` | Table of contents in two columns: 01 Introduction, 02 Related Works, 03 Methodology, 04 Results (no slide ranges) |
| 3 | `03_sec_introduction` | Divider: 01 Introduction |
| 4 | `04_background_carbon` | Background: Carbon Footprint (embodied + operational) |
| 5 | `05_background_ncf` | Background: the NCF metric (fixed work / fixed time) |
| 6 | `06_project` | Project: CPU vs CPU + eFPGA, single / growing set / several at once |
| 7 | `07_sec_related_works` | Divider: 02 Related Works |
| 8 | `08_sec_methodology` | Divider: 03 Methodology |
| 9 | `09_soc_model` | SoC model (sources 1-5, computed in green, not computed in red) |
| 10 | `10_latency_model` | Latency model: config -> coherency path -> FPGA cycles (R-U + W-full-U-dw, 6 + 6 cycles) |
| 11 | `11_top_module` | Top module: gemm_top read all -> compute -> write all, 16 outstanding, 32-bit addresses |
| 12 | `12_top_code` | Top code: skeleton of the accelerator top + why each interface number |
| 13 | `13_pragmas` | Pragmas: the HLS pragmas of the design space exploration, by group |
| 14 | `14_benchmark_changes` | Benchmarks: what we changed in MachSuite (none / number type only / knn) |
| 15 | `15_output_check` | Output check: 5 checks against the golden output, extra data sets, broken designs |
| 16 | `16_fpga_area` | FPGA Area: A_FPGA = 5.99 × 9.68 = 57.98 mm² from AMD UG475 Figure 4-26 (screenshot) |
| 17 | `17_soc_accounting` | SoC A and SoC B (what each side counts, aes V3301 example) |
| 18 | `18_comparing_scenario` | Comparing Scenario (aes V3301, CPU alone vs SoC, energy A and B) |
| 19 | `19_dse_rules` | Choosing a Design (our rule) |
| 20 | `20_benchmarks` | Benchmarks (faster than the CPU or not, designs tried) |
| 21 | `21_sec_results` | Divider: 04 Results |
| 22 | `22_one_benchmark` | One Benchmark Scenario (NCF of the best design, α 0.2 / 0.5 / 0.8) |
| 23 | `23_one_benchmark_smax` | One Benchmark: Largest eFPGA (α vs s_max, embodied part only) |
| 24 | `24_critical_power` | Critical Energy Ratio (largest E_SoC / E_CPU vs α, + band of our designs) |
| 25 | `25_intermittent_formulas` | Intermittent Scenario: formulas (NCF < 1 -> f > f_c) |
| 26 | `26_intermittent` | Intermittent Scenario (f_c) |
| 27 | `27_coresident_formulas` | Co-Resident Scenario: formulas |
| 28 | `28_coresident` | Co-Resident Scenario (own best design vs designs chosen together) |
| 29 | `29_coresident_ncf` | Co-Resident: NCF per Set Size |
| 30 | `30_coresident_smax` | Co-Resident: Largest eFPGA (smallest s_set per k, exact search) |
| 31 | `31_coresident_ratio` | Co-Resident: Run Ratio (aes V3809 + gemm_blocked V2002, A and B) |
| 32 | `32_reprogram_formulas` | Reprogramming Scenario: formulas |
| 33 | `33_reprogramming` | Reprogramming Scenario (own best design vs designs chosen together) |
| 34 | `34_reprogram_ncf` | Reprogramming: NCF per Set Size |
| 35 | `35_reprogram_smax` | Reprogramming: Largest eFPGA (smallest s_set per k) |
| 36 | `36_reprogram_ratio` | Reprogramming: Run Ratio (aes V3301 + gemm_blocked V3201, A and B) |
| 37 | `37_git_repository` | GIT Repository (link + proposed folder structure, incl. 6_paper) |

Data (2026-12-01, rebuilt, 199 designs): the current tables of this repository (worst case R-U__W-full-U-dw, CPU control path
counted). Slides 18, 22, 26, 28, 29, 31, 33, 34 and 36 show the two ways to count the SoC energy side by side
(`../soc/sustainability/accounting_modes.md`): DRAM dynamic and static counted on both sides; **A** adds the CPU's static
power (without DRAM) while the FPGA runs, **B** does not (CPU power-gated). Slide 17 explains A and B. Slides 23, 30 and 35 use
the embodied part only, the same for A and B. Slide 20 lists the design with the lowest NCF (same in A and B) of each benchmark.
Slides 31 and 36 use the k = 2 pair with the smallest FPGA of each scenario (same pair in A and B). Slides 4-6 come
from the owner's earlier deck (`scripts/background_src.pptx`) with every number updated to this repository.

Scripts (`scripts/`, run from the repository root): `make_slides_bg.py` (slides 4-6), `make_slide_git.py` (slide 37), `make_slide_contents.py` (slide 2), `make_slide_pragmas.py` (slide 13), `make_slide_bench_changes.py` (slide 14), `make_slide_output_check.py` (slide 15), `make_slide_top_code.py` (slide 12), `make_slide_latency.py` (slide 10), `make_slide_top.py` (slide 11), `make_slide_area.py` (slide 16), `make_slide_acct.py` (slide 17),
`make_slide03.py` (slide 18), `make_slide05.py` (slide 20), `make_slide09.py` (slide 24), `make_ab_slides.py` (slides 22, 23,
25-30, 32-35; data helper `ab_data.py`, template frame `frame.pptx`), `make_ratio_slides.py` (slides 31, 36), then
`make_slide_sections.py` (dividers 3, 7, 8, 21; parts in `sections.py`), `section_nav.py` (footer with the current part, after the make scripts), `theme_teal.py` (colour theme: CPU side teal, one green, one red, darker grey text; owner 2026-12-01), `renumber.py` (slide number = folder number) and `merge_slides.py . all_slides.pptx`.
The pictures (`slide.png`) are LibreOffice renders at 110 dpi.

All slides in one deck: `all_slides.pptx` (+ `all_slides.pdf`), merged from the folders in order (one slide per folder).
