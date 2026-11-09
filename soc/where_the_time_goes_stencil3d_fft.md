# Where the time goes: stencil3d (now faster than the CPU) and fft (not faster)

Scenario: everything in DRAM; FPGA xc7k70tfbg676-1 at 100 MHz with the fixed interface (`estimation_method_dram_case.md`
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

| | stencil3d | fft |
|---|---:|---:|
| data read by the FPGA (64-byte lines) | 1025 (orig 1024 + coefficients 1) | 192 (real, img 128 + twiddles 64) |
| data written by the FPGA (lines) | 1024 | 128 |
| design | V801 (fastest accepted by Vivado) | V1114 (fastest eligible) |
| computation `T_compute` | 1953 cycles = 19.53 µs | 15447 cycles = 154.47 µs |
| moving the data (IO) | 4158 cycles = 41.58 µs (whole path, fixed interface) | not simulated with the path (the computation alone already loses) |
| CPU reads the result from DRAM | 51.63 µs | 6.69 µs |
| **SoC total** | **112.74 µs** (simulated with the whole path: 61.11 + 51.63) | **more than 161.16 µs** (154.47 + 6.69) |
| CPU alone: kernel + reading the result | 116.55 + 27.52 = **144.07 µs** | 59.60 + 3.23 = **62.82 µs** |
| SoC / CPU alone | 0.78 (1.28 times faster) | more than 2.57 |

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

## 3. fft: the computation decides it

- The kernel is 10 stages of 512 butterflies = 5120 butterflies. The best design needs 15447 cycles = 3.02 cycles per
  butterfly; the CPU kernel takes 59.60 µs / 5120 = 11.6 ns per butterfly, the FPGA 30.2 ns. [calculation]
- The computation alone (154.47 µs) is already 2.5 times the whole CPU time (62.82 µs). Reading the result (6.69 µs)
  is small, and moving the data is small too (its lower bound, without the path to the processor, is 796 cycles =
  7.96 µs, measured with the earlier interface).
- To win, the computation must fit in 62.82 - 7.96 - 6.69 = 48.17 µs = 4817 cycles, i.e. less than 0.94 cycles per
  butterfly: more than one butterfly every cycle. [calculation]
- Why 3 cycles per butterfly: in the code every butterfly reads `real[even]`, `real[odd]` and writes `real[odd]`,
  `real[even]` and, for most butterflies, `real[odd]` a second time (the twiddle step): 2 reads + 3 writes on the same
  array (the same for `img`). A block RAM has 2 ports, so ceil(5 / 2) = 3 cycles. Splitting the array into banks
  (cyclic partition) does not help, because which bank holds `even` and `odd` depends on `span`, which changes every
  stage; unrolling 2 butterflies doubled the cycles instead. [calculation] (The fft twiddles are -1, 0, 1 in the
  integer version, so the multiplications are cheap: the limit is the memory ports, not the arithmetic.)
- The only design that reaches 1 cycle per butterfly with the unchanged code keeps every array element in its own
  register (complete partition): V1126, 5197 cycles, but 253 % of the LUTs of this FPGA. Even that one would need
  5197 + 796 = 5993 cycles + 6.69 µs = 66.62 µs > 62.82 µs. [calculation]

**With the code unchanged and on this FPGA, no pragma can make fft faster than the CPU:**
- with block RAMs the limit is 3 cycles per butterfly (5 accesses, 2 ports): 154.47 µs, 2.5 times the whole CPU time;
- fewer cycles need every element in its own register: does not fit (253 % of the LUTs);
- and even that design, if it fitted, would take 66.62 µs > 62.82 µs.
