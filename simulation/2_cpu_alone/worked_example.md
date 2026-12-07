# Worked example: one CPU-alone run, step by step (gemm, case `cold`, -O3)

This file follows ONE row of `data/cpu_dram_case.csv` from the files in this repository to the numbers in the table:
**gemm, `cold`, -O3**. The last section lists what changes for another benchmark.

What you need besides this repository: the Sniper simulator [1] (the project used a fork of Sniper with the core model
`cortex-a77-x86` named in `scripts/config/cortex-a510-FSC.cfg`, see `cpu_model_and_technology.md`), its McPAT [2], gcc / g++ on an
x86-64 Linux host, and `setarch` (util-linux).

## 1. Inputs

| what | file |
|---|---|
| kernel (MachSuite [3] gemm/ncubed, unchanged integer version) | `../1_benchmarks/gemm/gemm.c`, `../1_benchmarks/gemm/gemm.h`, `../1_benchmarks/gemm/support.h` |
| MachSuite data reader | `../1_benchmarks/common/support.c` |
| test program (reads the data, marks the measured region, checks the result) | `scripts/harness/cpu_harness.cpp`, `scripts/harness/spec_common.h` |
| what is gemm-specific in the test program (arrays, data sections, kernel call, check) | `scripts/harness/spec_gemm_ncubed.h` |
| data the run used | `../1_benchmarks/gemm/input.data`, `../1_benchmarks/gemm/check.data` (sha1 in `data/cpu_dram_case_all_columns.csv`, column `data_sha1`) |
| CPU model | `scripts/config/cortex-a510-FSC.cfg` (never edited) |

## 2. Build (in an empty folder)

```bash
SUS=/path/to/Sus_eFPGA; SNIPER=/path/to/sniper
gcc -O3 -DGEMM_INT32 -I$SUS/simulation/1_benchmarks/gemm -c $SUS/simulation/1_benchmarks/gemm/gemm.c       -o gemm.o
gcc -O3 -DGEMM_INT32 -I$SUS/simulation/1_benchmarks/gemm -c $SUS/simulation/1_benchmarks/common/support.c  -o support.o
g++ -O3 -DGEMM_INT32 -I$SUS/simulation/1_benchmarks/gemm -I$SNIPER/include \
    -include $SUS/simulation/2_cpu_alone/scripts/harness/spec_gemm_ncubed.h -c $SUS/simulation/2_cpu_alone/scripts/harness/cpu_harness.cpp -o cpu_harness.o
g++ gemm.o support.o cpu_harness.o -o gemm_ncubed_cpu
cp $SUS/simulation/1_benchmarks/gemm/input.data $SUS/simulation/1_benchmarks/gemm/check.data .
```

- `-DGEMM_INT32` selects the integer type in `gemm.h`.
- `-include spec_gemm_ncubed.h` puts the gemm part into the general test program.
- `$SNIPER/include` gives `sim_api.h`, which provides the region markers `SimMarker(1,0)` / `SimMarker(2,0)`.

## 3. Check on the host, without the simulator

```bash
./gemm_ncubed_cpu input.data check.data k_warm
# PASS (0 / 4096 mismatches, int32) gemm_ncubed mode k_warm sum 0 junk 0
```

The third argument is the harness mode. `k_warm` runs the kernel once between the two markers. The cache state comes
from the simulator option in step 4, not from the mode.

## 4. Run in Sniper

```bash
setarch x86_64 -R $SNIPER/run-sniper -n 1 -c $SUS/simulation/2_cpu_alone/scripts/config/cortex-a510-FSC.cfg \
    -g power/technology_node=28 -g power/vdd=1.0 --trace-args="-sniper:flowff 1000" \
    -s markers:stats --roi --no-cache-warming -d out -- ./gemm_ncubed_cpu input.data check.data k_warm
```

| option | why |
|---|---|
| `setarch x86_64 -R` | no address-space randomisation: repeated runs give the same numbers |
| `-n 1` | one core |
| `-g power/technology_node=28 -g power/vdd=1.0` | 28 nm / 1.0 V, the technology and core voltage of the FPGA (`cpu_model_and_technology.md`); the configuration file is not edited |
| `--trace-args="-sniper:flowff 1000"` | the program's trace asks the simulator for its mode every 1000 instructions (default 100000), so the region starts in the right mode |
| `-s markers:stats` | statistics are saved at every `SimMarker`, so the region between the two markers can be cut out |
| `--roi` | detailed simulation only inside the program's region of interest |
| `--no-cache-warming` | **case `cold`:** no cache is simulated before the region, so every input comes from DRAM |

The program's output inside Sniper must also be the PASS line of step 3.

## 5. Time: the marked region

```bash
python3 $SNIPER/tools/dumpstats.py -d out --partial marker-1-0:marker-2-0 \
    | grep -E "performance_model.nonidle_elapsed_time|performance_model.instruction_count|dram.reads"
```

| quantity | Sniper statistic | value | where in `data/cpu_dram_case.csv` |
|---|---|---:|---|
| core time of the region | `performance_model.nonidle_elapsed_time` (fs) | 811,579 ns = **811.579 µs** | `time_us` |
| core cycles = time × 2 GHz | | 811.579 µs × 2 000 = 1,623,158 | `core_cycles` |
| instructions | `performance_model.instruction_count` | 1,872,504 | `instructions` |
| DRAM reads (64-byte lines) | `dram.reads` | 775 | `DRAM_reads` |

Only the region between the two markers is used, never the whole region of interest: the simulator adds a fixed cost
at the edges of the region of interest (switch to detailed mode), which would distort short kernels.

## 6. Power and energy (McPAT)

```bash
python3 $SNIPER/tools/mcpat.py -d out -t total -o out/power --partial=marker-1-0:marker-2-0 --no-graph
```

McPAT gives, per component (core, L1, L2, network, DRAM), a dynamic and a static power for the region. With `-g power/technology_node=28` it has no 28 nm data and interpolates between 32 nm and 22 nm (`cpu_model_and_technology.md`, section "How McPAT estimates 28 nm and 1.0 V"). Summed over all
components:

| | power (W) | × time (µs) | energy (µJ) | column |
|---|---:|---:|---:|---|
| dynamic | 0.594232 | 811.579 | 0.594232 × 811.579 = **482.27** | `P_cpu_dyn_W`, `E_cpu_dyn_uJ` |
| static | 0.859709 | 811.579 | 0.859709 × 811.579 = **697.72** | `P_cpu_static_W`, `E_cpu_static_uJ` |
| total | 1.453941 | 811.579 | **1179.99** | `P_cpu_total_W`, `E_cpu_total_uJ` |

The dynamic energy is McPAT's own energy of the region (since 2026-12-07; the tables before scaled it by the core
time over the simulator time: every kernel total changes by less than 0.1 %); the power in the table is that energy over
the core time.

Inside these totals, DRAM (the simulator's own model, `time_power_energy_method.md`): dynamic 775 reads × 4.096 nJ ≈
3.17 µJ (`E_dram_dyn_uJ`), static 0.5 W × 811.579 µs = 405.79 µJ (`E_dram_static_uJ`). The energy of every
component is in `data/cpu_dram_case_all_columns.csv`.

## 7. The second measurement: reading the result (`consume_cached`)

Same binary, same command **without** `--no-cache-warming`, and mode `c_cached`:

```bash
setarch x86_64 -R $SNIPER/run-sniper -n 1 -c $SUS/simulation/2_cpu_alone/scripts/config/cortex-a510-FSC.cfg \
    -g power/technology_node=28 -g power/vdd=1.0 --trace-args="-sniper:flowff 1000" \
    -s markers:stats --roi -d out_read -- ./gemm_ncubed_cpu input.data check.data c_cached
```

The program computes the result before the region (so the result is in the cache), and the region only reads every
result word once. Steps 5 and 6 on `out_read` give 6.2145 µs and 9.528 µJ (gemm, -O3). **CPU alone end to end** =
811.579 + 6.2145 = 817.793 µs and 1179.988 + 9.528 ≈ 1189.516 µJ (`data/cpu_dram_case_end_to_end.csv`).

## 8. Another benchmark: what changes

Only the files and the define of steps 1–2 change. The commands of steps 3–7, the options and the configuration stay
exactly the same.

| benchmark (folder) | kernel source(s) to compile | define | spec header (`-include`) | program name in the examples | PASS line |
|---|---|---|---|---|---|
| gemm | `gemm/gemm.c` | `-DGEMM_INT32` | `spec_gemm_ncubed.h` | `gemm_ncubed_cpu` | `PASS (0 / 4096 mismatches, int32)` |
| gemm_blocked | `gemm_blocked/gemm.c` | `-DGEMM_INT32` | `spec_gemm_blocked.h` | `gemm_blocked_cpu` | `PASS (0 / 4096 mismatches, int32)` |
| stencil2d | `stencil2d/stencil.c` | none | `spec_stencil2d.h` | `stencil2d_cpu` | `PASS (0 / 8192 mismatches, int32)` |
| stencil3d | `stencil3d/stencil.c` | none | `spec_stencil3d.h` | `stencil3d_cpu` | `PASS (0 / 16384 mismatches, int32)` |
| viterbi | `viterbi/viterbi.c` | none | `spec_viterbi.h` | `viterbi_cpu` | `PASS (0 / 140 mismatches, int32)` |
| knn | `knn/md.c` | none | `spec_md_knn.h` | `md_knn_cpu` | `PASS (0 / 768 mismatches, int32)` |
| aes | `aes/aes.c` | none | `spec_aes.h` | `aes_cpu` | `PASS (0 / 16 mismatches, int32)` |
| nw | `nw/nw.c` | none | `spec_nw.h` | `nw_cpu` | `PASS (0 / 512 mismatches, int32)` |
| spmv_ellpack | `spmv_ellpack/spmv.c` | none | `spec_spmv_ellpack.h` | `spmv_ellpack_cpu` | `PASS (0 / 494 mismatches, int32)` |

So, for example, stencil2d:

```bash
gcc -O3 -I$SUS/simulation/1_benchmarks/stencil2d -c $SUS/simulation/1_benchmarks/stencil2d/stencil.c -o stencil.o
gcc -O3 -I$SUS/simulation/1_benchmarks/stencil2d -c $SUS/simulation/1_benchmarks/common/support.c -o support.o
g++ -O3 -I$SUS/simulation/1_benchmarks/stencil2d -I$SNIPER/include -include $SUS/simulation/2_cpu_alone/scripts/harness/spec_stencil2d.h \
    -c $SUS/simulation/2_cpu_alone/scripts/harness/cpu_harness.cpp -o cpu_harness.o
g++ stencil.o support.o cpu_harness.o -o stencil2d_cpu
cp $SUS/simulation/1_benchmarks/stencil2d/*.data .
```

and then steps 3–7 with `./stencil2d_cpu`. The `-I` folder must be the benchmark's own folder, because each kernel has
its own `support.h` / header next to it. Every one of the builds above was checked on the host (step 3) with the
files of this repository: all print their PASS line.

The data: these results used the main coverage set, `../1_benchmarks/<benchmark>/input.data` and `check.data`. For another
coverage set (`cover/set_<k>/`), only the two `.data` files copied in step 2 change.

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.

[3] B. Reagen, R. Adolf, Y. S. Shao, G.-Y. Wei, and D. Brooks, "MachSuite: Benchmarks for accelerator design and customized architectures," in *Proc. IEEE Int. Symp. Workload Characterization (IISWC)*, Raleigh, NC, USA, 2014, pp. 110–119.
