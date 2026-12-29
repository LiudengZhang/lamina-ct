# Automatic repair · evaluation plan

Both extensions were tuned on previously inspected data. All 90 earlier patches, including the original 57 used for the interactive tool, count as development examples here. The new [22 locations](NEW_REGIONS.md) and [solver hashes](../results/auto.sha256) were fixed before evaluating these methods on them. These are local records rather than an external preregistration.

- **Primary comparison.** Does one residual registration step (Polish) improve the unassisted Adaptive trace? Report the mean paired score change over all 22 gaps. Compare with Papyrus Fill CT and v1 as well.
- **Secondary comparison.** Does geometric blending of Adaptive and Papyrus Fill CT improve on both inputs and their simple arithmetic mean?
- **Measurements.** Use all 1,600 hidden vertices per site, the existing forward normal score, equal case weights and no manual or simulated marks. Retain every case, including any Papyrus Fill warnings. Report group means, signs of paired changes, and counts with more than 10% of vertices uncovered or past the cutoff. Record the largest gain and loss for each method. Chart areas can differ and cases need not be statistically independent.
- **Scope.** These are new regions on familiar scans. The two automatic additions are optional. An increase on these cases cannot by itself establish better legibility or reliable human annotation.
