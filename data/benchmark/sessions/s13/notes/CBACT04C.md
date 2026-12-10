# CBACT04C

Two defects against interest-base (ceiling = adjusted outstanding x 1.25%, cent rounded up):

1. Line 465 divides balance x annual rate by **1199**, not 1200. 1199.00 outstanding -> 15.00 interest, ceiling 14.99 (proven). 10000.00 -> 125.10 vs 125.00.
2. Payments category carries a 0% rate (line 214 skips it), so payments never reduce the interest base. 1000 outstanding, 1000 paid -> 12.51 interest, ceiling 0.00; 1000/400 -> 12.51 vs 7.50.

The prove tool returned only one finding per call; the run outputs above show the others break the ceiling too.
Runs used: 5 distinct inputs. Error/abend branches (file status failures) cannot be reached from rule inputs.
