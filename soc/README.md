# SoC side: CPU + FPGA accelerator, everything in DRAM

The second system of the comparison: the same Arm CPU (`../cpu_alone/`) with an FPGA accelerator (AMD Kintex-7
xc7k70tfbg676-1) connected to the processor's coherent port (ACP). The FPGA reads the inputs from DRAM, computes, and
writes the result to DRAM; the CPU then reads the result from DRAM.

## What is in this folder

| path | content | read it for |
|---|---|---|
| `estimation_method_dram_case.md` | how every SoC number is estimated, step by step: memory latency from the CPU configuration, simulation of the accelerator and of the path to the processor, timing, power, energy, comparison with the CPU | the method |
| `worked_example.md` | one design (gemm V144) followed through every step with the exact commands, and what changes for another benchmark or design | how a result is made |
| `accelerator_wrapper/` | the accelerator wrapper (`src/`) and test bench (`tb/`) of each benchmark for Vitis HLS, and the memory-latency file of this case | rebuilding a design |
| `fpga_designs/` | the accelerator designs of every benchmark: the whole design-space search (`dse/<benchmark>_dse.csv`), the selected designs (`selected_variants.csv`), column guides, status per benchmark | which design, how fast, how large |
| `cpu_reads_result/` | the CPU's part of the SoC: reading the result from DRAM (Sniper simulation [1]; method, results, CSV) | the cost after the FPGA has finished |
| `sustainability/` | normalised carbon footprint (area + energy) of every selected design run so far, its implementation and power results (ONE SAIF of the whole run), and the NCF figures | is CPU + FPGA greener, and what each design costs |
| `where_the_time_goes_stencil3d_fft.md` | where the time of stencil3d (faster than the CPU only since the fixed interface) and fft (no design faster) goes | the two edge cases |

## How the parts add up

```
SoC time      = FPGA computation + moving the data through the path (fpga_designs/)  +  CPU reads the result (cpu_reads_result/)
CPU alone     = kernel with cold caches + CPU reads the result from its cache        (../cpu_alone/)
```

Time, power and energy of every selected design that has run through timing and power on xc7k70tfbg676-1 are in
`sustainability/implementation_results.csv`; designs still running are marked "in progress" in
`fpga_designs/selected_variants.csv`.

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.
