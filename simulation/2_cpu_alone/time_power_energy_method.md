# How time, power and energy of the CPU are obtained

- **Time** (`time_us`): core cycles of the marked region / 2 GHz.
- **Power:** McPAT [1], run by Sniper's own [2] `tools/mcpat.py` on the statistics of the marked region, at 28 nm / 1.0 V / 2 GHz. McPAT has no 28 nm data: it interpolates linearly between its 32 nm (weight 0.6) and 22 nm (weight 0.4) tables, after rescaling each node to 1.0 V (`cpu_model_and_technology.md`, section "How McPAT estimates 28 nm and 1.0 V").
  It gives, per component, the **dynamic power** (switching while the region runs, from the activity counts: instructions,
  cache and DRAM accesses) and the **static power** (leakage: subthreshold leakage with power gating + gate leakage).
  `P_cpu_dyn_W`, `P_cpu_static_W`, `P_cpu_total_W` = energy / time over all components.
- **Energy** = power x time of the region, for the whole CPU system: core (integer ALU, instruction fetch, memory unit,
  other), L1 instruction and data caches, L2, the on-chip network and DRAM. `E_cpu_dyn_uJ` + `E_cpu_static_uJ` = `E_cpu_total_uJ`.
  The energy of every component is in `data/cpu_dram_case_all_columns.csv` (`dyn_*`, `static_*`).
- **DRAM energy** comes from the fork's own DRAM model (`tools/mcpat.py`, `compute_dram_power_svr`):
  `energy_reads = nread * 8 * 1e-12 * 512 #8 pJ / bit * 512 bit / cache-line` and `static_power = 0.5`, i.e. 4.096 nJ
  per 64-byte line read or written (`E_dram_dyn_uJ`) and 0.5 W static (`E_dram_static_uJ` = 0.5 W x time). These
  constants are model numbers of the simulator (its code says they are extrapolated from 2 pJ/bit at 18 nm), not a
  datasheet value. Check, gemm `cold` (-O2 and -O3 give the same numbers here): 775 DRAM reads x 4.096 nJ ≈ 3.17 µJ (`E_dram_dyn_uJ` 3.1747); 0.5 W x 811.579 µs =
  405.79 µJ = `E_dram_static_uJ`.
- The static energy is large because it grows with time for the whole system, DRAM included (gemm `cold`: 697.7 of
  1180.0 µJ, of which 405.8 µJ is DRAM). The project compares CPU and FPGA on dynamic energy and, separately, on total
  energy; both columns are given.

The simulated CPU and the 28 nm / 1.0 V setting: `cpu_model_and_technology.md`.

## References

[1] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.

[2] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.
