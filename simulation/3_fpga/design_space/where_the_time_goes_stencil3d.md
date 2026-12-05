# Where the time goes: stencil3d (now faster than the CPU)

Memory case: everything in DRAM; FPGA xc7k70tfbg676-1 at 100 MHz with the fixed interface (`../../4_soc/estimation_method_dram_case.md`
§4–§5: no crossbar, 16 outstanding reads and writes); CPU times -O3. Tags: [calculation] = arithmetic on the numbers of
this repository.

Rules of the project: the benchmark code, the wrapper, the FPGA and the path to the processor are fixed; only the HLS
directives (pragmas) of the computation may change. So only `T_compute` can change; the data movement (IO) and the CPU
reading the result stay as they are.

The SoC time has three parts, and the CPU alone two:

```
SoC       = computation on the FPGA  +  moving the data (IO: DRAM -> FPGA -> DRAM)  +  CPU reads the result from DRAM
CPU alone = kernel (inputs from DRAM)                                                +  CPU reads the result from its cache
```

## 1. The numbers

| | stencil3d |
|---|---:|
| data read by the FPGA (64-byte lines) | 1025 (orig 1024 + coefficients 1) |
| data written by the FPGA (lines) | 1024 |
| design | V801 (fastest accepted by Vivado) |
| computation `T_compute` | 1953 cycles = 19.53 µs |
| moving the data (IO) | 4158 cycles = 41.58 µs (whole path, fixed interface) |
| CPU reads the result from DRAM | 51.63 µs |
| **SoC total** | **112.74 µs** (simulated with the whole path: 61.11 + 51.63) |
| CPU alone: kernel + reading the result | 116.55 + 27.52 = **144.07 µs** |
| SoC / CPU alone | 0.78 (1.28 times faster) |

[calculation] SoC = `T_compute` x 10 ns + IO x 10 ns + CPU reading from DRAM, e.g. stencil3d 19.53 + 41.58 + 51.63 =
112.74 µs.

## 2. stencil3d: the data movement decided it

- The computation is fast: 19.53 µs, 6 times faster than the CPU kernel (116.55 µs). [calculation]
- The SoC moves the data three times: the FPGA reads 1025 lines from DRAM, writes 1024 lines to DRAM, and the CPU then
  reads the 1024 lines again from DRAM. The CPU alone reads the inputs once and keeps the result in its cache.
- Share of each part in the SoC time: computation 17 %, moving the data 37 %, CPU reading from DRAM 46 %. [calculation]
- With the earlier interface (an AXI crossbar between the two ports and the processor, 32 outstanding) the same data
  needed 8263 cycles, and the SoC (153.79 µs) was 7 % slower than the CPU. The crossbar accepts a new request from the
  same port only every 3 cycles (AMD PG059: "Each arbitration also causes 2 bubble cycles, resulting in 3 cycles
  (minimum) between successive arbitrations by the same SI slot."), and the transactions here are 2 data beats. The
  read port only reads and the write port only writes, so the fixed interface joins them with wires instead; moving
  the data now takes 4158 cycles, about half. The lower limit is (1025 + 1024) x 2 = 4098 cycles (32 bytes per cycle,
  2 cycles per 64-byte line). [calculation]
- Even with a computation of 0 cycles the SoC would take 41.58 + 51.63 = 93.21 µs, so the computation can still save
  at most 19.53 µs. [calculation]
