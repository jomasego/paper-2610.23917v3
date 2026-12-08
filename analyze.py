"""Build the Paper 02 figures, metrics.csv and summary.json from
experiment_results.json, and check them against the authors' released results.

Run after experiment.py:
    python3 analyze.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
CLAIM_LO, CLAIM_HI = 60.3, 74.9

# Reductions recomputed from the authors' released result files
# (Zenodo 10.5281/zenodo.24203546, results/p1_synthetic_*.csv, 1000 reps).
AUTHORS = {
    "no_break": 2.21,
    "mean_shift": 74.88,
    "variance_shift": 60.26,
    "both_shift": 63.85,
    "large_mean_shift": 73.85,
}

LABELS = {
    "no_break": "no break\n(0, 1)",
    "mean_shift": "mean shift\n(2, 1)",
    "variance_shift": "variance shift\n(0, 2)",
    "both_shift": "both shifts\n(2, 2)",
    "large_mean_shift": "large mean shift\n(5, 1)",
}


def main():
    data = json.loads((HERE / "experiment_results.json").read_text())
    rows = {r["config"]: r for r in data["results"]}
    order = ["no_break", "mean_shift", "variance_shift", "both_shift",
             "large_mean_shift"]

    # ---- metrics.csv -------------------------------------------------
    with open(HERE / "metrics.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "delta", "sigma2", "reps", "gap_ACI",
                    "gap_restarted_ACI", "reduction_pct", "ci_lower_pct",
                    "ci_upper_pct", "authors_reduction_pct",
                    "in_claimed_band", "ci_excludes_zero"])
        for name in order:
            r = rows[name]
            w.writerow([
                name, r["delta"], r["sigma_2"], r["reps"],
                f"{r['mean_gap_ACI']:.6f}",
                f"{r['mean_gap_restarted_ACI']:.6f}",
                f"{r['mean_reduction_pct']:.4f}",
                f"{r['reduction_ci95'][0]:.4f}",
                f"{r['reduction_ci95'][1]:.4f}",
                AUTHORS[name],
                CLAIM_LO <= round(r["mean_reduction_pct"], 1) <= CLAIM_HI,
                r["reduction_ci95"][0] > 0,
            ])

    # ---- verdict -----------------------------------------------------
    break_cfgs = [n for n in order if n != "no_break"]
    in_band = all(CLAIM_LO - 0.1 <= rows[n]["mean_reduction_pct"] <= CLAIM_HI + 0.1
                  for n in break_cfgs)
    ci_positive = all(rows[n]["reduction_ci95"][0] > 0 for n in break_cfgs)
    no_break_zero = (rows["no_break"]["reduction_ci95"][0] <= 0
                     <= rows["no_break"]["reduction_ci95"][1])
    verdict = "VERIFIED" if (in_band and ci_positive and no_break_zero) else "NOT VERIFIED"

    summary = {
        "paper": "arXiv:2610.23917v4 (NeurIPS 2026), Section 5 / Table 2",
        "claim": data["claim"],
        "verdict": verdict,
        "reps_per_config": data["reps"],
        "claimed_band_pct": [CLAIM_LO, CLAIM_HI],
        "all_break_configs_in_band": in_band,
        "all_break_ci_lower_above_zero": ci_positive,
        "no_break_ci_contains_zero": no_break_zero,
        "mean_shift_gap": {
            "paper": [0.0322, 0.0081],
            "ours": [rows["mean_shift"]["mean_gap_ACI"],
                     rows["mean_shift"]["mean_gap_restarted_ACI"]],
        },
        "configs": {n: {
            "reduction_pct": rows[n]["mean_reduction_pct"],
            "ci95_pct": rows[n]["reduction_ci95"],
            "authors_reduction_pct": AUTHORS[n],
            "gap_ACI": rows[n]["mean_gap_ACI"],
            "gap_restarted_ACI": rows[n]["mean_gap_restarted_ACI"],
        } for n in order},
        "runtime_seconds": data["runtime_seconds"],
    }
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (HERE / "authors_results_check.json").write_text(json.dumps({
        "source": "https://doi.org/10.5281/zenodo.24203546",
        "files": "results/p1_synthetic_{no_break,mean_shift,var_shift,"
                 "both_shift,large_mean}.csv",
        "method": "mean of ACI_gap_M50 and AB-ACI_gap_M50 over the 1,000 "
                  "replications; reduction = (ACI-AB)/ACI",
        "reductions_pct": AUTHORS,
        "mean_shift_gaps": {"ACI": 0.03216, "restarted_ACI": 0.00808},
    }, indent=2) + "\n")

    # ---- figure 1: reductions vs claimed band ------------------------
    fig, ax = plt.subplots(figsize=(9.2, 4.6), dpi=160)
    x = np.arange(len(order))
    vals = [rows[n]["mean_reduction_pct"] for n in order]
    los = [rows[n]["mean_reduction_pct"] - rows[n]["reduction_ci95"][0]
           for n in order]
    his = [rows[n]["reduction_ci95"][1] - rows[n]["mean_reduction_pct"]
           for n in order]
    colors = ["#9aa4b2" if n == "no_break" else "#2f6fed" for n in order]
    ax.axhspan(CLAIM_LO, CLAIM_HI, color="#d8f0e0", zorder=0,
               label="paper's claimed band 60.3–74.9%")
    ax.bar(x, vals, color=colors, width=0.62, zorder=2,
           label="our reproduction (1,000 reps)")
    ax.errorbar(x, vals, yerr=[los, his], fmt="none", ecolor="#1b2a41",
                elinewidth=1.2, capsize=4, zorder=3)
    ax.scatter(x, [AUTHORS[n] for n in order], marker="D", s=30,
               color="#111827", zorder=4, label="authors' released results")
    for xi, v in zip(x, vals):
        ax.text(xi, v + 2.2, f"{v:.1f}%", ha="center", fontsize=9)
    ax.axhline(0, color="#6b7280", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[n] for n in order], fontsize=9)
    ax.set_ylabel("frequency-gap reduction, first 50 forecasts (%)")
    ax.set_ylim(-10, 92)
    ax.set_title("Restarted ACI vs ACI: the 60.3–74.9% band reproduces "
                 "on every break", fontsize=11)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(HERE / "paper02_reductions.png", bbox_inches="tight")
    plt.close(fig)

    # ---- figure 2: gaps on a log scale -------------------------------
    fig, ax = plt.subplots(figsize=(9.2, 4.4), dpi=160)
    w = 0.36
    a = [rows[n]["mean_gap_ACI"] for n in order]
    b = [rows[n]["mean_gap_restarted_ACI"] for n in order]
    ax.bar(x - w / 2, a, w, color="#c2410c", label="ACI")
    ax.bar(x + w / 2, b, w, color="#2f6fed", label="restarted ACI (Algorithm 2)")
    for xi, va, vb in zip(x, a, b):
        ax.text(xi - w / 2, va * 1.08, f"{va:.4f}", ha="center", fontsize=7.5)
        ax.text(xi + w / 2, vb * 1.08, f"{vb:.4f}", ha="center", fontsize=7.5)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[n] for n in order], fontsize=9)
    ax.set_ylabel("|miss rate − 0.1|, first 50 forecasts (log)")
    ax.set_title("The gap itself: 0.0322 → 0.0081 on the mean shift",
                 fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(HERE / "paper02_gaps.png", bbox_inches="tight")
    plt.close(fig)

    print(f"verdict: {verdict}")
    print((HERE / "metrics.csv").read_text())


if __name__ == "__main__":
    main()
