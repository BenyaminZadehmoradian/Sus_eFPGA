# Why stencil3d and fft are not faster than the CPU, and what could change it

Scenario: everything in DRAM; FPGA xc7k70tfbg676-1 at 100 MHz; CPU times -O3. Tags: [calculation] = arithmetic on the
numbers of this repository; [estimate] = a what-if number, not simulated.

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
| best design (eligible, accepted by Vivado / fastest eligible) | V801 | V1114 |
| computation `T_compute` | 1953 cycles = 19.53 µs | 15447 cycles = 154.47 µs |
| moving the data (IO) | 8263 cycles = 82.63 µs (stage 2, whole path) | 796 cycles = 7.96 µs (stage 1, without the path: a lower bound) |
| CPU reads the result from DRAM | 51.63 µs | 6.69 µs |
| **SoC total** | **153.79 µs** | **at least 169.13 µs** |
| CPU alone: kernel + reading the result | 116.55 + 27.52 = **144.07 µs** | 59.60 + 3.23 = **62.82 µs** |
| SoC / CPU alone | 1.07 (7 % slower) | 2.69 (169 % slower) |

[calculation] SoC = `T_compute` x 10 ns + IO x 10 ns + CPU reading from DRAM, e.g. stencil3d
19.53 + 82.63 + 51.63 = 153.79 µs.

Share of each part in the SoC time:

| | computation | moving the data | CPU reads from DRAM |
|---|---:|---:|---:|
| stencil3d | 13 % | 54 % | 34 % |
| fft | 91 % | 5 % | 4 % |

**stencil3d is limited by moving data; fft is limited by computation.**

## 2. stencil3d: the data movement

- The computation is already fast: 19.53 µs, 6 times faster than the CPU kernel (116.55 µs). [calculation]
- But the SoC moves the data three times: the FPGA reads 1025 lines from DRAM, writes 1024 lines to DRAM, and the CPU
  then reads the 1024 lines again from DRAM. The CPU alone reads the inputs once and keeps the result in its cache.
- Even with a computation of 0 cycles the SoC would take 82.63 + 51.63 = 134.26 µs, only 9.81 µs less than the CPU.
  [calculation]
- Moving the data is about twice as slow as the port allows. The AXI port carries 32 bytes per cycle at 100 MHz, so one
  64-byte line needs at least 2 cycles: (1025 + 1024) x 2 = 4098 cycles; measured 8263 cycles = 2.02 times that.
  [calculation] A measurement of the path on another benchmark (knn, same path, same scenario) showed that the AXI
  crossbar passes one read request only every 3 cycles, and that the crossbar is about 89 % of the cycles the path
  adds; the split of the 8263 cycles of stencil3d into read and write has not been measured yet.
- Reading the result from DRAM costs the CPU 51.63 µs for 1026 DRAM reads, against 27.52 µs from its cache.
  [calculation] 24.11 µs of the gap to the CPU alone comes only from the result being in DRAM instead of the cache.

### What could make stencil3d faster [estimate]

| change | SoC time | vs CPU 144.07 µs | what it needs |
|---|---:|---:|---|
| none (today) | 153.79 µs | 7 % slower | |
| move data at the port speed (2 cycles per line): IO 4098 cycles | 19.53 + 40.98 + 51.63 = 112.14 µs | 1.28 x faster | a path without the 3-cycle crossbar gap (one accelerator needs no arbiter) |
| write the result into the CPU's L2 (ACP stash) instead of DRAM, so the CPU reads it from its cache | 19.53 + 82.63 + 27.52 = 129.68 µs | 1.11 x faster | ACP "WriteUniqueFullStash" (supported by the processor); the result (64 KiB) fits the 512 KiB L2. It is a different scenario: the result does not go to DRAM |
| overlap reading, computing and writing (a stencil can start as soon as its first planes have arrived) | about 82.63 + 51.63 = 134.26 µs when the computation is fully hidden | 1.07 x faster | a new wrapper with streaming between the three steps (the kernel itself unchanged) |
| port speed + stash | 19.53 + 40.98 + 27.52 = 88.03 µs | 1.64 x faster | both of the first two |

The faster computation alone cannot help: even a computation of 0 cycles leaves the SoC only 7 % faster.

## 3. fft: the computation

- The kernel is 10 stages of 512 butterflies = 5120 butterflies. The best design needs 15447 cycles = 3.02 cycles per
  butterfly; the CPU kernel takes 59.60 µs / 5120 = 11.6 ns per butterfly, the FPGA 30.2 ns. [calculation]
- The computation alone (154.47 µs) is already 2.5 times the whole CPU time (62.82 µs). Moving the data (7.96 µs) and
  reading the result (6.69 µs) are small.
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

**With the unchanged code, no design of fft at 100 MHz is faster than the CPU on any FPGA**: one butterfly per cycle
is the best the code allows, and 5120 cycles are already too many.

### What could make fft faster [estimate]

| change | computation | SoC time | what it needs |
|---|---:|---:|---|
| complete partition + 2 butterflies per cycle | about 2600 cycles = 26 µs | about 26 + 8 + 7 = 41 µs (1.5 x faster) | about twice the LUTs of V1126 (about 190 000 LUTs): only the largest Kintex-7 parts (xc7k325t, xc7k410t), not xc7k70t |
| change the code: each stage reads its data from one buffer and writes to another, with the two halves of every butterfly always in different banks (the usual hardware FFT structure) | 2 or more butterflies per cycle with block RAMs | depends on the number of butterflies per cycle | a new version of the kernel (a separate study; the benchmark code here stays unchanged) |
| write `real[odd]` and `img[odd]` once instead of twice | 2 cycles per butterfly = 102 µs | still slower than the CPU | a code change, and not enough alone |
| twiddles stored inside the FPGA (ROM) | unchanged | IO about 64 lines smaller | only the data movement changes; the computation is the limit |
| higher clock | | | about 320 MHz would be needed for the 3-cycle design; not realistic for this logic on a 28 nm FPGA |
