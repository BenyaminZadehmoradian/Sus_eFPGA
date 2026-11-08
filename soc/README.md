# SoC side: CPU + FPGA, everything in DRAM

On the SoC the FPGA accelerator reads the inputs from DRAM and writes the result to DRAM; the CPU then reads the result
from DRAM before it can use it. The FPGA is an AMD Kintex-7 xc7k70tfbg676-1 (the designs are in `../fpga/`).

## Files

| file | content |
|---|---|
| `estimation_method_dram_case.md` | how every SoC number of the "everything in DRAM" scenario is estimated, step by step: memory latency from the CPU configuration, simulation of the accelerator and of the path to the processor, timing, power, energy, comparison with the CPU |
| `cpu_reads_result_from_dram.md` | the CPU's part of the SoC: reading the result from DRAM; method and results |
| `soc_cpu_reads_result.csv` | that measurement, one row per benchmark x compiler level (main columns, the same as `../cpu/cpu_dram_case.csv`; power before energy) |
| `soc_cpu_reads_result_all_columns.csv` | the same rows with every column of the simulation output |

The time, power and energy of the whole SoC per benchmark will be added here once every selected design
(`../fpga/selected_variants.csv`) has run through timing and power on xc7k70tfbg676-1.
