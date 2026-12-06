# Slides

**Since 2026-12-02 the deck is `all_slides.pptx` (+ `all_slides.pdf`), made from the owner's hand-edited deck:**
`master/owner_2026-12-02.pptx` (the owner's edits) → `python3 scripts/rework_1202.py` → `all_slides.pptx`.
The script adds what the owner asked on 2026-12-02: slide numbers `NN/TT` (TT = 36 main slides, backup `B1`, `B2`),
the part footer centred, builds with the PowerPoint **Morph** transition (each part first large in the middle, then in
its place: project overview, SoC model, design rule, FPGA area, message boxes), the new SoC model (FPGA, processor side,
CPU cluster side by side, DRAM outside in orange), the CPU / SoC path on its own slide with sources [1]-[5], and the
message texts checked against the data (`ab_data.py`). 73 pages = 36 numbered slides + their build steps + backup.
Morph plays in PowerPoint; the PDF shows every build step as a page.

**Data of 2026-12-03 (all designs again with the generic names; knn = fixed-point kernel):** the owner's master is kept;
`python3 scripts/refresh_master_data.py` writes `master/owner_2026-12-02_data_2026-12-03.pptx` = the same deck with every
chart picture made again from the current tables (`make_ab_slides.py`, `make_ratio_slides.py`, `make_slide_acct.py`,
`make_slide09.py`, `formula_rows.py`; same pixel sizes) and the numbers written as text recomputed (benchmark table,
comparing-scenario NCF, set tables, knn benchmark change). `rework_1202.py` now reads that file by default.
Run order after the Sus tables change: the five generators, `refresh_master_data.py`, `rework_1202.py`, then the PDF
(`soffice --headless --convert-to pdf all_slides.pptx`).

**2026-12-05: the owner's improved slides + two new slides.** After `rework_1202.py` run
`python3 scripts/make_slides_1205.py` (new slides 'FPGA power' and 'Reading the CSV files', in the owner's style) and
`python3 scripts/splice_owner_1205.py` (in place on `all_slides.pptx`): the owner's slides of `master/owner_1205/`
(SoC model, latency model on two slides, output check, SoC A and SoC B with a chart, benchmarks chart, the two formula
builds, co-resident table) replace the old pages, scaled from 13.33 to 10 in; their numbers come from the current tables
(benchmark order and speed-ups, co-resident table, chart picture); slide 4 says sustainability has two parts; slide 5 shows
the A / alpha legend on the large scenario pages; every citation is [n] of the References slide ([9] = the CPU configuration
file, new); page numbers recomputed (42 numbered slides, 89 pages). Then the PDF.

**2026-12-06: the owner's improved slides, second set.** After `splice_owner_1205.py` run
`python3 scripts/splice_owner_1206.py` (in place on `all_slides.pptx`): the owner's slides of `master/owner_1206/` replace
Benchmarks (2 slides; the knn panel shows the fixed-point kernel of the tables, not the old integer one), Top code (3),
Pragmas (6), FPGA Area (1), GIT Repository (4; the tree is the real layout: simulation/1_benchmarks .. 5_sustainability,
paper/, slides/; the 'parts of a folder' example is 5_sustainability/) and References (2; + [9] the CPU configuration file,
+ [10] the AMBA AXI specification cited on the Top code slide). Citations as [n]; page numbers recomputed (53 numbered
slides, 99 pages). Then the PDF.

**2026-12-06 11:42: 'Choosing a Design' as one slide.** After `splice_owner_1206.py` run
`python3 scripts/splice_owner_1206b.py`: slide 2 of `master/owner_1206/choosing_design.pptx` (five hexagons + the list,
'Vivado misses 100 MHz -> take the next design') replaces the 11 build pages of the card version; 53 numbered slides,
89 pages. The card rules below stay for the record (the card slides are no longer in the deck).

**2026-12-06 11:55: slides 10, 15, 31 to the backup.** After `splice_owner_1206b.py`:
`python3 scripts/move_backup_1206.py <in.pptx> <out.pptx> 10,15,31` = 'One run of a benchmark: CPU alone vs SoC',
'accel_top read all -> compute -> write all', 'aes, best design V3301 CPU alone vs SoC' become B3, B4, B5 (after B2);
50 numbered slides, 89 pages.

**2026-12-06: template of `Methodology_slides_with_animations.html`.** Last step, after `move_backup_1206.py`:
`python3 scripts/template_1206.py <in.pptx> <out.pptx> <out_for_pdf.pptx>` (stops if the deck already has it).
Old frame removed (left bar, rotated title, logos, section footer, number badge; rules in `scripts/tpl_common.py`); two
blue bands #1E64C8 (120 / 1080 px), white logos `master/owner_1206/tpl_logo_{fac,ug}.png` (from the HTML), paper #F7F9FC;
bottom band = four section dots + 'NN | Section' (colours 01 #2E7D32, 02 #7B3FB5, 03 #E8743B, 04 #C62828) + big page
number 'N / 50'. Content moved into the area between the bands (one transform per numbered slide, scaled with its fonts
only where it does not fit). Dividers rebuilt as in the HTML (big number, title, bar). Animations (PowerPoint, start by
themselves): fade between pages; page number: only the changed digit rolls (Peek Out up / Peek In from below); first page
of a section: dot ignites + two waves, label slides in, later dots pushed right; first page of each numbered slide:
content rises by rows; divider: old label drawn into its dot, dots close up, then the divider rises. Animation-only shapes
are named `!!anim:*`; the PDF is made from `<out_for_pdf.pptx>` (without them). Font: Arial (Fira Sans of the HTML is
not a PowerPoint standard font).

**2026-12-06 12:20: Claude Slides copy (every shape native).** `python3 scripts/to_claude_slides.py <out_for_pdf.pptx of
template_1206.py> <deck folder>/project <img dir> <urls json> <deck of move_backup_1206.py>` writes one
`project/slides/pNN.html` per page: text boxes, rectangles, rounded boxes, ellipses, custom shapes (svg paths), lines and
arrows (svg), tables (one box per cell) and pictures (cropped png, uploaded as assets; sha -> url in the json) at their
places, in the template of the animated HTML (bands, section dots, rolling page number, rise by rows); dividers are
written by hand in the same markup. The deck: Claude Slides artifact "Sustainability Comparison — CPU vs CPU + eFPGA".

**Numbered card slides (design rule, slide 16; output check, the build after slide 17) — fixed rules (owner 2026-12-02):**
- each digit picture sits exactly **2 px (at 1920 px slide width) right of its cut-out** (`DIGIT_PIC_DX` in
  `rework_1202.py`). The shift is applied ONCE, there. Any copy made from `all_slides.pptx` (e.g. the Claude Slides copy)
  already has it and must not add it again; if a copy is made otherwise, digit = cut + 2 px exactly.
- the cut-out under a digit: white 3 px inside the digit's outline; card colour in a bay that opens toward the card;
  white over card pieces cut off from the card body.
- neighbouring cards: **25 px** between a card's right edge and the next digit; rows 20 px further apart (owner 18:16).
- the 3 px band inside a digit's outline is white wherever it meets white (page or cut-off piece), card-coloured
  only between card and card; white continues 10 px left of the card edge where it meets it (no card sliver in Slides).
- the owner's old slide 17 is removed (18:16); the card build is slide 17.

**Formula slides of the Reprogramming and Co-Resident scenarios (owner 2026-12-02 21:26 .. 23:20):** five build steps each
(every formula row large with its name above and one sentence under it, SoC and CPU energy side by side, the whole slide
with larger rows); the rows are LaTeX pictures in `master/formulas/` made by `python3 scripts/formula_rows.py` (needs
pdflatex; s_set orange, E_SoC blue, E_CPU teal, max and s_set framed). Right after each formula slide comes its
'NCF per set size' chart with each bar split into embodied (patterned, lower) and operational (upper), checked against
the published NCF. Run `formula_rows.py` again after the Sus tables change, then `rework_1202.py`.

The folders below are the generated pieces of the deck before 2026-12-02 (charts, tables, formulas); a change to the
deck now goes into the master and `rework_1202.py`, or into a later master the owner edits.

## Older one-slide-per-folder pieces (until 2026-12-01)

One slide per folder, in presentation order (the slide number is the position; a message slide NNm_ follows NN_). Each folder has:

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
| 11 | `11_benchmark_changes` | Benchmarks: what we changed in MachSuite (none / number type only / knn) |
| 12 | `12_top_module` | Top module: gemm_top read all -> compute -> write all, 16 outstanding, 32-bit addresses |
| 13 | `13_top_code` | Top code: skeleton of the accelerator top + why each interface number |
| 14 | `14_pragmas` | Pragmas: the HLS pragmas of the design space exploration, by group |
| 15 | `15_dse_rules` | Choosing a Design (our rule) |
| 16 | `16_output_check` | Output check: 5 checks against the golden output, extra data sets, broken designs |
| 17 | `17_fpga_area` | FPGA Area: A_FPGA = 5.99 × 9.68 = 57.98 mm² from AMD UG475 Figure 4-26 (screenshot) |
| 18 | `18_soc_accounting` | SoC A and SoC B (what each side counts, aes V3301 example) |
| 19 | `19_comparing_scenario` | Comparing Scenario (aes V3301, CPU alone vs SoC, energy A and B) |
| 20 | `20_sec_results` | Divider: 04 Results |
| 21 | `21_benchmarks` | Benchmarks (faster than the CPU or not, designs tried) |
| 22 | `22_one_benchmark` | One Benchmark Scenario (NCF of the best design, α 0.2 / 0.5 / 0.8) |
| 23 | `22m_one_benchmark_msg` | Message: at α 0.2 most benchmarks are sustainable on the SoC, at 0.5 only aes (+ gemm_blocked in B), at 0.8 none |
| 24 | `23_one_benchmark_smax` | One Benchmark: Largest eFPGA (α vs s_max, embodied part only) |
| 25 | `23m_one_benchmark_smax_msg` | Message: only a small eFPGA pays off (7.7–27.4 % of the chip, up to α 0.35–0.66) |
| 26 | `24_critical_power` | Critical Energy Ratio (largest E_SoC / E_CPU vs α, + band of our designs) |
| 27 | `25_intermittent_formulas` | Intermittent Scenario: formulas (NCF < 1 -> f > f_c) |
| 28 | `26_intermittent` | Intermittent Scenario (f_c) |
| 29 | `26m_intermittent_msg` | Message: share of the runs the FPGA must do (α 0.2), only aes / gemm_blocked at α 0.5 |
| 30 | `27_reprogram_formulas` | Reprogramming Scenario: formulas |
| 31 | `28_reprogramming` | Reprogramming Scenario (own best design vs designs chosen together) |
| 32 | `28m_reprogramming_msg` | Message: taking turns, all 9 at α 0.2, 1 (A) / 3 (B) at α 0.5 |
| 33 | `29_reprogram_ncf` | Reprogramming: NCF per Set Size |
| 34 | `30_reprogram_smax` | Reprogramming: Largest eFPGA (smallest s_set per k) |
| 35 | `31_coresident_formulas` | Co-Resident Scenario: formulas |
| 36 | `32_coresident` | Co-Resident Scenario (own best design vs designs chosen together) |
| 37 | `32m_coresident_msg` | Message: one shared eFPGA keeps up to 4 (A) / 5 (B) benchmarks sustainable at α 0.2 |
| 38 | `33_coresident_ncf` | Co-Resident: NCF per Set Size |
| 39 | `34_coresident_smax` | Co-Resident: Largest eFPGA (smallest s_set per k, exact search) |
| 40 | `37_git_repository` | GIT Repository (link + proposed folder structure, incl. 6_paper) |
| 41 | `38_backup` | Divider: Backup (no part; the run-ratio slides follow) |
| 42 | `39_reprogram_ratio` | Reprogramming: Run Ratio (aes V3301 + gemm_blocked V3201, A and B) |
| 43 | `40_coresident_ratio` | Co-Resident: Run Ratio (aes V3809 + gemm_blocked V2002, A and B) |

Data (2026-12-01, rebuilt, 199 designs): the current tables of this repository (case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), CPU control path
counted). Slides 18, 22, 28, 31, 33, 35, 37, 39 and 41 show the two ways to count the SoC energy side by side
(`../soc/sustainability/accounting_modes.md`): DRAM dynamic and static counted on both sides; **A** adds the CPU's static
power (without DRAM) while the FPGA runs, **B** does not (CPU power-gated). Slide 17 explains A and B. Slides 24, 34 and 40 use
the embodied part only, the same for A and B. Slide 20 lists the design with the lowest NCF (same in A and B) of each benchmark.
Slides 35 and 41 use the k = 2 pair with the smallest FPGA of each scenario (same pair in A and B). Slides 4-6 come
from the owner's earlier deck (`scripts/background_src.pptx`) with every number updated to this repository.

Scripts (`scripts/`, run from the repository root): `make_slides_bg.py` (slides 4-6), `make_slide_git.py` (slide 42), `make_slide_contents.py` (slide 2), `make_slide_pragmas.py` (slide 13), `make_slide_bench_changes.py` (slide 14), `make_slide_output_check.py` (slide 15), `make_slide_top_code.py` (slide 12), `make_slide_latency.py` (slide 10), `make_slide_top.py` (slide 11), `make_slide_area.py` (slide 16), `make_slide_acct.py` (slide 17),
`make_slide03.py` (slide 18), `make_slide05.py` (slide 20), `make_slide09.py` (slide 26), `make_ab_slides.py` (slides 22, 24,
27-34, 36-40; data helper `ab_data.py`, template frame `frame.pptx`), `make_ratio_slides.py` (slides 35, 41), then
`make_slide_sections.py` (dividers 3, 7, 8, 20 and the Backup divider 38 after the GIT slide; parts in `sections.py`), `section_nav.py` (footer with the current part, after the make scripts), `project_order.py` (Reprogramming before Co-Resident on the project slide, as in the Results), `font_floor.py` (text under 9 pt larger, run once), `make_message_slides.py` (message slides NNm_*_msg after five result slides), `theme_teal.py` (colour theme: CPU side teal, one green, one red, darker grey text; owner 2026-12-01), `renumber.py` (slide number = position in folder order) and `merge_slides.py . all_slides.pptx`.
The pictures (`slide.png`) are LibreOffice renders at 110 dpi.

All slides in one deck: `all_slides.pptx` (+ `all_slides.pdf`), merged from the folders in order (one slide per folder).
