# SoC side: CPU + FPGA accelerator, everything in DRAM

The second system of the comparison: the same Arm CPU (`../2_cpu_alone/`) with an FPGA accelerator (AMD Kintex-7
xc7k70tfbg676-1) connected to the processor's coherent port (ACP). The FPGA reads the inputs from DRAM, computes, and
writes the result to DRAM; the CPU then reads the result from DRAM.

## What is in this folder

| path | content | read it for |
|---|---|---|
| `estimation_method_dram_case.md` | how every SoC number is estimated, step by step: memory latency from the CPU configuration, simulation of the accelerator and of the path to the processor, timing, power, energy, comparison with the CPU | the method |
| `worked_example.md` | one design (gemm V144) followed through every step with the exact commands, and what changes for another benchmark or design | how a result is made |
| `cpu_reads_result.md` | the CPU's part of the SoC: reading the result from DRAM (Sniper simulation [1]; method and results) | the cost after the FPGA has finished |
| `data/cpu_reads_result.csv`, `data/cpu_reads_result_detail.csv` | the results of that measurement (main columns / every column) | |
| `data/stall_R-U__W-full-U-dw.json` | the memory latencies of this case for the Vitis HLS co-simulation: read 6 cycles, write 6 cycles at 100 MHz | |
| `rtl/` | our own Verilog: the SoC-path testbench, the memory model at the ACP port (6 / 6 clocks), the ACE5-Lite adapter and its unit test (`rtl/README.md`) | where the SoC times are simulated |

```
4_soc/
  README.md
  estimation_method_dram_case.md   the method
  rtl/                             our own Verilog (testbench, memory model, adapter)
  worked_example.md                one design, every step
  cpu_reads_result.md              CPU reads the result from DRAM
  data/                            its CSVs + the memory-latency file
```

The other parts of the SoC are in their own folders: the FPGA designs in `../3_fpga/` (wrapper, design search,
routed designs with timing, power and energy) and the carbon footprint in `../5_sustainability/`.

## How the parts add up

```
SoC time      = FPGA computation + moving the data through the path (../3_fpga/)  +  CPU reads the result (cpu_reads_result.md)
CPU alone     = kernel with cold caches + CPU reads the result from its cache        (../2_cpu_alone/)
```

Time, power and energy of every selected design that has run through timing and power on xc7k70tfbg676-1 are in
`../3_fpga/implementation/data/implementation_results_detail.csv`; designs still running are marked "in progress" in
`../3_fpga/design_space/data/selected_variants_detail.csv`.

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.
