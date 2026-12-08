"""
Reproduction of the frequency-gap claim of arXiv:2610.23917 (NeurIPS 2026),
Section 5 / Table 2.

Claim
-----
"Restarted ACI cuts ACI's frequency gap. Over the first 50 forecasts it cuts
that gap by 60.3 to 74.9% on every configuration with a break, from 0.0322 to
0.0081 on the mean shift."

This script implements the paper's synthetic family (Appendix C) and the
methods from scratch:

  * ACI: fixed step, no restart (Gibbs & Candes, 2021).
  * Restarted ACI, Algorithm 2 of the paper: at the announced boundary, take
    the update on the boundary's own score, jump to the 1-alpha quantile of
    every score evaluated so far, then run the boosted step
    gamma_t = gamma * max(1, kappa / sqrt(m_t)), kappa = 3, b = 10, decaying
    after b updates, with floor 0.01.  This is the authors' default
    (code/conformal.py, class ABACI).
  * Restarted ACI, burn-in variant (code/probes.py, class ABACIText): wait
    b = 10 post-boundary scores, then jump to their quantile.  Implemented
    here only to document the difference between the two forms.

Everything is seeded per replication exactly as Appendix C states:
seed = replication_index * 1000 + configuration_offset, offsets 100..104.

Usage
-----
    python3 experiment.py --reps 1000 --out experiment_results.json
    python3 experiment.py --reps 1000 --config mean_shift

CPU only, no GPU.  n=1000 replications per configuration.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

ALPHA = 0.1
N_CALIB = 100
TAU = 500            # index of the first post-break outcome (boundary at 499)
T_TOTAL = 5510       # paper, Appendix C
CHECKPOINTS = (10, 25, 50, 200, 1000, 5000)
N_REPS = 1000
GAMMA = 1.0
BOOST = 3.0
BURNIN = 10
Q_MIN = 0.01

# (name, delta, sigma_2, seed offset), Appendix C order
CONFIGS = (
    ("no_break", 0.0, 1.0, 100),
    ("mean_shift", 2.0, 1.0, 101),
    ("variance_shift", 0.0, 2.0, 102),
    ("both_shift", 2.0, 2.0, 103),
    ("large_mean_shift", 5.0, 1.0, 104),
)
CONFIG_BY_NAME = {c[0]: c for c in CONFIGS}


def generate_stream(delta: float, sigma_2: float, seed: int) -> np.ndarray:
    """Appendix C: y = sin(2*pi*t/24) + 0.5 x + eta before the break,
    + delta + sigma_2 * eta after it; the forecast is the deterministic part.
    Returns the absolute scores |y - f_hat|."""
    rng = np.random.default_rng(seed)
    t = np.arange(T_TOTAL)
    x = rng.standard_normal(T_TOTAL)
    seasonal = np.sin(2.0 * np.pi * t / 24.0)
    y = np.empty(T_TOTAL)
    y[:TAU] = seasonal[:TAU] + 0.5 * x[:TAU] + rng.standard_normal(TAU)
    y[TAU:] = (
        seasonal[TAU:]
        + 0.5 * x[TAU:]
        + delta
        + sigma_2 * rng.standard_normal(T_TOTAL - TAU)
    )
    f_hat = seasonal + 0.5 * x
    return np.abs(y - f_hat)


def aci(scores: np.ndarray) -> np.ndarray:
    """ACI: q <- max(q + gamma*(err - alpha), q_min), no restart.
    Coverage indicator of every forecast issued after the calibration fold."""
    q = float(np.quantile(scores[:N_CALIB], 1.0 - ALPHA))
    cov = np.empty(T_TOTAL - N_CALIB, dtype=np.int8)
    for i, t in enumerate(range(N_CALIB, T_TOTAL)):
        cov[i] = int(scores[t] <= q)
        q = max(q + GAMMA * (1 - cov[i] - ALPHA), Q_MIN)
    return cov


def restarted_aci(scores: np.ndarray) -> np.ndarray:
    """Algorithm 2 (authors' default): immediate jump to the quantile of every
    evaluated score at the boundary, then the boosted step for b=10 updates."""
    tau_count = TAU - N_CALIB          # updates before the boundary outcome
    q = float(np.quantile(scores[:N_CALIB], 1.0 - ALPHA))
    cov = np.empty(T_TOTAL - N_CALIB, dtype=np.int8)
    evaluated: list[float] = []

    for step, t in enumerate(range(N_CALIB, T_TOTAL), start=1):
        if step <= tau_count:
            gamma_t = GAMMA
        else:
            m = step - tau_count - BURNIN + 1
            gamma_t = GAMMA * max(1.0, BOOST / np.sqrt(max(m, 1)))

        cov[step - 1] = int(scores[t] <= q)
        q = max(q + gamma_t * (1 - cov[step - 1] - ALPHA), Q_MIN)
        evaluated.append(float(scores[t]))

        if step == tau_count:
            # the boundary outcome has been seen and scored: jump
            q = float(np.quantile(evaluated, 1.0 - ALPHA))

    return cov


def restarted_aci_burnin(scores: np.ndarray) -> np.ndarray:
    """Burn-in variant (code/probes.py, ABACIText): wait b=10 post-boundary
    scores, then jump to their quantile and boost."""
    tau_count = TAU - N_CALIB
    q = float(np.quantile(scores[:N_CALIB], 1.0 - ALPHA))
    cov = np.empty(T_TOTAL - N_CALIB, dtype=np.int8)
    post: list[float] = []
    in_burnin = False
    done = False

    for step, t in enumerate(range(N_CALIB, T_TOTAL), start=1):
        if step == tau_count + 1:
            in_burnin = True
            post = []

        if in_burnin:
            post.append(float(scores[t]))
            cov[step - 1] = int(scores[t] <= q)
            q = max(q + GAMMA * (1 - cov[step - 1] - ALPHA), Q_MIN)
            if len(post) >= BURNIN:
                q = float(np.quantile(post, 1.0 - ALPHA))
                in_burnin = False
                done = True
            continue

        if done:
            m = step - tau_count - BURNIN
            gamma_t = GAMMA * max(1.0, BOOST / np.sqrt(max(m, 1)))
        else:
            gamma_t = GAMMA

        cov[step - 1] = int(scores[t] <= q)
        q = max(q + gamma_t * (1 - cov[step - 1] - ALPHA), Q_MIN)

    return cov


def gap(cov: np.ndarray, m: int) -> float:
    """Frequency gap |miss rate - alpha| over the first m forecasts after the
    break (Definition 2).  cov is coverage, so |coverage - (1-alpha)|."""
    post = cov[TAU - N_CALIB:]
    return float(abs(np.mean(post[:m]) - (1.0 - ALPHA)))


def one_replication(args):
    _, delta, sigma_2, offset, rep = args
    scores = generate_stream(delta, sigma_2, rep * 1000 + offset)
    out = {"rep": rep}
    for name, fn in (("ACI", aci),
                     ("restarted_ACI", restarted_aci),
                     ("burnin_variant", restarted_aci_burnin)):
        cov = fn(scores)
        for m in CHECKPOINTS:
            out[f"{name}_gap_M{m}"] = gap(cov, m)
    return out


def bootstrap_ratio_ci(aci_gap: np.ndarray, ab_gap: np.ndarray,
                       n_boot: int = 10_000, seed: int = 0):
    """95% CI of the reduction of the *mean* gap, resampling the shared
    replications.  Avoids dividing by a single replication's zero gap."""
    rng = np.random.default_rng(seed)
    n = len(aci_gap)
    idx = rng.integers(0, n, size=(n_boot, n))
    a = aci_gap[idx].mean(axis=1)
    b = ab_gap[idx].mean(axis=1)
    red = (a - b) / a * 100.0
    diff = a - b
    return (float(np.quantile(red, 0.025)), float(np.quantile(red, 0.975)),
            float(np.quantile(diff, 0.025)), float(np.quantile(diff, 0.975)))


def run_config(name: str, reps: int, workers: int):
    _, delta, sigma_2, offset = CONFIG_BY_NAME[name]
    jobs = [(name, delta, sigma_2, offset, r) for r in range(reps)]
    rows = []
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one_replication, j) for j in jobs]
        for k, f in enumerate(as_completed(futs), 1):
            rows.append(f.result())
            if k % 200 == 0:
                print(f"  {name}: {k}/{reps} ({time.time()-t0:.1f}s)",
                      flush=True)
    rows.sort(key=lambda r: r["rep"])

    aci_gap = np.array([r["ACI_gap_M50"] for r in rows])
    ab_gap = np.array([r["restarted_ACI_gap_M50"] for r in rows])
    burn_gap = np.array([r["burnin_variant_gap_M50"] for r in rows])

    reduction = (aci_gap.mean() - ab_gap.mean()) / aci_gap.mean() * 100.0
    burn_reduction = ((aci_gap.mean() - burn_gap.mean())
                      / aci_gap.mean() * 100.0)
    r_lo, r_hi, d_lo, d_hi = bootstrap_ratio_ci(aci_gap, ab_gap)
    _, _, bd_lo, bd_hi = bootstrap_ratio_ci(aci_gap, burn_gap)

    return {
        "config": name,
        "delta": delta,
        "sigma_2": sigma_2,
        "reps": reps,
        "mean_gap_ACI": float(aci_gap.mean()),
        "mean_gap_restarted_ACI": float(ab_gap.mean()),
        "mean_reduction_pct": float(reduction),
        "reduction_ci95": [r_lo, r_hi],
        "gap_difference_ci95": [d_lo, d_hi],
        "mean_gap_burnin_variant": float(burn_gap.mean()),
        "mean_reduction_burnin_variant_pct": float(burn_reduction),
        "burnin_gap_difference_ci95": [bd_lo, bd_hi],
        "gap_M50": {
            m: {
                "ACI": float(aci_gap.mean()),
                "restarted_ACI": float(ab_gap.mean()),
            }
            for m in (50,)
        },
        "per_replication": {
            "ACI_gap_M50": aci_gap.tolist(),
            "restarted_ACI_gap_M50": ab_gap.tolist(),
            "burnin_variant_gap_M50": burn_gap.tolist(),
        },
        "seconds": round(time.time() - t0, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=N_REPS)
    ap.add_argument("--config", default="all",
                    choices=["all", *[c[0] for c in CONFIGS]])
    ap.add_argument("--workers", type=int,
                    default=max(1, (os.cpu_count() or 2)))
    ap.add_argument("--out", default="experiment_results.json")
    args = ap.parse_args()

    names = [c[0] for c in CONFIGS] if args.config == "all" else [args.config]
    results = []
    t0 = time.time()
    for name in names:
        print(f"== {name} ==", flush=True)
        results.append(run_config(name, args.reps, args.workers))

    payload = {
        "paper": "arXiv:2610.23917 (NeurIPS 2026), Section 5 / Table 2",
        "claim": ("Over the first 50 forecasts, restarted ACI cuts ACI's "
                  "frequency gap by 60.3 to 74.9% on every configuration with "
                  "a break; on the mean shift the gap falls from 0.0322 to "
                  "0.0081."),
        "alpha": ALPHA,
        "n_calib": N_CALIB,
        "tau": TAU,
        "t_total": T_TOTAL,
        "gamma": GAMMA,
        "boost": BOOST,
        "burnin": BURNIN,
        "q_min": Q_MIN,
        "reps": args.reps,
        "runtime_seconds": round(time.time() - t0, 2),
        "results": results,
    }
    with open(args.out, "w") as f:
        json.dump(payload, f)

    print("\nconfig                 ACI      restarted   reduction   95% CI")
    for r in results:
        print(f"{r['config']:22s} {r['mean_gap_ACI']:.5f}  "
              f"{r['mean_gap_restarted_ACI']:.5f}   "
              f"{r['mean_reduction_pct']:6.2f}%   "
              f"[{r['reduction_ci95'][0]:.2f}, {r['reduction_ci95'][1]:.2f}]")
    print(f"\nwrote {args.out}  ({time.time()-t0:.1f}s)")


if __name__ == "__main__":
    main()
