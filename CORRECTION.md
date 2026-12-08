# Correction: from FALSIFIED to VERIFIED

This Space first reported **FALSIFIED** — reductions of 97–104% instead of the
paper's 60.3–74.9%. That verdict was wrong. This file records exactly why, so
the mistake is useful to the next reader.

## What the first run did

The first implementation (`experiment.py` at the time) intended to follow
Algorithm 2, but five settings differed from the paper and from the authors'
released code:

| # | first run | paper / released code |
|---|---|---|
| 1 | calibration on the first **500** scores | first **100** scores (Appendix C) |
| 2 | κ = 2, b = 5 | κ = 3, b = 10 |
| 3 | floor q̂_min = 0.001 | 0.01 |
| 4 | gap = miss rate − α (signed) | gap = \|miss rate − α\| (Definition 2) |
| 5 | jump to the quantile of pre-break scores | quantile of every score evaluated so far |

The signed gap alone turns a 97.6% reduction into 104.2% on the variance
shift, because the restarted gap becomes negative. Calibrating on 500 scores
instead of 100 changes the starting threshold and the pre-break quantile. The
κ and b values change the size and duration of the boost. Together they move
the measured reduction outside the claimed band in both directions.

## How we found it

The paper's Appendix G points to the code and data release:

> The code and the data are released at
> <https://doi.org/10.5281/zenodo.24203546>.

The archive contains the synthetic family (`code/synthetic.py`), the methods
(`code/conformal.py`), and the 1,000-replication result files
(`results/p1_synthetic_*.csv`). Recomputing the reductions from those files
gives 74.88%, 60.26%, 63.85%, 73.85% — the paper's band. Our independent
implementation, once matched to the released constants and seeds, returns the
same numbers to the last printed digit.

## What this means for the verdict

The claim is **VERIFIED**. The falsification was an implementation error on
our side, not an error in the paper or the official code. We keep the failed
run in the agent trace and in `execution.log` of the trace dataset because a
reproduction that hides its wrong turns is less useful than one that shows
them.

The one thing the exercise does show is how brittle the number is: a signed
gap or a 5× longer calibration window is enough to move a 75% reduction to
104%. The claim is true for the paper's exact protocol, and the protocol has
to be followed exactly.
