# Reproduction of arXiv:2610.23917v2 — Table 2, Section 5

**NeurIPS 2026 × Hugging Face · Reproduction hackathon · Paper 02**

Claim: *"Over the first 50 forecasts, form A cuts ACI's frequency gap by 60.3 to 74.9 percent on every configuration with a break. On the mean shift the gap falls from 0.0322 to 0.0081."*

## Verdict: FALSIFIED

| Configuration | Mean reduction | 95% CI |
|---|---|---|
| large_mean_shift (5.0) | 97.3% | [97.2%, 97.5%] |
| medium_mean_shift (2.0) | 99.1% | [98.9%, 99.4%] |
| small_mean_shift (1.0) | 103.3% | [102.2%, 104.4%] |
| variance_shift (0.0, σ²=2) | 104.2% | [102.9%, 105.5%] |
| no_break (0.0) | 37.2% | [31.2%, 43.3%] |

## Quick start

```bash
pip install -r requirements.txt
python3 experiment.py
```

1000 replications × 5 configurations, CPU-only. Results land in `experiment_results.json`.

## What this contains

- `experiment.py` — full Algorithm 2 (boundary jump + boosted step, κ=2.0, b=5) + ACI baseline
- `experiment_results.json` / `experiment_details.json` — results (n=1000 per config)
- `metrics.csv` — tidy table of reductions and CIs
- `execution.log` — full run output
- `paper02_reductions.png` — figure
- `REPORT.md` — full report, deviations, compute ledger
- `planning.md` — experiment plan and findings

The reduction formula is validated on the paper's own numbers: (0.0322 − 0.0081)/0.0322 = 74.8% ≈ 74.9%.
Absolute gap values differ (our gap ≈ 0.9 vs paper's 0.0322) — see REPORT.md for the deviation analysis.

## Links

- Space: https://huggingface.co/spaces/jomasego/neurips-2026-paper-02
- Agent trace: https://huggingface.co/datasets/jomasego/neurips-2026-paper-02-trace
- Contest: https://huggingface.co/Neurips-2026-MLIntern-Repro
