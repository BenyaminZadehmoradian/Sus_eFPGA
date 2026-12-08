# Worked example: one SoC run, step by step (gemm, design V144, case "everything in DRAM")

This file follows ONE design, **gemm V144**, from the files in this repository through every step of
`estimation_method_dram_case.md`. The last section lists what changes for another benchmark or another design.

> **Status (2026-12-03):** every number below is for the fixed interface (no crossbar, 16 outstanding reads and
> writes, 32-bit addresses, port buffers in LUT RAM, conservative mode off; `estimation_method_dram_case.md` §4, §5),
> the wrapper with the generic names (`accel_top`, `read_port`, `write_port`), the case `R-U__W-full-U-dw` (read 6,
> write 6 cycles, no cache), the CPU starting the accelerator and learning its end through the control path (method §5),
> the main data set of `../1_benchmarks/gemm/`, and FPGA power from ONE activity file (SAIF) for the whole run.

Tools: AMD Vitis HLS [1] and Vivado 2025.2.1 (the project ran them on Linux), part **xc7k70tfbg676-1**. The RTL of the
path to the processor (ACE5-Lite adapter, ACP memory model, test bench of stage 2) and the scripts that drive the steps
belong to the eFPGA-CPU project; the commands they run are written out below.

## 1. Inputs

| what | file |
|---|---|
| kernel (MachSuite [2] gemm/ncubed, unchanged integer version) | `../1_benchmarks/gemm/gemm.c`, `gemm.h`, `support.h` |
| MachSuite data reader | `../1_benchmarks/common/support.c` |
| accelerator wrapper `accel_top`: two AXI master ports (`read_port` reads, `write_port` writes), read all → kernel → write all | `../3_fpga/interface/gemm/src/accel_top.cpp`, `accel_top.h` |
| test bench (same data as the CPU, checks the result) | `../3_fpga/interface/gemm/tb/tb_accel.cpp` |
| data | `../1_benchmarks/gemm/input.data`, `check.data` |
| the design's speed pragmas (V144) | `../3_fpga/design_space/data/selected_variants_detail.csv`, column `pragmas` (6 lines, below) |
| memory latencies of this case (section 3 of the method) | `data/stall_R-U__W-full-U-dw.json` (read 6, write 6 cycles, all else 0) |

The interface pragmas are in the wrapper and are the same for every design. They give 64-byte bursts (2 × 256 bits);
the number of outstanding reads and writes is set with `-DNUM_OUTSTANDING=16`, and the rest of the fixed interface with
the three `config_interface` lines of step 2. The pragmas of a design only change the speed of the computation.

Quick check without Vitis (C level, with the open-source AMD `ap_int` headers, github Xilinx/HLS_arbitrary_Precision_Types [3]):

```bash
gcc -O1 -DGEMM_INT32 -I$SUS/simulation/1_benchmarks/gemm -c $SUS/simulation/1_benchmarks/gemm/gemm.c -o gemm.o
gcc -O1 -DGEMM_INT32 -I$SUS/simulation/1_benchmarks/gemm -c $SUS/simulation/1_benchmarks/common/support.c -o support.o
g++ -O1 -DGEMM_INT32 -DNUM_OUTSTANDING=16 -I<ap_int include> -I$SUS/simulation/1_benchmarks/gemm -I$SUS/simulation/3_fpga/interface/gemm/src \
    $SUS/simulation/3_fpga/interface/gemm/src/accel_top.cpp $SUS/simulation/3_fpga/interface/gemm/tb/tb_accel.cpp gemm.o support.o -o tb
./tb $SUS/simulation/1_benchmarks/gemm/input.data $SUS/simulation/1_benchmarks/gemm/check.data
# PASS (0 / 4096 mismatches, int32)
```

## 2. Stage 1: HLS, C simulation, RTL co-simulation (Vitis HLS)

Run with `vitis-run --mode hls --tcl run.tcl`:

```tcl
open_project -reset prj
set_top accel_top
set cfl "-DGEMM_INT32 -I$SUS/simulation/1_benchmarks/gemm -I$SUS/simulation/3_fpga/interface/gemm/src -DNUM_OUTSTANDING=16"
add_files $SUS/simulation/3_fpga/interface/gemm/src/accel_top.cpp -cflags $cfl
add_files $SUS/simulation/1_benchmarks/gemm/gemm.c               -cflags $cfl
add_files -tb $SUS/simulation/3_fpga/interface/gemm/tb/tb_accel.cpp -cflags $cfl
add_files -tb $SUS/simulation/1_benchmarks/common/support.c         -cflags $cfl
add_files -tb $SUS/simulation/1_benchmarks/gemm/input.data
add_files -tb $SUS/simulation/1_benchmarks/gemm/check.data
open_solution -reset sol -flow_target vivado
set_part xc7k70tfbg676-1
create_clock -period 10 -name default
config_interface -m_axi_addr64=false
config_interface -m_axi_buffer_impl lutram
config_interface -m_axi_conservative_mode=false
# design V144 (../3_fpga/design_space/data/selected_variants_detail.csv, column pragmas)
set_directive_pipeline -II 4 gemm/inner
set_directive_unroll -factor 16 gemm/inner
set_directive_array_partition -type cyclic -dim 1 -factor 8 accel_top a
set_directive_bind_storage -type ram_1p -impl bram accel_top a
set_directive_array_partition -type cyclic -dim 1 -factor 8 accel_top b
set_directive_bind_storage -type ram_1wnr -impl bram accel_top b
csim_design -argv "input.data check.data"
csynth_design
cosim_stall -check $SUS/simulation/4_soc/data/stall_R-U__W-full-U-dw.json
cosim_design -tool xsim -trace_level all -argv "input.data check.data" -user_stall $SUS/simulation/4_soc/data/stall_R-U__W-full-U-dw.json
```

The C simulation and the co-simulation must both print `PASS (0 / 4096 mismatches, int32)`. In addition, the result
is rebuilt from the AXI write channel of the co-simulation waveform and compared with `check.data`.

Result: `T_compute` = **65,557** cycles of the accelerator's computation (column `T_compute_cycles`).

## 3. Stage 2: the path to the processor (Vivado simulator)

The RTL from step 2 is simulated together with these blocks:
- **no crossbar**: the read channels of `read_port` and the write channels of `write_port` are joined by wires into one
  AXI port (the port number becomes the top ID bit), because one port only reads and the other only writes;
- the **AXI Clock Converter** (AMD IP `axi_clock_converter`) [4]: `ACLK_ASYNC 1`, `SYNCHRONIZATION_STAGES 3`, 100 MHz → 2 GHz;
- the ACE5-Lite **adapter**;
- the **ACP memory model**, with latencies 51.28 ns (read) and 51.28 ns (write), counted in 2 GHz cycles;
- the **control path**: a second AXI Clock Converter (AXI4-Lite) through which the CPU, on the 2 GHz side, writes the
  three buffer addresses, the interrupt enables and the start bit into the `control` port, and the interrupt that tells
  the CPU the run has ended (method §5).

| quantity | value | column of `../3_fpga/design_space/data/selected_variants_detail.csv` |
|---|---:|---|
| extra cycles of moving the data through the path (`IO`, measured once per benchmark) | 1,596 | `io_cycles` |
| predicted SoC time (65,557 + 1,596) × 10 ns | 671.53 µs | `soc_compute_us_predicted` |
| simulated SoC time (chain1 of this design, accelerator start to done) | **671.53 µs** | `soc_compute_us_simulated` |
| the same run from the CPU's first register write to the CPU knowing the end | **672.253 µs** | `T_soc_us` of `../3_fpga/implementation/data/implementation_results_detail.csv` |

The chain0 run (no path) must give the stage-1 cycle count exactly. The output written through the path must equal
`check.data`. Every protocol error counter of the memory model must be 0.

## 4. Faster than the CPU?

| | time |
|---|---:|
| SoC: 671.53 µs + the CPU reading the result from DRAM 12.99 µs (`cpu_reads_result.md`) | **684.52 µs** (`soc_end_to_end_us_predicted`) |
| CPU alone: kernel `cold` 811.579 µs + reading the result from its cache 6.2145 µs (`../2_cpu_alone/`) | **817.79 µs** |
| ratio | 817.79 / 684.52 = **1.19×** faster (`speedup_vs_cpu_predicted`) |

With the control path (672.253 µs) the SoC end to end is 685.240 µs (`T_soc_e2e_us`), still faster.

The design is faster than the CPU, so it goes on to steps 5 and 6.

## 5. Place and route at 100 MHz (Vivado, the FPGA part = the accelerator, its two ports joined by wires)

```tcl
create_project -in_memory -part xc7k70tfbg676-1
read_verilog [glob <HLS solution>/syn/verilog/*.v]
read_verilog acp_xbar_wire.v         ;# the wires that join the read port and the write port (no logic)
read_verilog acp_path_top.v          ;# accelerator + wires, one clock ap_clk
read_xdc clock.xdc                   ;# the ONLY constraint: create_clock -name ap_clk -period 10 [get_ports ap_clk]
synth_design -top acp_path_top -part xc7k70tfbg676-1 -mode out_of_context
opt_design
place_design
route_design
write_checkpoint -force acp_path_routed.dcp
report_timing_summary -file timing_summary.rpt
report_utilization    -file utilization.rpt
report_utilization    -hierarchical -file utilization_hier.rpt
write_verilog -mode funcsim -force acp_path_funcsim.v
```

The design has **no input or output delay**, no other timing exception and no extra clock uncertainty. It passes only
if WNS ≥ 0 and WHS ≥ 0.

V144: **WNS = +1.488 ns**, WHS = +0.032 ns at 100 MHz (column `WNS_100MHz_ns`). The HLS estimate of its resources is
BRAM 64 (23 %), DSP 12 (5 %), LUT 6,304 (15 %), FF 4,530 (5 %) (columns `BRAM` … `FF_pct`); the routed design uses
LUT 2,660 (6.49 %), FF 4,406 (5.37 %), BRAM 24 tiles (17.78 %), DSP 12 (5.00 %)
(`../3_fpga/implementation/data/implementation_results_detail.csv`), so s = 17.78 % (BRAM).

The clock converter and the adapter are implemented the same way, alone, with only their clocks (100 MHz and 2 GHz).
They do not meet 2 GHz, so they count for time only (method §7).

## 6. Power: ONE SAIF for the whole run (Vivado simulator + `report_power`)

1. The three funcsim netlists replace the RTL in the stage-2 test bench, with no added port delay. The output must
   equal the RTL run, edge by edge.
2. Simulation commands (xsim) [5]:
   ```tcl
   run <start>ns
   open_saif whole.saif
   log_saif [get_objects -r /tb_acp_path/u_path/core/*] [get_objects -r /tb_acp_path/u_cdc/core/*] [get_objects -r /tb_acp_path/u_adapter/core/*]
   run <end - start>ns          ;# start = the CPU's first register write, end = the CPU knows the run has ended
   close_saif
   ```
3. The net names in `whole.saif` are rewritten: the leading backslash and the terminating blank of every escaped
   Verilog name are removed, so the names equal the nets of the routed design (method §8.2). Only the names change.
4. Power report, per routed design [6] (here the FPGA part):
   ```tcl
   open_checkpoint acp_path_routed.dcp
   read_saif -strip_path tb_acp_path/u_path/core -out_file unmatched_whole.txt whole.saif
   set_operating_conditions -voltage {vccint 1.000 vccbram 1.000 vccaux 1.800}
   set_operating_conditions -process typical
   set_operating_conditions -ambient_temp 25.0
   report_power -file power_whole.rpt
   ```
5. FPGA dynamic power = row `dut` of the report (no crossbar). FPGA static power = the FPGA chip static power (`P_fpga_static_W`) × the
   largest utilization of the routed design.

V144 (`../3_fpga/implementation/data/implementation_results_detail.csv`): FPGA chip static power 0.0816 W; [calculation] eFPGA static
0.0816 W × 17.78 % = 14.5 mW. 99.858 % of the design's nets are annotated from the SAIF (the rest get Vivado's default
rates, method §8.2).

## 7. Energy

- FPGA energy over 672.253 µs: dynamic **94.846 µJ** (row `dut`, column `E_accel_dyn_uJ`) + static share **9.753 µJ**
  (column `E_efpga_static_uJ`; [calculation] 0.1778 × 0.0816 W × 672.253 µs = 9.753 µJ).
- Memory energy (dynamic, column `E_L2_DRAM_dyn_uJ`) = (512 reads + 256 writes) × 4.096 nJ = **3.146 µJ** (gemm, method §9).
- [calculation] SoC (dynamic + static) = 94.846 + 9.753 + 3.146 = **107.745 µJ** (column `E_soc_total_uJ`), against **1179.988 µJ** for the
  CPU alone (kernel, cold caches). End to end, the CPU reading the result is added on both sides: SoC + 16.406 µJ
  (CPU reading from DRAM) = 124.151 µJ against 1189.516 µJ.
- The NCF is end to end (2026-11-30): the SoC energy adds the eFPGA leakage while the CPU reads the result,
  [calculation] 0.1778 × 0.0816 W × (685.240 − 672.253) µs = 0.188 µJ, so 124.151 + 0.188 = **124.339 µJ**
  against **1189.516 µJ**.
- The two SoC accounting modes (`../5_sustainability/README.md`, section "The model") add the static energy while the FPGA runs:
  [calculation] DRAM 0.5 W × 672.253 µs = 336.127 µJ (modes A and B) and, in A only, the CPU without DRAM
  0.359709 W × 672.253 µs = 241.816 µJ: E_soc **B** = 124.339 + 336.127 = **460.466 µJ**, **A** = 460.466 + 241.816 =
  **702.282 µJ** (columns `E_soc_e2e_B_uJ` / `E_soc_e2e_A_uJ` of `../5_sustainability/data/single_design_ncf_detail.csv`),
  against **1189.516 µJ** for the CPU alone (its DRAM and its own static power are on for its whole run).
- NCF (`../5_sustainability/data/single_design_ncf_detail.csv`, energy basis): A_fpga = 17.78 % × 57.98 mm² = 10.31 mm², A_cpu =
  8.52 mm²; [calculation] at α = 0.5: B 0.5 × (8.52 + 10.31) / 8.52 + 0.5 × 460.466 / 1189.516 = 1.105 + 0.194 =
  **1.299**, A 1.105 + 0.5 × 702.282 / 1189.516 = 1.105 + 0.295 = **1.400** (> 1: at this weight of the chip area the
  extra FPGA area costs more than the energy it saves).

## 8. Another benchmark or another design: what changes

**Another design of gemm:** only the six `set_directive_*` lines of step 2. They are in column `pragmas` of
`../3_fpga/design_space/data/selected_variants_detail.csv`, and every design of the search is in `../3_fpga/design_space/data/dse/gemm/`. Everything
else stays the same.

**Another benchmark:** change these, and keep everything else (part, clock, `config_interface`, latencies, IP settings,
Vivado and power commands):

| benchmark (folder) | `set_top` | wrapper + test bench (`../3_fpga/interface/<folder>/`) | kernel file (`../1_benchmarks/<folder>/`) | define in `cfl` | test bench PASS line |
|---|---|---|---|---|---|
| gemm | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `gemm.c` | `-DGEMM_INT32` | `PASS (0 / 4096 mismatches, int32)` |
| gemm_blocked | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `gemm.c` | `-DGEMM_INT32` | `PASS (0 / 4096 mismatches, int32)` |
| stencil2d | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `stencil.c` | none | `PASS (0 / 8192 mismatches, int32)` |
| stencil3d | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `stencil.c` | none | `PASS (0 / 16384 mismatches, int32)` |
| viterbi | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `viterbi.c` | none | `PASS (0 / 140 mismatches, int32)` |
| knn | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `md.c` (fixed point) | none | `PASS (0 / 768 mismatches, int32)` |
| aes | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `aes.c` | none | `PASS (0 / 16 mismatches, uint8)` |
| nw | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `nw.c` | none | `PASS (0 / 512 mismatches, char)` |
| spmv_ellpack | `accel_top` | `src/accel_top.cpp`, `tb/tb_accel.cpp` | `spmv.c` | none | `PASS (0 / 494 mismatches, int32)` |

Also per benchmark:
- the `-I` folders: `../1_benchmarks/<folder>` and `../3_fpga/interface/<folder>/src`;
- the pragma lines of the chosen design: `../3_fpga/design_space/data/selected_variants_detail.csv`;
- in stage 2, the memory image and the number of buffers: they come from the benchmark's own test bench (its inputs
  first, the output last);
- in step 7, the number of read and write lines (method §9).

The memory latencies (6 and 6 cycles) are the same for every benchmark, because they depend only on the case.

The quick C check of step 1 was run with the files of this repository for every benchmark: all print their PASS
line.

## References

[1] Advanced Micro Devices, Inc., *Vitis High-Level Synthesis User Guide*, UG1399 (v2025.2), 2025. [Online]. Available: https://docs.amd.com/r/2025.2-English/ug1399-vitis-hls

[2] B. Reagen, R. Adolf, Y. S. Shao, G.-Y. Wei, and D. Brooks, "MachSuite: Benchmarks for accelerator design and customized architectures," in *Proc. IEEE Int. Symp. Workload Characterization (IISWC)*, Raleigh, NC, USA, 2014, pp. 110–119.

[3] Xilinx, Inc., "HLS_arbitrary_Precision_Types," GitHub repository. [Online]. Available: https://github.com/Xilinx/HLS_arbitrary_Precision_Types

[4] Advanced Micro Devices, Inc., *AXI Interconnect v2.1 LogiCORE IP Product Guide*, PG059, May 2022. [Online]. Available: https://docs.amd.com/r/en-US/pg059-axi-interconnect

[5] Advanced Micro Devices, Inc., *Vivado Design Suite User Guide: Logic Simulation*, UG900 (v2022.2), 2022. [Online]. Available: https://docs.amd.com/r/en-US/ug900-vivado-logic-simulation

[6] Advanced Micro Devices, Inc., *Vivado Design Suite User Guide: Power Analysis and Optimization*, UG907 (v2022.2), 2022. [Online]. Available: https://docs.amd.com/r/en-US/ug907-vivado-power-analysis-optimization
