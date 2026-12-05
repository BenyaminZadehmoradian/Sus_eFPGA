/*
Implemenataion based on:
A. Danalis, G. Marin, C. McCurdy, J. S. Meredith, P. C. Roth, K. Spafford, V. Tipparaju, and J. S. Vetter.
The scalable heterogeneous computing (shoc) benchmark suite.
In Proceedings of the 3rd Workshop on General-Purpose Computation on Graphics Processing Units, 2010.
*/

#include "md.h"

/* MachSuite md/knn, fixed-point int32 variant. Loop nest, labels and the order of operations are upstream's.
 * Changes: int64 locals, 1.0/x -> (1 << (FRC_Q + 2*POS_Q)) / x, and a shift back to Q after every multiply
 * (arithmetic shift = truncation toward -inf). A zero distance (two atoms at one point) would be a division by
 * zero in upstream as well; it is skipped here instead of trapping. */
void md_kernel(TYPE force_x[nAtoms],
               TYPE force_y[nAtoms],
               TYPE force_z[nAtoms],
               TYPE position_x[nAtoms],
               TYPE position_y[nAtoms],
               TYPE position_z[nAtoms],
               int32_t NL[nAtoms*maxNeighbors])
{
    int64_t delx, dely, delz, r2inv, den;
    int64_t r6inv, potential, force, j_x, j_y, j_z;
    int64_t i_x, i_y, i_z, fx, fy, fz;

    int32_t i, j, jidx;

loop_i : for (i = 0; i < nAtoms; i++){
             i_x = position_x[i];
             i_y = position_y[i];
             i_z = position_z[i];
             fx = 0;
             fy = 0;
             fz = 0;
loop_j : for( j = 0; j < maxNeighbors; j++){
             // Get neighbor
             jidx = NL[i*maxNeighbors + j];
             // Look up x,y,z positions
             j_x = position_x[jidx];
             j_y = position_y[jidx];
             j_z = position_z[jidx];
             // Calc distance
             delx = i_x - j_x;                                        // Q(POS_Q)
             dely = i_y - j_y;
             delz = i_z - j_z;
             den = delx*delx + dely*dely + delz*delz;                 // Q(2*POS_Q)
             if (den == 0) continue;
             r2inv = ((int64_t)1 << (FRC_Q + 2*POS_Q)) / den;          // Q(FRC_Q)
             // Assume no cutoff and aways account for all nodes in area
             r6inv = (((r2inv * r2inv) >> FRC_Q) * r2inv) >> FRC_Q;
             potential = (r6inv*(((lj1*r6inv) >> FRC_Q) - lj2)) >> FRC_Q;
             // Sum changes in force
             force = (r2inv*potential) >> FRC_Q;
             fx += (delx * force) >> POS_Q;                           // Q(FRC_Q)
             fy += (dely * force) >> POS_Q;
             fz += (delz * force) >> POS_Q;
         }
         //Update forces after all neighbors accounted for.
         force_x[i] = (TYPE)fx;
         force_y[i] = (TYPE)fy;
         force_z[i] = (TYPE)fz;
         }
}
