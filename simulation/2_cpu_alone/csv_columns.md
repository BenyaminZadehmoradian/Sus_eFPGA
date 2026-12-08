# Columns of the CSV files of this folder

## `data/cpu_dram_case.csv`

The short table (since 2026-12-08; every column is in `data/cpu_dram_case_detail.csv`, see below):
`benchmark`, `case` (`cold` or `consume_cached`, see `README.md`), `what_is_measured`, `opt` (always -O3), `used_in_comparison`, `check` (result vs
`check.data`), `instructions`, `core_cycles`, `time_us`, `DRAM_reads` / `DRAM_writes` (64-byte lines), then the power and
energy columns below. The cache counts (`IPC`, `L1D_*`, `L2_*`), `technology_nm`, `vdd_V`, `frequency_GHz` and the data
files are in the detailed table under their simulator names.

Every power / energy column says whether it is dynamic (`dyn`), static (`static`, leakage) or both (`total` = dyn + static)
and which part it belongs to. `cpu` = the whole CPU system: core, L1 instruction and data caches, L2, on-chip network and
DRAM (`time_power_energy_method.md`).

| column | part | dynamic / static |
|---|---|---|
| `P_cpu_dyn_W`, `E_cpu_dyn_uJ` | whole CPU system | dynamic |
| `P_cpu_static_W`, `E_cpu_static_uJ` | whole CPU system | static |
| `P_cpu_total_W`, `E_cpu_total_uJ` | whole CPU system | dynamic + static |
| `E_dram_dyn_uJ` | DRAM only (already inside `E_cpu_dyn_uJ`) | dynamic |
| `E_dram_static_uJ` | DRAM only (already inside `E_cpu_static_uJ`) | static |

Power = energy / `time_us`.

`../4_soc/data/cpu_reads_result.csv` has the same columns.

## `data/cpu_dram_case_end_to_end.csv` (-O3)

`benchmark`, `opt`, then three groups of time / power / energy of the whole CPU system (`cpu_total` = dynamic + static):
`kernel_time_us`, `kernel_P_cpu_total_W`, `kernel_E_cpu_total_uJ` (case `cold`);
`read_result_time_us`, `read_result_P_cpu_total_W`, `read_result_E_cpu_total_uJ` (case `consume_cached`);
`end_to_end_time_us`, `end_to_end_P_cpu_total_W`, `end_to_end_E_cpu_total_uJ` (the sum of the two; power = energy / time).

## `data/cpu_dram_case_detail.csv`

The same rows with every column of the simulation output (simulator names: `core_roi_time_us` = `time_us`,
`power_*_W`, `dynamic_total_uJ`, `static_total_uJ`, `total_uJ`, `dyn_dram_uJ`, `static_dram_uJ`; `IPC`, `L1D_*`, `L2_*` as in the short table before 2026-12-08). Beyond the columns above:
- provenance: `number_format`, `cache_state_at_roi_start`, `harness`, `data_sha1` (sha1 of the data
  files), `program_output` (the harness check line), `core_model`, `inst_mode_init`, `measured` (which region was used);
- time: `core_roi_time_us` (= `time_us`), `simout_time_us` (Sniper's global time, not used) [1], `cpiUnknown_us` and
  `core_roi_time_excl_unknown_us` (time Sniper books as unknown instructions, kept in the time);
- energy per McPAT component [2]: `dyn_<component>_uJ` and `static_<component>_uJ` for core (alu-complex, alu-fp,
  alu-int, ifetch, mem, other), dcache, icache, l2, l3 (0, no L3), noc, nuca and dram; `dynamic_total_uJ`,
  `static_total_uJ`, `total_uJ` (= `E_cpu_dyn_uJ`, `E_cpu_static_uJ`, `E_cpu_total_uJ` above; and the same without the
  unknown-instruction time, `*_excl_unknown_uJ`); `power_dynamic_W`, `power_static_W`, `power_total_W` (= `P_cpu_dyn_W`,
  `P_cpu_static_W`, `P_cpu_total_W`; this file keeps the raw column names of the simulation output); `static_mcpat_global_uJ` / `dynamic_mcpat_global_uJ` (McPAT
  energy over Sniper's global time, not used); `energy_source` (how the energy was obtained).

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
