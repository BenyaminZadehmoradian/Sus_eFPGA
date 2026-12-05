# How the SoC numbers are estimated: the "everything in DRAM" scenario

This file explains, step by step, how the time, power and energy of the SoC (CPU + FPGA accelerator) are obtained for
the scenario **everything in DRAM**. The CPU-alone side of the same comparison is explained in `../../cpu_alone/README.md`;
the CPU's own part of the SoC (reading the result from DRAM) in `../cpu_reads_result/README.md`; the FPGA designs
in `../fpga_designs/`.

Tags used below: **[quote]** = exact text of a document, **[calculation]** = arithmetic shown here,
**[assumption Mx]** = a modelling choice of the project (numbered, with its reason).

## 1. The scenario

| | state |
|---|---|
| inputs | in DRAM only; no copy in any CPU cache |
| result buffer | in DRAM only; no copy of any result line in any CPU cache |
| what the FPGA does | is started by the CPU, reads every input line from DRAM, computes, writes every result line through the processor's coherent port, then tells the CPU it has finished |
| end of the run | the result is in DRAM; the CPU then reads it once from DRAM |

This is the worst case for the FPGA: every read and every write goes to DRAM. In the project it is the case named
`R-U__W-full-U-dw` (read scenario `R-U`, write scenario `W-full-U-dw`) **[assumption M78]**. Until 2026-11-30 the tables
used `R-U__W-full-EM-dw`, in which the CPU also held an old copy of every result line in its L2 that had to be removed
before the write (7 cycles and 4.351 nJ per written line instead of 6 cycles and 4.096 nJ); the project owner removed
that cache flush, because the CPU-alone run starts with no copy of the result in any cache either.

## 2. The modelled system

```
 FPGA (100 MHz)                      processor side (2 GHz)
 +-------------+  read_port   +-----------+    +-----------+    +----------------------------------+
 | accelerator | ===========> | AXI clock | -> | AXI4 ->   | -> | ACP of the Arm DSU-110            |
 | (Vitis HLS) |  write_port  | converter |    | ACE5-Lite |    | (directory, L2 of the CPU, DRAM)  |
 | accel_top   |              | (async)   |    | adapter   |    | = latency model, section 3        |
 |             |  control     +-----------+    +-----------+    +----------------------------------+
 |             | <=========== | AXI clock | <- CPU: writes the buffer addresses and the start bit (AXI4-Lite)
 |             | --interrupt->| converter | -> CPU: learns that the run has ended
 +-------------+              +-----------+
 |<- FPGA part: implemented, ->|<- hard logic of the processor: only its cycles
 |   timed, power measured     |   are counted, no power or area (section 7) ->|
 (no crossbar: the read port only reads and the write port only writes, so their channels are joined by wires)
```

- **CPU:** the same Arm Cortex-A510 / DSU-110 configuration as the CPU-alone runs (`../../cpu_alone/config/cortex-a510-FSC.cfg`):
  2 GHz, L2 512 KiB, no L3, DRAM 45 ns, 50 GB/s.
- **FPGA:** AMD Kintex-7 xc7k70tfbg676-1 (28 nm), accelerator at 100 MHz.
- **Port:** the accelerator reaches memory through the Accelerator Coherency Port (ACP) of the DSU, so its reads and
  writes are coherent with the CPU caches.
- Nothing outside the FPGA (directory, caches, DRAM) is simulated at gate or cycle level: its latency and energy come
  only from the CPU configuration file (sections 3 and 9).

## 3. Latency of one memory transaction (from the configuration)

Every transaction moves one 64-byte line (two beats of 256 bits). Its latency is built from the configuration values:

| term | configuration value | time |
|---|---|---|
| CPU clock period `t_cpu` | `frequency = 2.00` (GHz) | 0.5 ns |
| directory lookup `dir` | `directory_cache_access_time = 10` (cycles) | 10 x 0.5 = 5 ns |
| L2 data access `L2` | L2 `data_access_time = 12` (cycles) | 12 x 0.5 = 6 ns |
| DRAM access `DRAM` | `latency = 45` (ns), `per_controller_bandwidth = 50` (GB/s) | 45 + 64 B / 50 GB/s = 45 + 1.28 = 46.28 ns |

The two transactions of this scenario:

| scenario | measured from | path | latency | FPGA cycles at 100 MHz |
|---|---|---|---:|---:|
| `R-U` (read, line in no cache) | read address (AR) to first read data (R) | dir + DRAM | 5 + 46.28 = 51.28 ns | ceil(51.28 / 10) = **6** |
| `W-full-U-dw` (full-line write, line in no cache, written to DRAM) | last write data (WLAST) to write response (B) | dir + DRAM write | 5 + 46.28 = 51.28 ns | ceil(51.28 / 10) = **6** |

**What comes from where.** Only the base values come from the configuration file: 10 cycles (directory), 12 cycles
(L2 data), 45 ns (DRAM latency) and 50 GB/s (DRAM bandwidth). Every other number in the two tables above (5 ns, 6 ns,
46.28 ns, 51.28 ns, 6 cycles) is our own arithmetic from these base values [calculation]; no document gives them
directly. (The L2 term is not used in this scenario: no line is in the L2.)

**Where the delay is applied.** The AXI port of the accelerator has five separate channels: read address (AR), read
data (R), write address (AW), write data (W) and write response (B). The memory delay is put on only two places:
- **read:** between the read address (AR) and the first read data (R): 6 cycles;
- **write:** between the last write data (WLAST) and the write response (B): 6 cycles.

Nowhere else is there an extra wait (0 cycles): the memory accepts read and write addresses and write data at once,
and the second beat of a 64-byte burst follows the first without a gap.

Why the write waits for DRAM: the Arm document says when the write response comes back. [quote] Arm DSU-110 TRM §10.2 [1]
(ACP protocol subset): "Barriers are not supported. The BRESPS[1:0] response for any write transaction indicates
global observability for the transaction." Where the line becomes globally observable in a DSU without L3 is not
written in the document, so the project takes the slowest choice: the response comes only after the line is written to
DRAM **[assumption M30]**, and the DRAM write takes as long as a DRAM read (46.28 ns). The case without the DRAM write
(`W-full-U`, directory only, 5 ns, 1 cycle) is the lower bound.

Simplifications **[assumption]**:
- **M4:** no queueing in DRAM. [calculation] The FPGA sends at most one 64-byte request per 10 ns, and each needs
  1.28 ns of DRAM transfer: about 13 % load. Competition with the CPU is not modelled.
- **M13:** the FPGA enters at the directory, so no on-chip network hops are added.

## 4. Stage 1: the accelerator alone, with these latencies (C/RTL co-simulation)

- The benchmark kernel (`../../benchmarks/<b>/`, unchanged) is compiled to RTL by AMD Vitis HLS 2025.2.1 [2], inside a wrapper
  `accel_top` (`../accelerator_wrapper/`; the same names in every benchmark since 2026-12-03) with the fixed interface
  of every design (chosen 2026-11-09 by an interface study: the fastest of the variants tried in all four tested
  benchmarks, and among the fastest the one with the least energy): two AXI master ports, one only for reading
  (`read_port`) and one only for writing (`write_port`); 64-byte bursts (`max_*_burst_length=2` x
  256 bits); 16 outstanding reads and 16 outstanding writes; 32-bit addresses (`config_interface -m_axi_addr64=false`);
  the data buffers of the ports in LUT RAM (`config_interface -m_axi_buffer_impl lutram`); conservative mode off
  (`config_interface -m_axi_conservative_mode=false`) [2]. Only the speed pragmas change between design variants;
  the interface is the same for all.
- The RTL is simulated with the benchmark's own test bench (C/RTL co-simulation). The memory delays of section 3 are
  inserted with the Vitis co-simulation stall feature (`../accelerator_wrapper/stall_R-U__W-full-U-dw.json`): read
  latency 6 on the read-address channel, write latency 6 on the write-response channel, all other channels 0.
- The output of the RTL must equal `check.data` exactly.
- Result: the number of 100 MHz cycles from start to done, and the number of read and write transactions.

## 5. Stage 2: the full path to the processor (cycle simulation)

Stage 1 puts the delay directly on the accelerator's port. Stage 2 simulates the real blocks between the accelerator
and the processor, in one RTL simulation (Vivado simulator):

1. **No crossbar.** The read port only reads and the write port only writes, so nothing has to be arbitrated: the
   read channels of `read_port` and the write channels of `write_port` are joined by wires into the one AXI port of the
   next block; the port number is added as the top ID bit. (An AXI Crossbar was used before 2026-11-09; with 2-beat
   transactions it accepts a new request from the same port only every 3 cycles. [quote] AMD PG059 [3]: "Each
   arbitration also causes 2 bubble cycles, resulting in 3 cycles (minimum) between successive arbitrations by the
   same SI slot.")
2. **AXI Clock Converter** (AMD IP), asynchronous mode, 100 MHz to 2 GHz. Asynchronous because the ratio 1:20 is outside
   the synchronous range of the IP. [quote] AMD PG059 Table 3-12 [3], `ACLK_RATIO`: "String ("16:1"…"2:1", "1:2"…"1:16")".
3. **AXI4 to ACE5-Lite adapter** (written in this project, combinational, **[assumption M29]**). It gives every open
   transaction its own ID and reorders responses per ID (a reorder buffer), because the ACP accepts only one open
   transaction per ID and does not order responses between IDs.
4. **ACP memory model** (written in this project): answers each request after the latency of section 3, counted in
   2 GHz cycles as ceil(latency / 0.5 ns) **[assumption M28]**, and serves the data of the benchmark from a memory image
   of the test bench. It also checks the protocol rules (ID rule, tie-offs, full write strobes); every error counter
   must be 0.
5. **Control path** (since 2026-11-30). The CPU starts the accelerator from the 2 GHz side through a second AXI Clock
   Converter (AMD IP, AXI4-Lite, asynchronous) into the accelerator's `control` port: it writes the address of every
   buffer, the interrupt enables and the start bit, one register write after the other. The end of the run reaches the
   CPU as the accelerator's interrupt; the CPU then reads the interrupt status register once. The time from the CPU's
   core to the DSU's peripheral port and from the interrupt line to the core (interrupt controller, operating system)
   is taken as 0 **[assumption M77]** (a lower bound: the Arm document gives no number, and the CPU simulator does not
   model device accesses). Like the data path, this clock converter counts only with its cycles (section 7).

Two runs per design:
- **chain0:** the accelerator with the delays directly on its port. It must give exactly the stage-1 cycle count (a
  check of the test bench).
- **chain1:** the accelerator through the blocks above, started and stopped by the CPU through the control path.
  This is the SoC time.

`T_soc_compute` = chain1 time from the CPU's first register write to the moment the CPU knows the run has ended
(column `T_soc_us`; e.g. gemm V144: 672.253 µs, of which 671.53 µs between the accelerator's start and done). The
output written through the path must again equal `check.data`.

## 6. Is the design faster than the CPU?

Only designs that beat the CPU in this scenario go on to timing and power:

- **SoC end to end** = `T_soc_compute` (section 5) + the CPU reading the result once from DRAM (`consume_dram`,
  `../cpu_reads_result/cpu_reads_result.csv`).
- **CPU alone end to end** = the kernel with cold caches (`cold`) + the CPU reading the result from its own cache
  (`consume_cached`), both -O3 (`../../cpu_alone/cpu_dram_case_end_to_end.csv`).

A design is kept when SoC end to end < CPU alone end to end. This is used twice:
- **to choose the designs** (before any Vivado run): the SoC time is predicted for every design of the search as
  (`T_compute` of the design + `IO`) x 10 ns + `consume_dram`, where `IO` = the extra cycles of moving the data
  through the whole path, measured in stage 2 and the same for every design of a benchmark (aes: 65 cycles for the
  designs that copy the bytes in parallel, 129 for the others). Among the designs predicted
  faster, 24 selection rules and rule R25 (the design with the smallest share of the FPGA) pick the ones that go on (`../fpga_designs/how_variants_are_selected.md`,
  `../fpga_designs/selected_variants.csv`);
- **to check each chosen design** after its own stage-2 simulation, with its simulated `T_soc_compute`.

Stage 2 only adds cycles to stage 1, so a design that is not faster already after stage 1 is not simulated in stage 2.

## 7. Timing check, and why the clock converter and the adapter count only with their cycles

The accelerator with its two ports joined by wires (the **FPGA part**) is synthesized, placed and routed together by Vivado 2025.2.1 for
xc7k70tfbg676-1, with one 100 MHz clock. The design is used only if worst setup slack (WNS) >= 0 and worst hold slack
(WHS) >= 0.

**No delay is assumed anywhere in the implementations and in the power simulations:**
- the only timing constraint of the FPGA part is its 100 MHz clock (`create_clock` on `ap_clk`); there is no
  `set_input_delay`, `set_output_delay`, `set_max_delay`, false path or extra clock uncertainty in Vivado: the ports to
  the processor and to the clock converter are left unconstrained, so no assumed boundary delay makes the timing look
  better or worse;
- the clock converter and the adapter are implemented the same way, with only their clocks (100 MHz and 2 GHz);
- in the netlist simulation for power, the signals go from one netlist to the next with **no added port delay**
  (0 ps), and the functional netlists have no gate or wire delays (section 8.1);
- the only delays in the whole method are the memory latencies of the processor side (section 3: 6 and 6 cycles),
  which model the directory and DRAM, not the FPGA.

(Some HLS directive files contain `set_clock_uncertainty`: that is a scheduling margin for Vitis HLS when it builds the
RTL, not a constraint of the Vivado implementation.)

The **clock converter** and the **ACE5-Lite adapter** sit between the FPGA clock (100 MHz) and the processor clock
(2 GHz). In a real SoC this crossing to the processor's port is hard logic on the processor side, not something built
in the FPGA fabric **[assumption M42]**. How each one is treated:

| | clock converter | adapter |
|---|---|---|
| **latency** | simulated cycle by cycle in stage 2 (section 5), so it is inside `T_soc_compute` | same |
| **timing** | implemented alone on the same FPGA, constraints 100 MHz and 2 GHz: the 2 GHz side is **not met** (e.g. gemm V144: WNS −1.730 ns at 2 GHz, −0.605 / −0.628 ns between the two clocks) | implemented alone at 2 GHz: **not met** (WNS −5.890 ns for a 0.5 ns period) |
| **power, energy** | not counted anywhere (project owner's decision, 2026-11-09) | not counted |
| **area** | not in `A_fpga` | not in `A_fpga` |
| **in the NCF** | only through the time (`T_soc_compute`) | same |

Why only the cycles: FPGA fabric cannot run this logic at 2 GHz (the slacks above, measured on gemm V144; every
design's values are listed in the results table of `../sustainability/`), so a power or area number of the fabric version
describes a circuit that would not work and that would not exist in the real chip. Their cycles are real path delays
and are kept; their power, energy and area are not used in any table. The energy and the NCF therefore use only the
FPGA part (`E_soc_total_uJ`, `A_fpga = s × A_die`); end to end the NCF adds the CPU reading the result (see below).

## 8. Power of the FPGA part (Vivado, measured activity)

### 8.1 How the switching activity (SAIF) is obtained

1. **Netlists.** After routing, Vivado writes a functional simulation netlist of each of the three designs (FPGA part,
   clock converter, adapter; `write_verilog -mode funcsim`, AMD UG900 [4]); the netlists of the clock converter and
   the adapter are only needed so that the simulation runs, their power is not used (section 7). These netlists replace
   the RTL inside the stage-2 test bench, with the real clocks (100 MHz and 2 GHz) and the same ACP memory model and latencies (section 5,
   chain1).
2. **Same behaviour as the RTL.** The result written on the AXI write channel of the netlist run is compared with the
   RTL run edge by edge (every write beat at the same clock edge) and with `check.data`. A design whose netlist run
   differs is stopped.
3. **Time window.** The RTL run of the same case gives the start time (the CPU's first register write) and the end
   time (the CPU knows the run has ended, section 5); the netlist run must reach both at the same picosecond.
4. **Writing the SAIF: ONE file for the whole run.** The Vivado simulator (xsim) runs the netlist to the start time,
   then opens one SAIF file, logs every net of the three designs, runs to the end time and closes the file:
   `open_saif whole.saif`, `log_saif [get_objects -r /tb_acp_path/<instance>/core/*]` for the three instances,
   `run <end − start>`, `close_saif` (commands of AMD UG900 [4]). No phase is split off: starting, reading, computing,
   writing and the end notice are all in the same file.
5. **Reading the SAIF in Vivado.** For the routed FPGA part (the only power that is used; Vivado also reports the other two designs): `open_checkpoint <design>_routed.dcp`,
   `read_saif -strip_path <instance> -out_file unmatched_whole.txt whole.saif`, the operating conditions of section
   8.3, then `report_power` (typical and maximum process).
6. **From power to energy.** Energy of a part = its power in the report × (end − start).

### 8.2 Coverage of the SAIF (`saif_nets_annotated_pct_min`)

Vivado matches each net of the routed design with a net of the SAIF. [quote] AMD UG907 [5] (`read_saif`): "out_file: Dumps
the unmatched simulation and design nets list into a file." and "Ideally 100% design net match is expected for an
accurate analysis." Nets that get no activity from the SAIF are not left at zero: [quote] AMD UG907 [5]: "Report power uses
vectorless analysis with default switching rates to compute the activity on un-matched design nets with the given SAIF
file."

The share of design nets that matched, as printed by `report_power`, is given for every design in the results table
(`../sustainability/`). Two causes of unmatched nets are known and documented:

- **Names with special characters.** For a Verilog escaped identifier (a net name such as `rdata[26]_i_2_n_6`), the
  simulator writes the leading backslash and the terminating blank into the SAIF, and `read_saif` keeps them, so the
  name no longer equals the design net. [quote] IEEE 1364-2005 §3.7.1 [6]: "Neither the leading backslash character nor the
  terminating white space is considered to be part of the identifier."
- **Encrypted IP.** [quote] AMD UG907 [5]: "If your design contains any encrypted IP/Blocks, your simulator will not dump
  the SAIF information for those IP/Blocks".

Since 2026-11-29 the names inside the SAIF are rewritten before `read_saif`: the leading backslash and the terminating
blank are removed from every escaped name, as the IEEE 1364 rule above says, so the names equal the design nets. Only the
names change, never the switching activity; on one design per benchmark every rewritten name was checked to appear only
once in the SAIF, so no activity is merged or lost. This step is not an AMD command (AMD does not document a rewrite);
it is the project's own choice, stated here. With it, the coverage of the 185 designs with power is 73.0 % to 99.97 % of
the nets (median 99.84 %; 60 designs at 99.9 % or more; before the rewrite 55 % to 90 %). Every net that is still unmatched is a net inside a LUT-RAM cell (a small
memory that Vivado builds from LUTs: the internal outputs such as `O0`, `OA`, `DPO0`, `SPO0` of a cell like
`ram_reg_256_511_9_9`); designs with many LUT-RAM memories have the lowest coverage. These nets get Vivado's default
rates. The FPGA part (accelerator) has no encrypted IP.

What was **not** done: giving switching rates by hand (`set_switching_activity`) without a source. The remaining
coverage gap is therefore a stated limit of every FPGA power number here, like the missing glitch power below.

### 8.3 Operating conditions

Right before every `report_power` the operating conditions are set with the Vivado command `set_operating_conditions`:

| setting | value | source |
|---|---|---|
| `vccint` (core logic) | 1.000 V | Xilinx DS182 (Kintex-7 DC and AC Switching Characteristics, v2.17) [7], Table 2: "For -3, -2, -2LE (1.0V), -1, -1M, -1LM, -1Q devices: internal supply voltage 0.97 1.00 1.03 V" (typical column) |
| `vccbram` (block RAM) | 1.000 V | same table: "For -3, -2, -2LE (1.0V), -1, -1M, -1LM, -1Q devices: block RAM supply voltage 0.97 1.00 1.03 V" |
| `vccaux` (auxiliary) | 1.800 V | same table: "Auxiliary supply voltage 1.71 1.80 1.89 V" |
| process | typical (main result); maximum is also reported (worst-case static power) | |
| ambient temperature | 25 °C, default thermal model of Vivado | **[assumption M23]** (no enclosure is defined) |

Why the typical column: [quote] AMD UG907 [5]: "Xilinx recommends that the TYP voltage is used for power estimation".
The core voltage of the FPGA (1.0 V) is the same as the voltage given to the CPU model (McPAT [8] `vdd = 1.0`, see
`../../cpu_alone/cpu_model_and_technology.md`), and both are 28 nm: the CPU and the FPGA are compared at the same
technology and the same core voltage. These settings only change the power calculation, not the timing, so they
are not timing constraints (`.xdc`); the only constraint of the design is the 100 MHz clock.

Limit: functional simulation has no glitches. [quote] AMD UG907 [5]: "Functional simulations do not capture glitch
activity." Every FPGA power number therefore excludes glitch power.

From the reports:
- **FPGA dynamic power** = the accelerator (`dut`) row (there is no crossbar; the wires that join the two ports
  have no logic); column `E_accel_dyn_uJ`.
- **FPGA static power** = the static power of the whole chip in the report (column `P_fpga_static_W`) x the largest
  utilization of the routed FPGA part (the highest of LUT %, FF %, BRAM tile %, DSP %) **[assumption M43]**; column
  `E_efpga_static_uJ`. The XC7K70T is a plain FPGA (no processor inside): Vivado reports the leakage of the whole
  chip, every transistor whether the design uses it or not; scaling it by the used share is a modelling choice without
  a document.

## 9. Energy

All energies are time x power, over the time `T_soc_compute` of section 5.

| part | how |
|---|---|
| FPGA | `T_soc_compute` x (FPGA dynamic + FPGA scaled static) |
| memory (L2, DRAM) | (number of read transactions x E_read) + (number of write transactions x E_write), the same energy model as the CPU run (fork of Sniper [9]): 4.096 nJ per 64-byte DRAM read or write, 0.255 nJ per L2 data access |
| CPU reading the result from DRAM | measured, `../cpu_reads_result/cpu_reads_result.csv` (dynamic + static) |

Energy per transaction in this scenario:
- `R-U`: one DRAM read = **4.096 nJ**.
- `W-full-U-dw`: one DRAM write = **4.096 nJ** (no L2 access: the line is in no cache).

[calculation] Example, gemm: 512 input lines and 256 result lines:
(512 + 256) x 4.096 = 3145.728 nJ = **3.146 µJ** of memory energy (column `E_L2_DRAM_dyn_uJ`: 3.1457).

**Energy of moving the data.** The data transfer has no single "transfer power" number; it is the sum of these
parts, each counted where it happens:

| part of the transfer | how it is counted | in `E_soc_total_uJ` (kernel) |
|---|---|---|
| the accelerator's own AXI master logic (request queues, data buffers) | inside the `dut` row of Vivado (section 8) | yes |
| L2 and DRAM accesses | per transaction, as above (column `E_L2_DRAM_dyn_uJ`) | yes |
| static power of the FPGA while the data moves | FPGA scaled static × the whole time, which includes the transfer time | yes |
| clock converters (data and control) and ACE5-Lite adapter | only their cycles, inside `T_soc_compute` (section 7) | no energy of their own |
| the CPU reading the result from DRAM afterwards | measured with Sniper (`../cpu_reads_result/`) | end to end only |

**SoC energy** (`E_soc_total_uJ`) = FPGA + memory.

End to end, the CPU reading the result from DRAM is added. The static power of the CPU while the FPGA runs is
**not** counted on the SoC side (project owner's decision); the CPU-alone side keeps its own static energy.
Since 2026-11-30 the NCF uses the end-to-end energies (`../sustainability/README.md`): SoC = kernel + the CPU reading
the result from DRAM + the eFPGA leakage during that read; CPU alone = kernel + reading the result from its cache.

The CPU and the FPGA are compared on dynamic energy and, separately, on total (dynamic + static) energy; both columns
are kept.

## 10. Summary of what is measured and what is modelled

| quantity | source |
|---|---|
| cycles of the accelerator and of the whole path | simulated (Vitis co-simulation, Vivado simulator) |
| latency of directory / DRAM | CPU configuration file + assumptions M4, M13, M28, M30, M78 |
| CPU starting the accelerator and learning that it has ended | simulated through an AXI4-Lite clock converter (section 5); core-to-port and interrupt-to-core time 0 (M77) |
| timing of the FPGA part | Vivado, routed design at 100 MHz |
| FPGA dynamic power | Vivado `report_power` with the activity of the whole run (no glitches) |
| FPGA static power | Vivado static power of the whole chip (`P_fpga_static_W`) scaled by utilization (M43) |
| clock converters, adapter | only their cycles (simulated); no power, energy or area, because they are processor-side logic and the 2 GHz timing is not met in fabric (M42, section 7) |
| switching activity for power | ONE SAIF of the whole run (CPU's first command to the CPU knowing the end) of the routed netlists, no added delays (section 8.1) |
| SAIF coverage | share of design nets with simulated activity, per design in the results table; the rest get Vivado's default rates (section 8.2) |
| L2 / DRAM energy | the simulator's energy model per access |
| CPU reading the result | Sniper simulation (`../cpu_reads_result/README.md`) |

The SoC results of every selected design that has run through timing and power are in `../sustainability/`
(`implementation_results.csv`: time, power, energy, timing, SAIF coverage per design); designs still running are marked
in `../fpga_designs/selected_variants.csv` (status in `../fpga_designs/README.md`).

## References

[1] Arm Ltd., *Arm DynamIQ Shared Unit-110 Technical Reference Manual*, Revision r4p0, Doc. ID 101381_0400_11_en, Issue 11, Jun. 2022. [Online]. Available: https://developer.arm.com/documentation/101381/0400

[2] Advanced Micro Devices, Inc., *Vitis High-Level Synthesis User Guide*, UG1399 (v2025.2), 2025. [Online]. Available: https://docs.amd.com/r/2025.2-English/ug1399-vitis-hls

[3] Advanced Micro Devices, Inc., *AXI Interconnect v2.1 LogiCORE IP Product Guide*, PG059, May 2022. [Online]. Available: https://docs.amd.com/r/en-US/pg059-axi-interconnect

[4] Advanced Micro Devices, Inc., *Vivado Design Suite User Guide: Logic Simulation*, UG900 (v2022.2), 2022. [Online]. Available: https://docs.amd.com/r/en-US/ug900-vivado-logic-simulation

[5] Advanced Micro Devices, Inc., *Vivado Design Suite User Guide: Power Analysis and Optimization*, UG907 (v2022.2), 2022. [Online]. Available: https://docs.amd.com/r/en-US/ug907-vivado-power-analysis-optimization

[6] *IEEE Standard for Verilog Hardware Description Language*, IEEE Std 1364-2005, 2006.

[7] Xilinx, Inc., *Kintex-7 FPGAs Data Sheet: DC and AC Switching Characteristics*, DS182 (v2.17), May 2019. [Online]. Available: https://docs.amd.com/v/u/en-US/ds182_Kintex_7_Data_Sheet

[8] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.

[9] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.
