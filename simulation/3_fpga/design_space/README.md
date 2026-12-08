# FPGA side: the accelerator designs of each benchmark

Every benchmark kernel (`../../1_benchmarks/`, unchanged) is turned into a hardware accelerator by AMD Vitis HLS [1]. Many
designs are made of the same kernel, each with a different set of HLS directives (pipelining, unrolling, splitting
arrays into banks, memory type, ...). This search is the design-space exploration (DSE). From it, the designs that
are faster than the CPU are chosen and simulated with the whole path to the processor
(`../../4_soc/estimation_method_dram_case.md`).

- **FPGA:** AMD Kintex-7 **xc7k70tfbg676-1** (28 nm, speed grade -1, package FBG676; die 5.99 x 9.68 mm = 57.98 mm²,
  AMD UG475 v1.20, Figure 4-26 [2]).
- **Tools:** Vitis HLS and Vivado 2025.2.1; accelerator clock 100 MHz.
- **Fixed for every design:** the C code and the data interface, the **fixed interface (2026-11-09)**: two AXI master ports, one only for reading (`read_port`) and one only for writing (`write_port`) of the wrapper `accel_top` (the same names in every benchmark, `../interface/`), 64-byte bursts, 16 outstanding reads and 16 outstanding writes, 32-bit addresses, the ports' data buffers in LUT RAM, conservative mode off, and no AXI crossbar
  (`../../4_soc/estimation_method_dram_case.md` §4, §5). Only the directives of the computation change, so every design moves
  the same data in the same AXI transactions.

## Files

| file | content |
|---|---|
| `data/dse/<benchmark>/` | every design of the search of one benchmark, split into six small files (`overview.csv` first; `dse_csv_columns.md`): its directives, the correctness checks, cycles, HLS resource estimate, and whether it is predicted faster than the CPU and selected. Since 2026-12-06 also every design without an answer: rejected by the checks or by Vivado, not faster than the CPU (`faster_than_cpu` = `no`), and made but not run (`dse_check_verdict` = `NOT_RUN`) |
| `data/selected_variants_detail.csv` | the selected designs of all benchmarks (one row per design): why selected, predicted and simulated time, timing result, resources, directives |
| `dse_csv_columns.md` | what every column of `data/dse/<benchmark>/` means |
| `data/selected_variants.csv` | the same rows, only the 15 columns behind the paper and slide numbers (copied by `tools/short_csv.py`) |
| `how_variants_are_selected.md` | the selection rule step by step, and the columns of `data/selected_variants_detail.csv` |
| `where_the_time_goes_stencil3d.md` | where the time of stencil3d goes (computation or data movement) |

## Benchmarks with no design faster than the CPU (2026-12-06)

`data/dse/sort_radix/`, `sort_merge`, `kmp`, `bfs_bulk`, `bfs_queue`, `spmv_crs`, `md_grid` and `fft_strided`: eight more
MachSuite kernels searched in the same way on xc7k70tfbg676-1 (about 200 designs each; fft_strided 253 in five rounds). None is faster than the CPU alone even
without the path to the processor (`faster_than_cpu` = `no` in every row with a result), so none was implemented and they
have no folder in `../../1_benchmarks/` and no row in `data/selected_variants_detail.csv`. Their directives name the kernel's own
wrapper (for example `kmp_top`), not the common `accel_top`. Designs made in another number format (fixed point / double)
or rewritten by other tools (Merlin, AutoDSE) are not in these tables.

## Status per benchmark (xc7k70tfbg676-1, CPU times -O3, fixed interface, updated 2026-11-09)

> **2026-12-08: 500 designs per benchmark, later rounds added.** aes, gemm, gemm_blocked and nw have 500 designs each with a
> result or a NOT_RUN row: one-step neighbours of the lowest-NCF designs faster than the CPU, plus the owner's list of extra
> points (rounds `extra_int32_k127`, `extra_int32_k129`). stencil2d, stencil3d, viterbi and spmv_ellpack have 500 rows too;
> their new neighbours (round `extra_int32_k131`, 244 designs) are in since the afternoon of 2026-12-08: spmv_ellpack 37 OK /
> 10 REJECT, stencil2d 43 / 1, stencil3d 79 / 0, viterbi 0 / 74. Every viterbi design of that round has a correct output
> (C/RTL cosimulation passes, output read from the AXI write channel = golden), but the reference design V0 of the round
> hit the HLS time limit (3 h), so the interface and transfer checks had nothing to compare with and every row says REJECT;
> the `dse_check_why` text says so. Round `extra_int32_k132` (evening of 2026-12-08, 1007 designs) brought knn (fixed
> point, round `extra_q_k132`, 191: 172 OK / 19 REJECT), md_grid (288 OK), sort_radix (284 OK) and fft_strided (214 OK / 30
> REJECT) to 500 rows. knn: no new design is both smaller and faster than the ones already in the table. md_grid, sort_radix
> and fft_strided stay slower than the CPU: the fastest cosimulation is 544.17 µs (md_grid V6210) against 264.16 µs, 1130.35 µs
> (sort_radix V6202) against 500.61 µs and 184.80 µs (fft_strided, unchanged) against 62.82 µs. The remaining NOT_RUN rows are older directive files that were never run. The slower kernels got the
> results of their extra rounds (k116, k118, k128: copy loops of the wrapper, PERFORMANCE pragma, pipelined outer loops);
> none of them becomes faster than the CPU. Column `vivado_rejected` names why Vivado rejected a design; four designs are
> marked **invalid**: viterbi V233 / V299 (Vivado needs more than 100 % of the LUT-as-memory resource, the placer did not
> run) and stencil2d V1500 / V233 (routing did not finish: wires too congested). They have HLS numbers only.

> **2026-12-03: generic names, knn in fixed point.** Every implemented design was run again with the wrapper of
> `../interface/` (the same names in every benchmark: `accel_top`, `read_port`, `write_port`, `in1` ..,
> `result`) and the case `R-U__W-full-U-dw` with the CPU's control path. The selection of the eight integer benchmarks
> did not change (the rules do not depend on names; `IO` is 1 cycle smaller with the new case and no design changes from
> faster to slower or back). Cycles, BRAM and DSP of every design are the same as before; LUT and FF differ a little
> (placement). Three designs that met 100 MHz before missed it by a few tens of picoseconds now: gemm_blocked V275
> (WNS -0.132 ns; it is a selected design, so its row in `data/selected_variants_detail.csv` says so), stencil3d V291 (-0.030 ns) and
> nw V3703 (-0.259 ns); like every rejected design they have no power number. knn is now the fixed-point kernel
> (`../../1_benchmarks/README.md`): its own search (210 designs, round `space_q_full`) and its own selection with the same
> rules; two of its selected designs (V128, V143) missed 100 MHz (run on 2026-12-05); the next design of their rules is
> V267 (not run yet) and V142 (done).

Every time, power and energy here uses the data of `../../1_benchmarks/` (main coverage set) and the fixed interface: the
CPU times (`../../2_cpu_alone/`) and every selected design marked "done" (FPGA side run with both, 2026-11-09). With the
fixed interface the data moves faster (no crossbar), so `IO` is smaller and the selection was redone
(`how_variants_are_selected.md`): designs that are now selected and still running are marked "in progress (fixed
interface, main data set)" in `data/selected_variants_detail.csv`. A design that Vivado rejected (100 MHz timing not met, or the design does not fit) is replaced by the next design of
the same rule, as the selection method says.

Vivado settings are fixed and default for every design: `synth_design -mode out_of_context`, then `opt_design`,
`place_design` and `route_design` with no directive or option. Every time, resource, power and energy number in this
repository comes from that default run (column `pt_effort` = `effort default` in `../implementation/data/implementation_results_detail.csv`).
Some designs that missed 100 MHz with the default settings were tried once more with documented high-effort directives;
none of them met timing in that try either, so they stay rejected and no reported number depends on it (their `pt_effort`
says `effort high`, and their slack is the one of that second try).

| benchmark | designs with a result | made, not run | eligible (correct, see `dse_csv_columns.md`) | rejected by Vivado | predicted faster than the CPU | selected | selected with timing + power done |
|---|---:|---:|---:|---:|---:|---:|---:|
| gemm | 361 | 100 | 246 | 6 | 95 | 7 | 7 |
| gemm_blocked | 391 | 64 | 340 | 5 | 191 | 9 | 8 |
| stencil2d | 355 | 98 | 321 | 50 | 158 | 8 | 8 |
| stencil3d | 329 | 89 | 304 | 51 | 149 | 6 | 6 |
| aes | 388 | 64 | 370 | 0 | 160 | 5 | 5 |
| knn (fixed point, since 2026-12-03) | 210 | 98 | 108 | 4 | 41 | 6 | 4 (V128, V143 rejected) |
| viterbi | 353 | 73 | 97 (rounds from `extra_int32_k82` on, see below) | 3 | 85 | 0 | — (4 designs chosen by hand, done; see below) |
| nw | 344 | 62 | 340 | 32 | 117 | 2 | 2 |
| spmv_ellpack | 358 | 93 | 288 | 5 | 139 | 6 | 6 |

Counted from `data/dse/<benchmark>/overview_detail.csv` (2026-12-06, with round `extra_int32_k109`): "made, not run" = `dse_check_verdict` `NOT_RUN`; "selected" = column `selected` (the first selection, see below).

- **stencil3d is now faster than the CPU** (it was not with the crossbar): [calculation] V801, 1953 cycles:
  (1953 + 4158) x 10 ns + 51.632 µs = 112.74 µs < CPU 144.07 µs (1.28 times faster; simulated with the whole path:
  61.11 µs + 51.632 µs = 112.74 µs). Moving the data through the path now takes 4158 cycles instead of 8263.
- **Rejected by Vivado with the fixed interface** (column `vivado_rejected` of `data/dse/<benchmark>/`):
  - the implementation did not finish (the design does not fit, or could not be placed and routed): stencil2d V1013,
    V1108, V1109, V188, V239, V1501; stencil3d V128, V137, V176, V206, V217, V260, V296, V1012, V1017, V1104, V1105, V1106,
    V1113, V1114, V1115, V1116, V1117, V1118, V1127, V1128, V1129. Where the cause was read in the Vivado log it is the
    distributed RAM: the design needs more LUT RAM than the xc7k70t has (13,400 sites), e.g. every stencil3d design
    that keeps the input array `orig` in LUT RAM needs 16,384 RAMD64E cells, and stencil2d V1108 / V1013 need 24,384;
  - 100 MHz not met, also after the high-effort try: stencil2d V1019 (worst slack −0.768 ns), V209 (−1.485 ns),
    V116 (−0.154 ns), V264 (−0.701 ns), V224 (−3.164 ns), V203 (−1.195 ns), V194 (−1.273 ns); stencil3d V215 (−0.729 ns);
  - stencil2d V117, V149 and V1111 met 100 MHz, but the separate implementation of the adapter (processor-side logic)
    did not finish, so their flow stopped.
  - run again with the fixed interface and the generic names on 2026-12-05 (they had been rejected only with the earlier
    interface, or by the run of 2026-11-30 that was not marked here yet): does not fit (LUT as distributed RAM, 13,400
    sites): gemm V119, V223, V278, V299, gemm_blocked V1402, V1406, stencil2d V212, V1115, stencil3d V107, V127, V190,
    V209, V211, V3008; 100 MHz not met with the default settings: gemm_blocked V2118, nw V200, stencil2d V275, V1000,
    V1117, V3000, V3010, V3011, V3203, knn V128, V143, V296 (worst slack of each in `vivado_rejected`). knn V143 was the
    pick of R01-R06 and V128 of R07-R08: the next design of R01-R06 is V267, that of R07-R08 is V142 (both done; V267 on 2026-12-05, second run).

  Run on 2026-12-05 (second run, k108), 100 MHz not met with the default settings: stencil2d V1004 (−0.159 ns), V2104
  (−0.369 ns), V2110 (−0.017 ns).

  Each is replaced by the next design of its rules; to save rounds, the next designs were run at the same time.
- **viterbi:** on this FPGA the reference design V0 did not finish in HLS within the time limit of the search, so the
  checks "same interface as V0" and "same AXI transactions as V0" failed for every design and `data/dse/viterbi/` has
  no eligible design in its first rounds (V0 was later run alone with a 24 h limit: it finished, about 4 h 40 min, and its
  output is correct; run once more in round `extra_int32_k109`: AXI output PASS, 567,751 cycles, but 176 % of the LUT of the
  xc7k70t, so V0 itself does not fit. Its row in `data/dse/viterbi/` is still that of the first run, with these later results
  in `dse_check_why`). The selection rules therefore pick nothing. Four designs with a correct output
  that fit the FPGA and are faster than the CPU in their co-simulation, V1011, V1013, V1016 and V1018, were chosen by
  hand and run with the fixed interface: all four meet 100 MHz and are faster than the CPU alone (V1011: 967.03 µs
  against 2041.59 µs). Their timing, power and energy are in `../implementation/data/implementation_results_detail.csv`.
- **nw and spmv_ellpack** (added 2026-11-23): their searches have the round `space_int32` (MachSuite's pragmas + our own,
  201 designs) and one more round each, `extra_int32_tim` (nw: the timing-safe variants of the fastest structure) and
  `extra_int32_nbr` (spmv_ellpack: one-step neighbours of the designs with the smallest FPGA share). Their data are the
  full-range data sets of `../../1_benchmarks/` on both sides, with the fixed interface. nw: the rules first picked V3100,
  which Vivado rejected (100 MHz not met, worst slack −0.388 ns), and the next design of its rules, V3113, is done.
  spmv_ellpack: V3000, V3002, V3005 and V3040 are selected; they were implemented on 2026-11-24 (all meet 100 MHz with
  the default settings, done).
- **Every round is in the search tables now (2026-11-25)**, including the later ones that were missing here: `nbr`
  (one-step neighbours of the lowest-NCF designs), `floor` (smallest s), `ncf`, `lita` (directives of published area
  studies), `litx` (loop structures of published designs), `adse` (directive twins of AutoDSE designs), `copy` (aes byte
  copies unrolled), `perf` (stencil3d), `k82` and `k85` (one-step neighbours of the best design of aes, gemm,
  gemm_blocked, stencil2d and spmv_ellpack). The counts in the table above include them.
- **The selection rules over all rounds (2026-11-25):** the 30 rules (R01–R24, R25, R26, R27–R30) were applied once more to
  ALL rounds of each benchmark together (viterbi: only round `k82`, the first with a valid reference V0). Every design they
  pick was implemented with the default Vivado settings; a design Vivado rejects leaves the pool and the rule picks again,
  until no rule picks a design that was not implemented (two passes, 42 designs). None of them has a lower NCF than the
  best design found before, except two ties: stencil2d V3803 (NCF 1.2483 against V3202 1.2487) and nw V3703 (1.2335,
  the same as V3102); these NCF values are of the accounting of that time, without the DRAM static power while the FPGA
  runs (removed 2026-12-06; the NCF now is given in modes A and B, `../../5_sustainability/README.md`). Column `selected` and `data/selected_variants_detail.csv` still list the picks of the first selection.
- **Round `extra_int32_k82`** (added 2026-11-25, nw, spmv_ellpack, knn, viterbi): one-step neighbours of the designs with
  the lowest NCF, a few hand variants (nw: storage of `ptr` and `M`, unroll of `trace`; viterbi: loop `L_backtrack` not
  pipelined), and for viterbi the reference V0 and 29 earlier designs run again in the same round, so in this round the
  checks against V0 are valid for viterbi too. The table `data/dse/viterbi/` keeps only that later run of the 29
  designs (V0: see above) (same cycles and resources; 2026-11-28: the column `round` was removed from the search tables). The selection rules were not run again on these rows (column `selected`
  empty); the counts in the table above include them. Designs of this round that were implemented: spmv_ellpack V3700 (lowest
  NCF of spmv_ellpack at that time, 0.955 at α = 0.5 in the accounting of that time), V3701, V3703, V3712; nw V3700 met 100 MHz only with the high-effort directives
  (worst slack with the default settings −0.042 ns), so it is rejected here; nw V3704 does not fit (LUT RAM).
- The design-space search (`data/`) ran with an earlier data set of the same range and the earlier interface (not kept
  here). It gives only cycle counts, resource estimates and correctness checks; a design's cycle count of the
  computation does not depend on the input values (checked: the 15 selected designs run with both data sets have
  identical cycle counts). Every selected design is re-run with the main data set and the fixed interface before its
  timing, power and energy are reported.

## References

[1] Advanced Micro Devices, Inc., *Vitis High-Level Synthesis User Guide*, UG1399 (v2025.2), 2025. [Online]. Available: https://docs.amd.com/r/2025.2-English/ug1399-vitis-hls

[2] Advanced Micro Devices, Inc., *7 Series FPGAs Packaging and Pinout Product Specification*, UG475 (v1.20), Mar. 2024. [Online]. Available: https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout
