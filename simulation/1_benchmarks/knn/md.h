/*
Implemenataion based on:
A. Danalis, G. Marin, C. McCurdy, J. S. Meredith, P. C. Roth, K. Spafford, V. Tipparaju, and J. S. Vetter.
The scalable heterogeneous computing (shoc) benchmark suite.
In Proceedings of the 3rd Workshop on General-Purpose Computation on Graphics Processing Units, 2010.
*/
/* MachSuite md/knn header, fixed-point (Q) variant.
 * Changes against machsuite/md.h: TYPE double -> int32_t, lj1/lj2 as Q(FRC_Q) integers, the Q formats below.
 * Sizes, NL type and bench_args_t layout are upstream's.
 *
 * Range covered: the WHOLE input range of MachSuite generate.c, not only this input.data:
 *   positions in [0, domainEdge = 20]; any two atoms at least sqrt(van_der_Waals_thresh) = 1.049 apart.
 * Bounds:
 *   positions <= 20 * 2^POS_Q = 5.24e6 (int32); delx^2+dely^2+delz^2 <= 3 * (20 * 2^POS_Q)^2 = 8.2e13 (int64)
 *   numerator of r2inv = 2^(FRC_Q + 2*POS_Q) = 2^62 < 2^63 (this is what limits FRC_Q + 2*POS_Q to 62)
 *   r2inv <= 1/1.049^2 = 0.909, r6inv <= 0.751 -> every product below <= 7e15 (int64)
 *   one pair adds |1.5 d^-13 - 2 d^-7| <= 0.63 per component for d >= 1.049; 16 neighbours -> |force| <= 10.1
 *   -> force_x/y/z <= 10.1 * 2^26 = 6.8e8 < 2^31 (int32)
 */
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include "support.h"

#define TYPE int32_t
#define POS_Q 18   /* fractional bits of position_x/y/z */
#define FRC_Q 26   /* fractional bits of force_x/y/z and of r2inv, r6inv, potential, force */

// Problem Constants
#define nAtoms        256
#define maxNeighbors  16
// LJ coefficients (upstream 1.5 and 2.0, exact in Q(FRC_Q))
#define lj1           ((int64_t)3 << (FRC_Q - 1))
#define lj2           ((int64_t)2 << FRC_Q)

void md_kernel(TYPE force_x[nAtoms],
               TYPE force_y[nAtoms],
               TYPE force_z[nAtoms],
               TYPE position_x[nAtoms],
               TYPE position_y[nAtoms],
               TYPE position_z[nAtoms],
               int32_t NL[nAtoms*maxNeighbors]);
////////////////////////////////////////////////////////////////////////////////
// Test harness interface code.

struct bench_args_t {
  TYPE force_x[nAtoms];
  TYPE force_y[nAtoms];
  TYPE force_z[nAtoms];
  TYPE position_x[nAtoms];
  TYPE position_y[nAtoms];
  TYPE position_z[nAtoms];
  int32_t NL[nAtoms*maxNeighbors];
};
