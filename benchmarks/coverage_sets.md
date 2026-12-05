# The `cover/` folders: extra data sets so that every input value is tested

**The problem.** An input array has a fixed number of places, and the range of allowed values can be larger than that.
Example, gemm: every input may be any whole number from -5,792 to 5,792, which is 11,585 different values, but the two
input matrices together have only 64 x 64 x 2 = 8,192 places. One run therefore cannot contain every allowed value.

**The solution.** The values are split over several data sets:
- the **main set** is `input.data` in the benchmark folder itself (for gemm: 8,192 different values of the 11,585);
- the **extra sets** are `cover/set_1/`, `cover/set_2/`, ... (for gemm one extra set with the 3,393 values that did not
  fit, filled up with values from the main set).

All sets together contain every allowed value at least once. Running the kernel on every set therefore tests it on
every possible input value.

| folder | sets needed (main + extra) | extra sets in `cover/` |
|---|---:|---|
| `gemm`, `gemm_blocked` | 2 | `set_1` |
| `stencil2d` | 4 | `set_1` .. `set_3` |
| `aes` | 6 | `set_1` .. `set_5` |

Each extra set has the same four files as the main set (`input.data`, `check.data`, `ref.data`, `report.txt`).

**What they are used for.** Only to check that the output is correct: on every set the kernel output must equal that
set's `check.data` exactly (done for every set, every one correct). Time, power and energy are measured with the main
set only: in this model the time does not depend on the values, and a full simulation of every set would cost many
times more.

**Why knn has no `cover/` folder (since 2026-12-03).** knn is now the fixed-point version (`README.md`): its positions are
any 18-fractional-bit value of MachSuite's range [0, 20], 5,242,881 values for 768 places; the main set draws them
evenly over the whole range, with MachSuite's rule that two atoms are at least 1.049 apart (`report.txt`).

**Why stencil3d and viterbi have no `cover/` folder.** Their range has millions of values (stencil3d 357,913,941,
viterbi costs 15,339,169) for a few thousand places; covering it would need at least 21,846 and 1,858 sets. There the main set is spread evenly over the whole range and always contains both ends. (The viterbi observations,
64 token numbers in 140 places, are all in the main set.)

## How much of the range each data set covers

The inputs are spread over `[-LIM, LIM]` as much as the array sizes allow (`common/fullrange.h`, `fr_cover`): no value
is repeated inside a data set, both ends `-LIM` and `LIM` are always in the main set, and where the range is small enough,
several sets are made that together hold every value of the range (a random order of all values of the range, cut into
pieces of one set's size). Where it is too large, the range is cut into as many equal pieces as there are input values
and one value is drawn in each piece. Counted on the files:

| folder | input values per set | values in the range | main set: different values | sets | all sets together |
|---|---:|---:|---:|---:|---:|
| `gemm`, `gemm_blocked` | 8192 | 11,585 | 8192 (70.71 %) | 2 | 100 % |
| `stencil2d` | 8201 | 30,893 | 8201 (26.55 %) | 4 | 100 % |
| `aes` | 48 bytes | 256 | 48 (18.75 %) | 6 | 100 % |
| `viterbi` obs | 140 | 64 | 64 (100 %) | 1 | 100 % |
| `viterbi` init, transition, emission | 8256 | 15,339,169 | 8256 (0.054 %) | 1 | 0.054 % |
| `stencil3d` | 16,384 | 357,913,941 | 16,384 (0.0046 %) | 1 | 0.0046 % |

Covering stencil3d and the viterbi costs completely would need at least 21,846 and 1,858 data sets (values in the range / input values per set, rounded up).

The range itself (`LIM`) is explained in `input_range_LIM.md`.
