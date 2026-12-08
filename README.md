# Reproduction of arXiv:2610.23917 — Section 5 / Table 2

**NeurIPS 2026 × Hugging Face · Reproduction hackathon · Paper 02**

Claim: *"Over the first 50 forecasts, restarted ACI cuts ACI's frequency gap by
60.3 to 74.9 percent on every configuration with a break. On the mean shift the
gap falls from 0.0322 to 0.0081."*
([paper](https://arxiv.org/abs/2610.23917), NeurIPS 2026)

## Verdict: VERIFIED ✅

| configuration (δ, σ₂) | gap ACI | gap restarted ACI | reduction | 95% CI | authors |
|---|---:|---:|---:|---:|---:|
| mean shift (2, 1) | 0.03216 | 0.00808 | **74.88%** | [72.74, 76.98] | 74.88% |
| variance shift (0, 2) | 0.03266 | 0.01298 | **60.26%** | [57.58, 62.83] | 60.26% |
| both shifts (2, 2) | 0.05710 | 0.02064 | **63.85%** | [62.32, 65.37] | 63.85% |
| large mean shift (5, 1) | 0.09222 | 0.02412 | **73.85%** | [73.08, 74.59] | 73.85% |
| no break (0, 1) | 0.00904 | 0.00884 | 2.21% | [−8.33, 11.67] | 2.21% |

1,000 replications per configuration, paired streams, paired bootstrap CIs
(10,000 resamples). The four break configurations land on the paper's band
(60.3, 63.9, 73.8, 74.9%), every break CI excludes zero, and the no-break CI
contains zero. The numbers are identical to the authors' released result files
(Zenodo [10.5281/zenodo.24203546](https://doi.org/10.5281/zenodo.24203546)).

## Quick start

```bash
pip install -r requirements.txt
python3 experiment.py --reps 1000     # ~10 s on 12 CPU cores
python3 analyze.py                    # metrics, verdict, figures
python3 trajectory.py                 # mean coverage paths around the break
```

On Modal:

```bash
modal run modal_app.py --reps 1000    # 87 s, 4 CPU cores, ~$0.013
```

## What is reproduced

- **Synthetic family** (Appendix C): `y = sin(2πt/24) + 0.5x_t + η_t` before the
  break and `+ δ + σ₂η_t` after it; frozen forecast
  `f̂ = sin(2πt/24) + 0.5x_t`; score `s = |y − f̂|`; 5,510 steps; break at
  index 500; calibration on the first 100 scores; α = 0.1.
- **ACI** (Gibbs & Candes, 2021): `q̂ ← max(q̂ + γ(err − α), 0.01)`, γ = 1.
- **Restarted ACI** (Algorithm 2): at the boundary take the update on the
  boundary's own score, jump to the 1−α quantile of every evaluated score, then
  `γ_t = γ·max(1, κ/√m_t)` with κ = 3, b = 10, decaying after b updates, floor
  0.01.
- **Frequency gap** (Definition 2): `|miss rate − α|` over the first 50
  forecasts after the break, absolute value as the paper defines it.
- **Seeds**: `replication × 1000 + offset` (100…104), as Appendix C states.

## An earlier run of ours said FALSIFIED — it was wrong

Our first implementation reported 97–104% reductions and we published a
falsified verdict. Re-running against the paper's exact constants and the
authors' released code showed five deviations in that first attempt:

1. calibration used all 500 pre-break scores instead of the first 100;
2. κ = 2 and b = 5 instead of κ = 3 and b = 10;
3. floor 0.001 instead of 0.01;
4. the gap was signed (`miss rate − α`) instead of absolute;
5. the jump target used pre-break scores only instead of every evaluated score.

With those fixed, the claim reproduces to the digit, and our per-replication
gaps match the authors' CSV row for row. The correction is recorded in
`CORRECTION.md`; the failed run is kept in the agent trace.

## Mechanism

On the mean shift the boundary jump is nearly a no-op: the pre-break scores are
stationary, so the quantile of every evaluated score is ≈1.70, about what ACI
already holds. The gain comes from the **boosted step**. With γ_t = 3 the
threshold clears the shifted scores in one update instead of dozens, so the
first 50 forecasts contain about 5 misses instead of 7. Because the gap is small
(0.0322), that difference is a 75% reduction.

## Files

| file | what it is |
|---|---|
| `experiment.py` | independent implementation of the family, ACI and Algorithm 2 |
| `analyze.py` | metrics, verdict, figures, comparison with the authors' results |
| `trajectory.py` | mean coverage paths around the break |
| `modal_app.py` | the Modal run (`modal run modal_app.py --reps 1000`) |
| `experiment_results.json` | 1,000 reps × 5 configurations (local) |
| `experiment_results_modal.json` | the same run on Modal |
| `execution.log`, `execution_modal.log` | full run output |
| `metrics.csv`, `summary.json` | tidy results and verdict |
| `authors_results_check.json` | the authors' released numbers we match |
| `paper02_reductions.png`, `paper02_gaps.png`, `paper02_coverage_path.png` | figures |
| `CORRECTION.md` | why the first verdict was wrong |
| `LEDGER.md` | compute ledger |

## Links

- Paper: <https://arxiv.org/abs/2610.23917>
- Reproduction Space (code, logs, verdict): <https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/neurips26-repro-2610.23917>
- Explainer: <https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/neurips26-explainer-2610.23917>
- Workflow app: <https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/neurips26-workflow-2610.23917>
- Open artifact (per-replication gaps + tool): <https://huggingface.co/datasets/Neurips-2026-MLIntern-Repro/neurips26-aci-gap-tool>
- Agent trace: <https://huggingface.co/datasets/Neurips-2026-MLIntern-Repro/neurips26-repro-2610.23917-trace>
- Contest: <https://huggingface.co/Neurips-2026-MLIntern-Repro>
