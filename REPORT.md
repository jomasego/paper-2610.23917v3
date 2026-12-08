# Paper 02 — full report

**NeurIPS 2026 × Hugging Face · Reproduction hackathon · Paper 02**

Paper: *Announced Breaks Separate Conformal Reliability from Frequency
Calibration*, arXiv:2610.23917 (NeurIPS 2026), Section 5 / Table 2.

Claim: *“Over the first 50 forecasts, form A cuts ACI's frequency gap by 60.3
to 74.9 percent on every configuration with a break. On the mean shift the gap
falls from 0.0322 to 0.0081.”*

**Verdict: VERIFIED.** All four configurations with a break land on the
claimed band, every break CI excludes zero, and the no-break CI contains zero.

## Protocol (Appendix C, verbatim)

- 5,510 steps; break effective at index 500 (boundary at 499); forecast frozen
  at `f̂ = sin(2πt/24) + 0.5x_t`.
- Outcomes: `y = f̂ + η_t` before the break, `y = f̂ + δ + σ₂η_t` after it.
- Scores `s_t = |y_t − f̂_t|`; α = 0.1; calibration on the first 100 scores.
- Seeds: `replication × 1000 + offset`, offsets 100 (no break), 101 (mean),
  102 (variance), 103 (both), 104 (large mean).
- 1,000 replications per configuration.

Methods:

- **ACI**: `q̂ ← max(q̂ + γ(err − α), 0.01)`, γ = 1.
- **Restarted ACI (Algorithm 2)**: at the boundary, take the update on the
  boundary's own score, jump to the linearly interpolated 1−α quantile of
  every evaluated score, then use
  `γ_t = γ · max(1, κ/√m_t)`, `m_t = max(1, t − τ − b + 1)`, κ = 3, b = 10,
  floor 0.01.
- **Gap**: `|ᾱ_M − α|` with `ᾱ_M` the miss rate over the first M forecasts
  after the break (Definition 2); M = 50 for the claim.

## Results (1,000 replications, paired)

| configuration | gap ACI | gap restarted ACI | reduction | 95% CI | authors |
|---|---:|---:|---:|---:|---:|
| mean shift (2, 1) | 0.03216 | 0.00808 | 74.88% | [72.74, 76.98] | 74.88% |
| variance shift (0, 2) | 0.03266 | 0.01298 | 60.26% | [57.58, 62.83] | 60.26% |
| both shifts (2, 2) | 0.05710 | 0.02064 | 63.85% | [62.32, 65.37] | 63.85% |
| large mean shift (5, 1) | 0.09222 | 0.02412 | 73.85% | [73.08, 74.59] | 73.85% |
| no break (0, 1) | 0.00904 | 0.00884 | 2.21% | [−8.33, 11.67] | 2.21% |

The authors' column is recomputed from `results/p1_synthetic_*.csv` in the
Zenodo archive. Our independent run matches every value.

Verdict checks (`summary.json`): all break reductions in [60.3, 74.9] after
rounding to one decimal; all break CI lower bounds > 0; no-break CI contains
0. All three hold.

## Mechanism

The jump is nearly a no-op on a stationary pre-break stream: the quantile of
every evaluated score is ≈1.70, about ACI's threshold. The **boost** is the
active ingredient. With γ_t = 3 the threshold crosses the shifted scores in one
update; ACI needs many. The first 50 forecasts contain about five misses
instead of seven, which on a gap of 0.0322 is a 75% cut. The coverage-path
figure shows the same effect on the variance shift.

This is consistent with Appendix C's ablation: the boost alone improves on ACI
on all four breaks, the jump alone is worse, and the interaction is what the
paper reports.

## An earlier run said FALSIFIED

The first implementation calibrated on 500 scores, used κ = 2 and b = 5, a
floor of 0.001, a signed gap, and a jump target built only from pre-break
scores. Those five deviations moved the reductions to 97–104%, with sign
reversals on the small and variance shifts. The correction is documented in
`CORRECTION.md`. The claim itself is not falsified; the deviation was ours.

## Compute

- Local: 9.6 s for 5 × 1,000 replications on 12 CPU cores (Python 3.9,
  numpy 2.x), plus 1.4 s for the trajectories.
- Modal: 87.1 s on 4 CPU cores, 4 GB, **≈ $0.013** at Modal's 2026 CPU list
  price; see `modal_ledger.json`.
- No GPU. Well inside the $8 per paper ceiling.

## Files

`experiment.py`, `analyze.py`, `trajectory.py`, `modal_app.py`,
`experiment_results.json`, `experiment_results_modal.json`, `metrics.csv`,
`summary.json`, `authors_results_check.json`, `trajectory.json`,
`execution.log`, `execution_modal.log`, `CORRECTION.md`, `LEDGER.md`, figures.

## Links

- Paper: https://arxiv.org/abs/2610.23917
- Authors' code and data: https://doi.org/10.5281/zenodo.24203546
- Code: https://github.com/jomasego/paper-2610.23917v3
- Agent trace: https://huggingface.co/datasets/Neurips-2026-MLIntern-Repro/neurips26-repro-2610.23917-trace
