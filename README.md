# Sus_eFPGA

Research results of the eFPGA-CPU project: the same integer benchmarks run on a CPU alone and on a CPU + FPGA SoC,
compared in time, power and energy.

| folder | content |
|---|---|
| `benchmarks/` | the eight integer kernels and their input / expected-output data (README: what LIM is, every file, input-range coverage) |
| `cpu/` | the CPU-alone simulation (Sniper + McPAT) for the case "everything in DRAM": method, 28 nm / 1.0 V choice, time, power, energy, CSV results |
| `soc/` | the CPU + FPGA SoC, everything in DRAM; for now the CPU's part: reading the result the FPGA wrote to DRAM |
