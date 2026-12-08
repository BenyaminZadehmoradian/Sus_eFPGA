# FPGA side: from the C kernel to the routed accelerator

AMD Kintex-7 **xc7k70tfbg676-1**, accelerator clock 100 MHz, AMD Vitis HLS and Vivado 2025.2.1. Three steps, one folder
each, in the order of the work:

| folder | what | main file |
|---|---|---|
| `interface/` | the top code that connects each kernel to memory (wrapper `accel_top` + test bench), the same interface for every benchmark | `interface/<benchmark>/src/accel_top.cpp` |
| `design_space/` | every design tried (HLS directives, correctness checks, cycles, resources) and the designs selected from them | `design_space/data/dse/<benchmark>/`, `design_space/data/selected_variants_detail.csv` |
| `implementation/` | the designs placed and routed on the FPGA: timing, resources, power, energy, output checks | `implementation/data/implementation_results_detail.csv` |

```
3_fpga/
  interface/          wrapper + test bench per benchmark
  design_space/       design search and selected designs
    data/
  implementation/     routed designs: timing, resources, power
    data/
```

The kernels and their data are in `../1_benchmarks/`; how the FPGA is joined to the CPU (memory latencies, path to the
processor, energy of the whole SoC) is in `../4_soc/`.
