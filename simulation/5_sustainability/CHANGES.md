# Changes of the sustainability tables (newest first)

Every update of `data/` and `../3_fpga/implementation/data/`, with what changed and by how much.
Moved here from `README.md` on 2026-12-05 so that the README starts with the content.

> **2026-12-08 20:29: f_c on the time basis removed** (owner): columns `fc_ideal_ft_A` / `fc_ideal_ft_B` of
> `data/single_design_ncf.csv`, `P_n` / `fc_power_ideal` of `multi_workload/data/intermittent_fc_A/B.csv` and `power_ideal_min` /
> `power_never` of `intermittent_fc_summary_A/B.csv` (made by `efpga-cpu flow/analysis/sus_acct_columns.py` and
> `multi_workload/scripts/make_multi_workload.py`, both changed). f_c is now only the share of the runs (ideal and leaky). Every
> other cell of these five tables is unchanged (checked cell by cell); `NCF_ft_A/B` (fixed-time NCF, not intermittent) stays.

> **2026-12-08 (evening, last): `multi_workload/03_intermittent.md` removed** (owner). Its model (ideal and leaky f_c, energy
> basis = share of the runs) and worked example aes V3301 are slide backup B34; the smallest / largest f_c per benchmark, the
> designs that can pay off at each α and the benchmarks whose smallest-f_c design is not the smallest-NCF design are B35; every
> number tied to `multi_workload/data/intermittent_fc_A/B.csv` and `intermittent_fc_summary_A/B.csv` in `slides/slide_numbers.csv`.
> The time basis (share of the time, power ratio P_n) is not on the slides (owner: not wanted). The file's own numbers were old
> (2026-12-07): 279 faster designs, 199 (B) / 160 (A) can pay off at α = 0.2, gemm_blocked smallest f_c (A) 32.2 %; now 295,
> 208 / 169 and 30.0 %.

> **2026-12-08 (evening, later): `multi_workload/02_reprogram.md` removed** (owner) with its figure
> `multi_workload/figures/reprogram/embodied_limit.png` (the same chart is slide 64) and `multi_workload/scripts/make_figures.py`,
> which drew nothing else any more. The reprogrammed model is in `README.md` ("Several benchmarks on one FPGA"); its worked
> example (aes V3301 + gemm V1018 + spmv_ellpack V4414) is slide backup B31, the 9-benchmark set one by one against chosen
> together is B32, the gap over all 511 sets and the assumptions are B33, every number tied to `multi_workload/data/sets_full_A/B.csv`
> in `slides/slide_numbers.csv`. The file's own numbers were old: 9-benchmark set one by one NCF 0.8766 (B), now 0.8705 with
> gemm_blocked V5401; gap at α = 0.2 median / largest 2.64 / 9.51 % (B), 0.58 / 2.99 % (A), now 2.50 / 6.01 % and 1.83 / 7.56 %.

> **2026-12-08 (evening): `multi_workload/01_coresident.md` removed** (owner) with its figure
> `multi_workload/figures/coresident/embodied_limit.png` (the same chart is slide 75). The co-resident model is in
> `README.md` ("Several benchmarks on one FPGA"); its worked example aes V4409 + nw V4401 against the single bests V3301 +
> V4600 is slide backup B29, the size ceiling with the energy term and the model's assumptions (idle designs only leak,
> clock gated, not measured; the shared interface's multiplexer and arbiter not counted) are backup B30. Every number on
> both is tied to `multi_workload/data/sets_full_A/B.csv` in `slides/slide_numbers.csv`. The file's own counts were old
> (co-resident sustainable sets at α = 0.2: 76 / 39, now 81 (B) / 50 (A)); `multi_workload/README.md` summary updated.

> **2026-12-08 (afternoon): `accounting_modes.md` removed** (owner) with its script `multi_workload/scripts/make_accounting_modes.py`.
> Everything it held is elsewhere: the definition of modes A and B in `README.md` ("The model"), every number in
> `data/single_design_ncf.csv` and `multi_workload/data/sets_full_A/B.csv`, and in the slides (result slides 45-47, 72-75
> updated, backup B27 and B28 added; `slides/slide_numbers.csv` ties every slide number to its CSV).

> **2026-12-08 (afternoon, later): formula pictures removed** (owner): `multi_workload/figures/formulas/` (29 png) and
> `scripts/make_formula_images.py` are gone; every formula is now written in the text itself as GitHub math (```math blocks),
> same formulas, nothing else changed.

> **2026-12-08 (afternoon): 19 multi-workload figures removed** (owner): in `multi_workload/figures/` the files
> coresident/{policy_gap_all_sets, subset_spread, ways_compare, ncf_vs_k}_{A,B}.png, coresident/example_aes_nw.png,
> reprogram/ncf_vs_k_{A,B}.png and intermittent/{energy_vs_power_basis, fc_by_rule, fc_models, fc_range}_{A,B}.png. The texts no
> longer show them and the scripts no longer write them; the numbers stay in `multi_workload/data/`.

> **2026-12-08 (later): NCF figures per benchmark removed** (owner): `figures/ncf_for_<benchmark>_A.png` / `_B.png`
> (16 files) are no longer in the repository; the numbers are in `data/single_design_ncf.csv`.

> **2026-12-08: 22 more designs (344 with power, 295 faster than the CPU; 467 implementation rows).** Same flow as before.
> Round k117b: the fastest designs of the search (rejected in the search only by the copy-loop check; output correct):
> gemm V1701 V1702 V4202, gemm_blocked V1700 V1701, viterbi V145 V230 (end to end 4 to 10 times faster than the CPU, but
> 77 to 93 % of the FPGA, so a high NCF), plus four that are **invalid**: viterbi V233 / V299 (Vivado needs more than 100 %
> of the LUT-as-memory resource) and stencil2d V1500 / V233 (routing did not finish); they have no power number. Round k130:
> the designs of the new search rounds k127 / k129 that no earlier design beats in both size and speed: gemm_blocked V5400
> V5401 V5402 V5403 V5607 V5611 V5616, gemm V5601 V5602 (all passed), nw V5671 V5689 (100 MHz not met, WNS about -6 ns).
> Old rows are unchanged. At alpha 0.5 no best design changes; at alpha 0.2 the best gemm_blocked design is now V5401
> (NCF_fw_B 0.512, was V1004 0.557, -8.0 %; mode A 0.574, was V255 0.621). The exact set search was run again
> (`multi_workload/data/`): the lowest-NCF assignment changes in 382 / 274 / 277 of the 1022 sets at alpha 0.2 / 0.5 / 0.8
> (mode B; A: 483 / 287 / 277), almost all through the new gemm_blocked designs and, in some reprogrammed sets with gemm,
> gemm V5601; largest drop of the optimum NCF_fw: B -10.9 / -5.9 / -1.7 %, A -12.4 / -6.8 / -2.8 %.

> **2026-12-07 (later): CPU energy of nw and spmv_ellpack.** The rebuild of the morning took the CPU energy of these two
> benchmarks (they have no coverage-set CPU run) from the older result folder, before the correction of the CPU dynamic
> energy. Now corrected everywhere: CPU alone end to end nw 261.413 -> 261.335 µJ, spmv_ellpack 44.583 -> 44.516 µJ, and
> the CPU reading the result from DRAM (SoC side) nw 0.7316 -> 0.7412 µJ. The CPU tables of `../2_cpu_alone/data/` and
> `../4_soc/data/cpu_reads_result*.csv` now hold the corrected CPU energies of every benchmark (they still had the old
> ones). NCF of the nw and spmv_ellpack designs changes by at most 0.08 %; no count, best design or optimum set changes
> (sets recomputed, `multi_workload/data/`).

> **2026-12-07: 115 more designs (328 with power, 279 faster than the CPU; 445 implementation rows).** Every design
> implemented since 2026-12-05 with the same flow (fixed interface, generic names, memory case R-U__W-full-U-dw, CPU
> control path, default Vivado settings): rounds k109b, k111, k112b, k113b, k114b (neighbours and combinations of the best
> designs, storage-port and clock-uncertainty variants) and k123 (picks of the variant selection strategy). 101 passed every
> step, 14 missed 100 MHz or did not fit. The same rebuild also applies the corrected CPU dynamic energy (McPAT's own energy,
> not power x core time; eFPGA-CPU report 14.6): old rows change by at most 0.07 % in NCF. New lowest NCF_fw per benchmark
> (B, α = 0.5): nw V4602 1.288 (was V3102 1.360), stencil3d V4470 1.592 (V184 1.614), spmv_ellpack V4414 1.147 (V3710
> 1.152), viterbi V4470 1.648 (V1018 1.655), gemm_blocked V4472 0.969 (V3201 0.970); B, α = 0.2: gemm_blocked V1004 0.557
> (V255 0.579), nw V4600 0.713 (V3726 0.730), viterbi V1015 0.891 (V1013 0.900). The number of benchmarks below 1 is
> unchanged in every mode and α (B: 8 / 2 / 0, A: 6 / 1 / 0 at α = 0.2 / 0.5 / 0.8). Designs with NCF_fw < 1 among the
> 279 faster than the CPU: α = 0.2 B 199 / A 160, α = 0.5 B 28 / A 17, α = 0.8 none. Sets (exact search, every design):
> the largest set below 1 is unchanged everywhere (reprogram α = 0.2 all 9: B 0.833 (was 0.838) / A 0.936 (0.941);
> co-resident α = 0.2 4 benchmarks: B 0.797 (0.798) / A 0.892 (0.920)); the largest change is reprogram k = 5 (−5 % to −6 %).
> The search tables of `../3_fpga/design_space/` do not contain these DSE rounds yet.
> Texts of `multi_workload/` updated to these tables: the worked co-resident pair is now aes V4409 + nw V4401 (the optimum;
> the single bests aes V3301 + nw V4600 are 11.0 % (B) / 10.2 % (A) worse), the reprogram example uses spmv_ellpack V4414;
> one by one vs the optimum (reprogram, B, α = 0.2): median gap 2.64 % (was 0.39 %), largest 9.5 % (3.6 %).

> **2026-12-06: column `fits`.** New column `fits` (`yes` when s_set ≤ 1, the set fits on one XC7K70T) in
> `data/multi_design_ncf_A/B.csv` and `multi_workload/data/sets_full_A/B.csv`. The optimum still counts every assignment:
> a set with s_set > 1 sizes a larger FPGA (43 (A) / 40 (B) co-resident optimum rows). All other values unchanged.
> Idle co-resident designs: leakage counted, no dynamic power (clock gated, stated in `multi_workload/01_coresident.md`).

> **2026-12-06: only the two SoC accounting modes A and B.** The third accounting (no static power of the DRAM or of the
> CPU while the FPGA runs: columns `E_soc_e2e_total_uJ`, `NCF_fw`, `NCF_ft`, `fc_ideal`, `fc_leaky`, `fc_ideal_ft`,
> `intermittent` of `data/single_design_ncf.csv`, file `data/multi_design_ncf.csv`) is removed everywhere. Every SoC
> number now counts the DRAM's static power (0.5 W) while the FPGA runs, as the CPU-alone side does; mode A also counts the
> CPU's static power without DRAM (then in `accounting_modes.md`, removed 2026-12-08; now `README.md`, section "The model"). New columns `NCF_ft_A/B`, `fc_ideal_A/B`, `fc_leaky_A/B`,
> `fc_ideal_ft_A/B`, `intermittent_A/B`; `NCF_fw_A/B` and `E_soc_e2e_A/B_uJ` unchanged (last-digit rounding of 60 energy
> cells, no NCF changed). Figures `figures/ncf_for_<b>_A.png` / `_B.png`, every multi-workload table and figure per mode
> (`multi_workload/`). Designs with NCF_fw < 1 among the 191 faster than the CPU: α = 0.2 B 128 / A 103, α = 0.5 B 12 / A 8,
> α = 0.8 none. Lowest NCF_fw at α = 0.5: aes V3301 B 0.862 / A 0.924, gemm_blocked V3201 B 0.970 / A 1.069; every other
> benchmark is above 1 in both modes.
>
> **2026-12-05 (later): 9 more designs (227 with power, 191 faster than the CPU).** The last rule pick of knn (V267, after
> V128 and V143 were rejected) and the 11 set-front designs that were not HLS twins of an implemented design, same flow
> (fixed interface, generic names, memory case R-U__W-full-U-dw, CPU control path, default Vivado settings): 9 met 100 MHz
> and have power; stencil2d V1004, V2104, V2110 miss 100 MHz (worst slack -0.159, -0.369, -0.017 ns; marked in the
> design-space table). Every earlier row is unchanged (knn V142 `n_rules_O3` 10 -> 12, the rules it took over from V128).
> New lowest NCF_fw of spmv_ellpack among designs faster than the CPU: V3710 1.010 (V3001 1.026). In the exact set search
> 6 to 96 of the 511 sets per scenario and policy are slightly lower (at most 1.7 %); the largest sustainable sets are unchanged.
>
> **2026-12-05: 33 more designs (218 with power, 184 faster than the CPU).** Designs on the resource front of the
> co-resident sets and designs the rules had picked but Vivado had rejected only with the earlier interface were run with the
> same flow (fixed interface, generic names, memory case R-U__W-full-U-dw, CPU control path, default Vivado settings): 33 met
> 100 MHz and have power; 16 were rejected (11 do not fit: LUT as distributed RAM; 5 miss 100 MHz), see
> `../3_fpga/design_space/README.md`. Rows of the earlier designs are unchanged, except that the knn rows now take `T_compute_cycles`
> from the fixed-point search table (they still had the integer version's) and knn V142 is marked selected (it is the next
> design of R07-R08 after V128 was rejected). The best single design of every benchmark is the same. In the exact set search
> the co-resident optimum of 13 to 21 of the 511 sets is slightly lower (at most 4.2 %); the number of sustainable sets and
> the largest sustainable set are unchanged for every α and every accounting; reprogrammed sets are unchanged.
>
> **2026-12-03: every design again with the generic names; knn in fixed point.** Every design with power was implemented
> and simulated again with the wrapper of `../3_fpga/interface/` (the same names in every benchmark), the same flow
> (memory case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), CPU control path, default Vivado settings). Column `source` says which run each row comes
> from; the rows of designs that were rejected before (100 MHz not met, did not fit) are the earlier runs, marked
> "(earlier run, old names)". Against the tables of 2026-12-01: cycles, BRAM and DSP of every design are the same; LUT
> changes by -5.0 % to +1.6 % (161 of 179 designs, placement and routing), the accelerator's dynamic energy by -5.9 % to
> +5.6 % (median per benchmark -0.4 % to +0.3 %), NCF_fw at α = 0.5 by -3.1 % to +1.2 % (median 0.0 %). Three designs
> that met 100 MHz before miss it by a few tens of picoseconds now (gemm_blocked V275 -0.132 ns, stencil3d V291 -0.030 ns,
> nw V3703 -0.259 ns) and have no power number. knn is now the fixed-point kernel (`../1_benchmarks/README.md`): its
> integer version had an all-zero output, so its numbers are not comparable with the earlier ones; 6 of its 7 designs
> run so far are implemented (V243 missed 100 MHz). 185 designs have power, 159 of them are faster than the CPU end to
> end (no design changed from faster to slower or back). Lowest NCF_fw at α = 0.5 among designs faster than the CPU:
> aes V3301 0.775, gemm_blocked V3201 0.833, gemm V3001 0.860, spmv_ellpack V3001 1.026, nw V3726 1.235 (V3703 1.235
> before), knn V231 1.350, stencil2d V295 1.450, viterbi V1018 1.500, stencil3d V3007 1.524. The figures and
> `multi_workload/` are rebuilt with it.
>
> **2026-12-01: 37 more designs (199 in all, 173 faster than the CPU).** The designs of the set-front study (chosen to lower
> the NCF of co-resident sets) were implemented with the same flow as the other 162 (memory case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), CPU
> control path, default Vivado settings, all 37 OK). Rows of the earlier 162 designs are unchanged. The best single design of
> every benchmark is the same; co-resident sets get better (alpha 0.2: 206 sustainable sets instead of 183); reprogrammed sets
> are unchanged. The resource-check columns of ../3_fpga/implementation/data/implementation_results.csv now come from the current runs of every design
> (earlier some rows had hls_BRAM18 = 0 because the older run had no csynth report).
>
> **2026-12-01: interface.** HLS writes the same m_axi + AXI-Lite interface for every design; in the routed design Vivado
> removes the parts the kernel drives with constants, so the routed interface is 1372-1602 LUT / 2252-2672 FF
> (multi_workload/data/interface_measured.csv, now measured for all 199 designs; before, 133 designs used the median). Every
> table counts the interface as Vivado built it. Locking it so that it is the same for every design (keep_hierarchy +
> dont_touch, study k98 of the eFPGA-CPU repository) raises the NCF of the best designs by 0 to 0.75 % (aes about 3 %) and
> changes no benchmark's best design.
>
> **2026-11-30, two changes.** (1) Every design was implemented again with the memory case of this repository (inputs in DRAM,
> the FPGA writes the result straight to DRAM) and with the CPU's control path: the SoC
> time now runs from the CPU's first register write to the moment the CPU knows the result is ready (aes V3301: 2.393 us,
> of which the control path is about 0.7 us). Effect (median per benchmark): aes time +19 % and energy +6 %, spmv_ellpack
> +3 % / +0.3 %, knn +2 % / +0.2 %, the others below 1 % / 0.3 %. 22 designs are no longer faster than the CPU end to end,
> all by a few percent or less, among them spmv_ellpack V3801 (36.952 vs 36.867 us) and stencil2d V3803 (93.212 vs 93.129 us);
> the lowest-NCF design faster than the CPU is now V3001 (spmv_ellpack) and V295 (stencil2d). (2) Two accounting modes,
> side by side, in new columns of data/single_design_ncf.csv and in `accounting_modes.md` (removed 2026-12-08): DRAM dynamic and
> static counted in both (DRAM static 0.5 W also while the FPGA runs); mode A also counts the CPU's static power without
> DRAM while the FPGA runs (CPU on and idle), mode B does not (CPU off). NCF_fw keeps the earlier accounting.
>
> **Status (2026-11-17):** the tables use ONLY runs with the fixed interface
> (`../4_soc/estimation_method_dram_case.md` §4, §5: no crossbar, 16 outstanding reads and writes, 32-bit addresses, port
> buffers in LUT RAM, conservative mode off), FPGA power from ONE activity file (SAIF) for the whole run, from start to
> done, with no delay assumed anywhere (§7, §8), and the plain Vivado commands (no tool directives).
> 2026-11-17 update: 45 more designs (100 in `data/single_design_ncf.csv`, 169 rows in `../3_fpga/implementation/data/implementation_results.csv`), every
> earlier row unchanged: the later design rounds of gemm, gemm_blocked, aes, stencil2d (one-step neighbours, smallest-s
> "floor" designs, aes with its byte copies unrolled) and three more benchmarks that beat the CPU: viterbi, nw and
> spmv_ellpack. Lowest NCF_fw at α = 0.5 among designs faster than the CPU: aes V3300 0.768, gemm_blocked V3201 0.826,
> gemm V3001 0.854, knn V266 0.889, spmv_ellpack V3001 1.004, nw V3102 1.234, stencil2d V3202 1.249, stencil3d V1120
> 1.370, viterbi V1018 1.500. The designs of the later rounds of gemm, gemm_blocked, aes and stencil2d
> are not picks of the selection rules (column `selected_O3` empty). 2026-11-23: nw and spmv_ellpack were added to
> `../3_fpga/design_space/` (search tables + selected designs), so their selected designs that are done (nw V3102, V3113;
> spmv_ellpack V100, V3001) now have `selected_O3` = yes; no number changed. viterbi designs were chosen by hand
> (`../3_fpga/design_space/README.md`).
> 2026-11-25 update: 11 more rows (330 in `data/single_design_ncf.csv` = 110 designs x 3 α, 180 rows in
> `../3_fpga/implementation/data/implementation_results.csv`), every earlier number unchanged: spmv_ellpack V3000, V3002, V3005, V3040 (selected, now
> implemented), gemm_blocked V3022, V3030 and spmv_ellpack V3700, V3701, V3703, V3712 (later rounds), and stencil2d V2111
> (rejected: 100 MHz not met). New lowest NCF_fw for spmv_ellpack: V3700 0.955 (s = LUT 11.40 %, 2 % faster than the CPU
> end to end: 36.13 µs against 36.87 µs). Vivado settings are the default ones for every design; nw V3700 met 100 MHz
> only with the high-effort directives, so it is left out (`../3_fpga/design_space/README.md`). Columns `T_compute_cycles` and
> `n_rules_O3` are now filled for nw, spmv_ellpack and viterbi too (from `../3_fpga/design_space/`).
> 2026-11-25 (later): 42 more designs (142 in `data/single_design_ncf.csv` = 426 rows, 222 rows in `../3_fpga/implementation/data/implementation_results.csv`),
> every earlier number unchanged: every design the selection rules pick over all rounds (`../3_fpga/design_space/README.md`), default
> Vivado settings only. No lower NCF_fw except two ties: stencil2d V3803 1.248 (V3202 1.249) and nw V3703 1.233 (V3102 1.234).
> 2026-11-28 update: 20 more designs (162 in `data/single_design_ncf.csv` = 486 rows, 242 rows in `../3_fpga/implementation/data/implementation_results.csv`),
> every earlier number unchanged (41 empty `T_compute_cycles` cells are now filled from `../3_fpga/design_space/data/`): the picks of
> the newer selection rules, default Vivado settings only. New lowest NCF_fw: aes V3301 0.764 (V3300 0.768; s = LUT 7.66 %,
> 1.825 µs against 5.150 µs for the CPU end to end) and spmv_ellpack V3801 0.942 (V3700 0.955; s = LUT 10.98 %, 36.13 µs
> against 36.87 µs). The sets in `data/multi_design_ncf.csv` change with them, since each benchmark brings its strongest designs.
> Data: gemm, gemm_blocked, aes, knn, stencil2d, stencil3d use the main coverage set on both sides; viterbi uses it on
> both sides too (its CPU run with the coverage set, 2041.465 µs, is the one used here); nw and spmv_ellpack have
> no coverage set: both sides use their full-range data.
> 2026-11-29 update: FPGA power of all 162 designs re-run (the same routed designs; only the power step changed): the net
> names of the activity file (SAIF) are rewritten so they match the routed design (`../4_soc/estimation_method_dram_case.md`
> §8.2). SAIF coverage 73–100 % of the nets (100 % in 89 designs; before 55–90 %). FPGA dynamic energy moves by −2.7 % to
> +2.2 % (SoC energy, median −0.3 %), NCF by at most 0.5 %; the lowest-NCF design of every benchmark and the number of designs
> with NCF < 1 are unchanged. Timing and resources are identical. `data/multi_design_ncf.csv` is now an exact search over every
> design with the corrected model of sets (one interface, one design used at a time), see "Several benchmarks on one FPGA".
> **2026-11-30 update: the NCF is now END TO END.** Energy and time of a run include the CPU reading the result once:
> on the SoC from DRAM (`../4_soc/cpu_reads_result.md`), plus the leakage of the eFPGA (s × chip static power) during that read;
> on the CPU alone from its own cache. Before, both sides counted the kernel only. `data/single_design_ncf.csv` now has
> `E_soc_e2e_total_uJ` / `E_cpu_e2e_total_uJ` (the energies the NCF uses) instead of `E_soc_total_uJ` / `E_cpu_total_uJ`
> (the kernel-only energies stay in `../3_fpga/implementation/data/implementation_results.csv`). viterbi's CPU read from its cache (0.12 µs) is shorter
> than the simulator's 100 ns energy step, so McPAT gives it no energy; it is estimated as the CPU's average total power
> of its kernel run × that time (column `E_cpu_e2e_note` = `M76`, < 0.01 % of its CPU energy). Effect: NCF_fw rises by
> 0–40 % (median 4.4 % at α = 0.2), most for stencil2d and stencil3d (large results, read from DRAM on the SoC but from
> the cache on the CPU); designs with NCF_fw < 1 among those faster than the CPU: 146 → 133 at α = 0.2, 41 → 38 at
> α = 0.5. The lowest-NCF design of every benchmark is unchanged. Lowest NCF_fw at α = 0.5: aes V3301 0.774,
> gemm_blocked V3201 0.833, gemm V3001 0.860, knn V266 0.910, spmv_ellpack V3801 0.964, nw V3703 1.235, stencil2d V3803
> 1.358, viterbi V1018 1.500, stencil3d V1120 1.525. The figures and `multi_workload/` are rebuilt with it.
