# A second panel after seeing the small-hole comparison

In the 12 published PHerc0139 holes, one full CT registration step reduced large errors overall but lost over three score points on w057 L1. That pattern suggested damping the step. We examined **one midpoint** between the Adaptive and Polish target coordinates, giving 96.58 instead of 95.61 on these same 12 examples. We also inspected earlier Lamina panels. None of those comparisons constitutes an independent test of this idea.

Before running a second set of predictions we fixed the following design.

- Use 12 new positions on the same four registered PHerc0139 windings, three per winding. Draw 80 × 80 squares with room for a full rim. Keep the published grid spacing and per-winding distance cutoffs. Each new window must be disjoint in its winding's chart from the first 12 windows, both earlier Lamina development examples, and all other new windows on that winding. Overlap of physical CT context across windings is possible.
- The public selection script and its manifest fix the positions using mesh validity and geometry only. No placement decisions use CT contrast, predictions, error rates or knowledge of candidate performance. Use every draw even if CT is masked. Record any unavailable data.
- Apply the same 15-cell approved rim and raw CT to every method, with zero marks. Compare Adaptive, Polish and the [half-step](../lamina/halfstep.py). Round each endpoint to float32 before averaging in float64, then export float32. No parameter selection using the new positions.
- Primary measurement is the mean paired change in forward geometry score for the half-step versus Adaptive. Record score gains and losses, the worst change, coverage, failures and new failures. Secondary comparison is against Polish. A failure means more than 10% of the target is missing or beyond the half-spacing cutoff, as in the [matched comparison](MATCH_PLAN.md).
- This tests transfer to new locations on familiar windings. GrowPatch and SurfNet have no published scores on these draws. Do not borrow their results from other locations. A favorable result here alone will not change the default solver.
