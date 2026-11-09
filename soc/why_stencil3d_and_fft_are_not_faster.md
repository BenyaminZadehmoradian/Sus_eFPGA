# Why stencil3d and fft are not faster than the CPU, and what could change it

> **Update 2026-11-09: stencil3d IS faster than the CPU with the fixed interface.** The analysis below was made with the
> earlier interface (AXI crossbar, 32 outstanding, IO = 8263 cycles). It found that the data movement, not the
> computation, was the problem; the fixed interface (no crossbar, `estimation_method_dram_case.md` §4–§5) moves the same
> data in 4158 cycles. [calculation] V801: (1953 + 4158) x 10 ns + 51.632 µs = 112.74 µs < 144.07 µs (CPU), 1.28 times
> faster, also in the simulation of the whole path (`fpga_designs/selected_variants.csv`). For fft nothing changes:
> its fastest design needs 169.13 µs already without any path, CPU 62.82 µs.

Rules of the project: the benchmark code, the wrapper, the FPGA (xc7k70tfbg676-1) and the path to the processor are
fixed; only the HLS directives (pragmas) of the computation may change. So only `T_compute` can change; the data
movement (IO) and the CPU reading the result stay as they are.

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

### What pragmas can still do for stencil3d [estimate]

Only the computation can change, so the target is: `T_compute` < (144.07 - 82.63 - 51.63) / 0.01 = 981 cycles
(today 1953). [calculation] Then the SoC is faster, but by at most 7 % (computation 0 cycles: 134.26 µs).

Where the 1953 cycles of V801 go, from the loop sizes of the code and the initiation intervals (II) of the HLS report
(`compute_loops_II` in `fpga_designs/dse/stencil3d_dse.csv`) [calculation]:

| loop of the code | what it does | iterations x II | cycles |
|---|---|---|---:|
| `height_bound_col` | copies the top and bottom planes | 32 x 2 | 64 |
| `col_bound_height` | copies two side planes | 30 x 2 | 60 |
| `row_bound_height` / `row_bound_col` | copies the other two side planes | 900 x 1 | 900 |
| `loop_height` / `loop_col` (2 columns per iteration) | the stencil itself | 450 x 2 | 900 |
| | | sum (+ pipeline start-up) | 1924 (measured 1953) |

- Half of the time is spent COPYING the border values (`row_bound_...`: 900 cycles, one border pair per cycle).
  None of the 255 designs of the search has a pragma on the three border loops: all pragmas were on the stencil loop.
- The stencil loop runs at II = 2: two columns every 2 cycles, limited by the number of reads per memory bank.

Pragma ideas, all within the rules:

| idea | pragmas | expected cycles |
|---|---|---:|
| copy several border pairs per cycle | `unroll` of `row_bound_col` (and of the other border loops) with `orig` / `sol` split into more banks (`cyclic` 64 or 128, so that neighbouring columns fall into different banks) | 900 -> about 110 to 225 |
| stencil loop at II = 1 | the same finer bank split, so that every read of a cycle hits a different bank | 900 -> about 450 |
| both | | about 600 to 700 in total |

With about 650 cycles: SoC = 6.5 + 82.63 + 51.63 = 140.8 µs, about 2 % faster than the CPU (144.07 µs). [estimate]
More banks need more block RAM (today 44 %), so whether such a design fits and meets 100 MHz has to be tried
(a new round of designs, then the usual checks).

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

**With the code unchanged and on this FPGA, no pragma can make fft faster than the CPU:**
- with block RAMs the limit is 3 cycles per butterfly (5 accesses, 2 ports): 154 µs, 2.5 times the whole CPU time;
- fewer cycles need every element in its own register: does not fit (253 % of the LUTs);
- and even that design, if it fitted, would take 66.62 µs > 62.82 µs.
