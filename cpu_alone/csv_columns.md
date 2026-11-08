# Columns of the CSV files of this folder

## `cpu_dram_case.csv`

`benchmark`, `case` (`cold` or `consume_cached`, see `README.md`), `what_is_measured`, `opt` (-O2 / -O3), `used_in_comparison`, `check` (result vs
`check.data`), `instructions`, `core_cycles`, `time_us`, `IPC` (instructions per cycle), `L1D_loads` /
`L1D_load_misses` / `L1D_stores` / `L1D_store_misses`, `L2_loads` / `L2_load_misses` / `L2_stores` / `L2_store_misses`,
`DRAM_reads` / `DRAM_writes` (64-byte lines), then power `P_dynamic_W`, `P_static_W`, `P_total_W`, then energy
`E_dynamic_uJ`, `E_static_uJ`, `E_total_uJ`, `E_dynamic_dram_uJ`, `E_static_dram_uJ` (DRAM part of the two before),
`technology_nm`, `vdd_V`, `frequency_GHz`, `data_files`.

`../soc/cpu_reads_result/cpu_reads_result.csv` has the same columns.

## `cpu_dram_case_end_to_end.csv` (-O3)

`benchmark`, `opt`, then three groups of time / total power / total energy:
`kernel_time_us`, `kernel_P_total_W`, `kernel_E_total_uJ` (case `cold`);
`read_result_time_us`, `read_result_P_total_W`, `read_result_E_total_uJ` (case `consume_cached`);
`end_to_end_time_us`, `end_to_end_P_total_W`, `end_to_end_E_total_uJ` (the sum of the two; power = energy / time).

## `cpu_dram_case_all_columns.csv`

The same rows with every column of the simulation output. Beyond the columns above:
- provenance: `number_format`, `soc_scenario`, `cache_state_at_roi_start`, `harness`, `data_sha1` (sha1 of the data
  files), `program_output` (the harness check line), `core_model`, `inst_mode_init`, `measured` (which region was used);
- time: `core_roi_time_us` (= `time_us`), `simout_time_us` (Sniper's global time, not used) [1], `cpiUnknown_us` and
  `core_roi_time_excl_unknown_us` (time Sniper books as unknown instructions, kept in the time);
- energy per McPAT component [2]: `dyn_<component>_uJ` and `static_<component>_uJ` for core (alu-complex, alu-fp,
  alu-int, ifetch, mem, other), dcache, icache, l2, l3 (0, no L3), noc, nuca and dram; `dynamic_total_uJ`,
  `static_total_uJ`, `total_uJ` (and the same without the unknown-instruction time, `*_excl_unknown_uJ`);
  `power_dynamic_W`, `power_static_W`, `power_total_W`; `static_mcpat_global_uJ` / `dynamic_mcpat_global_uJ` (McPAT
  energy over Sniper's global time, not used); `energy_source` (how the energy was obtained).

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
