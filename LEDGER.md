# Compute ledger — Paper 02

CPU only, no GPU.

| run | where | cores | wall time | cost |
|---|---|---:|---:|---:|
| `experiment.py --reps 1000` (5 configs) | local (Apple silicon) | 12 | 9.6 s | $0 |
| `trajectory.py` (2 configs × 1,000 reps) | local | 12 | 1.4 s | $0 |
| `modal_app.py --reps 1000` (5 configs) | Modal, cpu=4, 4 GB | 4 | 87.1 s | **$0.0132** |
| first (wrong) implementation, 1,000 reps × 5 | local | 2 | 1.1 s | $0 |

Modal estimate: 87.1 s × 4 cores × $0.000038/core-s = $0.01324. Memory is not
billed separately in this estimate. The Modal app is
`neurips26-repro-2610-23917`, run `ap-DxSc2m40bDdK3mI05xmQmb`
(https://modal.com/apps/jomasego/main/ap-DxSc2m40bDdK3mI05xmQmb).

Paper 01 (separate Space) used one Modal CPU run: $0.276. Combined total for
both reproductions: **≈ $0.29**, well under the $8 per paper ceiling.

Reproduce the ledger from `modal_app.py`; the raw numbers are in
`modal_ledger.json` and `execution_modal.log`.
