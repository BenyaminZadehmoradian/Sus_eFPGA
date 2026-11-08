# How time, power and energy of the CPU are obtained

- **Time** (`time_us`): core cycles of the marked region / 2 GHz.
- **Power:** McPAT, run by Sniper's own `tools/mcpat.py` on the statistics of the marked region, at 28 nm / 1.0 V / 2 GHz.
  It gives, per component, the **dynamic power** (switching while the region runs, from the activity counts: instructions,
  cache and DRAM accesses) and the **static power** (leakage: subthreshold leakage with power gating + gate leakage).
  `P_dynamic_W`, `P_static_W`, `P_total_W` = energy / time over all components.
- **Energy** = power x time of the region, for the whole CPU system: core (integer ALU, instruction fetch, memory unit,
  other), L1 instruction and data caches, L2, the on-chip network and DRAM. `E_dynamic_uJ` + `E_static_uJ` = `E_total_uJ`.
  The energy of every component is in `cpu_dram_case_all_columns.csv` (`dyn_*`, `static_*`).
- **DRAM energy** comes from the fork's own DRAM model (`tools/mcpat.py`, `compute_dram_power_svr`):
  `energy_reads = nread * 8 * 1e-12 * 512 #8 pJ / bit * 512 bit / cache-line` and `static_power = 0.5`, i.e. 4.096 nJ
  per 64-byte line read or written (`E_dynamic_dram_uJ`) and 0.5 W static (`E_static_dram_uJ` = 0.5 W x time). These
  constants are model numbers of the simulator (its code says they are extrapolated from 2 pJ/bit at 18 nm), not a
  datasheet value. Check, gemm `cold` (-O2 and -O3 give the same numbers here): 774 DRAM reads x 4.096 nJ = 3.170 µJ = `E_dynamic_dram_uJ`; 0.5 W x 811.579 µs =
  405.79 µJ = `E_static_dram_uJ`.
- The static energy is large because it grows with time for the whole system, DRAM included (gemm `cold`: 697.7 of
  1180.0 µJ, of which 405.8 µJ is DRAM). The project compares CPU and FPGA on dynamic energy and, separately, on total
  energy; both columns are given.

The simulated CPU and the 28 nm / 1.0 V setting: `cpu_model_and_technology.md`.
