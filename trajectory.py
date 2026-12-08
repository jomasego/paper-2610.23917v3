"""Mean coverage and threshold paths around the announced break.

Averages 1,000 replications of the mean-shift and variance-shift streams for
ACI and restarted ACI, and writes `trajectory.json` plus
`paper02_coverage_path.png`.  Used by the Space page and the explainer.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import experiment as E

N = 1000
SHOW = 160          # forecasts after the break in the figure


def one(args):
    delta, sigma2, offset, rep = args
    scores = E.generate_stream(delta, sigma2, rep * 1000 + offset)

    def run(fn):
        q = float(np.quantile(scores[:E.N_CALIB], 1 - E.ALPHA))
        cov = np.empty(SHOW, dtype=np.float32)
        thr = np.empty(SHOW, dtype=np.float32)
        tau_count = E.TAU - E.N_CALIB
        evaluated = []
        for step, t in enumerate(range(E.N_CALIB, E.TAU + SHOW), start=1):
            if fn == "restarted":
                if step <= tau_count:
                    g = E.GAMMA
                else:
                    m = step - tau_count - E.BURNIN + 1
                    g = E.GAMMA * max(1.0, E.BOOST / np.sqrt(max(m, 1)))
            else:
                g = E.GAMMA
            i = t - E.TAU
            c = int(scores[t] <= q)
            if i >= 0:
                cov[i] = c
                thr[i] = q
            q = max(q + g * (1 - c - E.ALPHA), E.Q_MIN)
            evaluated.append(float(scores[t]))
            if fn == "restarted" and step == tau_count:
                q = float(np.quantile(evaluated, 1 - E.ALPHA))
        return cov, thr

    ca, ta = run("aci")
    cb, tb = run("restarted")
    return ca, ta, cb, tb


def main():
    out = {}
    for name, delta, sigma2, offset in (
            ("mean_shift", 2.0, 1.0, 101),
            ("variance_shift", 0.0, 2.0, 102)):
        jobs = [(delta, sigma2, offset, r) for r in range(N)]
        with ProcessPoolExecutor() as ex:
            res = list(ex.map(one, jobs, chunksize=20))
        ca = np.mean([r[0] for r in res], axis=0)
        ta = np.mean([r[1] for r in res], axis=0)
        cb = np.mean([r[2] for r in res], axis=0)
        tb = np.mean([r[3] for r in res], axis=0)
        sa = np.std([r[0] for r in res], axis=0) / np.sqrt(N)
        sb = np.std([r[2] for r in res], axis=0) / np.sqrt(N)
        out[name] = {
            "coverage_ACI": ca.tolist(),
            "coverage_restarted": cb.tolist(),
            "se_ACI": sa.tolist(),
            "se_restarted": sb.tolist(),
            "threshold_ACI": ta.tolist(),
            "threshold_restarted": tb.tolist(),
        }

    with open("trajectory.json", "w") as f:
        json.dump({"reps": N, "alpha": E.ALPHA, "series": out}, f)

    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.9), dpi=160,
                             sharey=True)
    for ax, (name, title) in zip(axes, (
            ("mean_shift", "mean shift (2, 1)"),
            ("variance_shift", "variance shift (0, 2)"))):
        d = out[name]
        idx = np.arange(SHOW)
        for key, se, label, color in (
                ("coverage_ACI", "se_ACI", "ACI", "#c2410c"),
                ("coverage_restarted", "se_restarted",
                 "restarted ACI", "#2f6fed")):
            y = np.array(d[key])
            e = np.array(d[se])
            ax.plot(idx, y, color=color, lw=1.6, label=label)
            ax.fill_between(idx, y - 1.96 * e, y + 1.96 * e,
                            color=color, alpha=0.18, lw=0)
        ax.axhline(0.9, color="#111827", lw=0.8, ls="--")
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("forecast after the announced break")
        ax.set_ylim(0.0, 1.02)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("running coverage (mean ± 95% CI)")
    axes[0].legend(frameon=False, fontsize=9, loc="lower right")
    fig.suptitle("The boost is what closes the gap: coverage returns to 0.9 "
                 "faster", fontsize=11)
    fig.tight_layout()
    fig.savefig("paper02_coverage_path.png", bbox_inches="tight")
    print("wrote trajectory.json and paper02_coverage_path.png")


if __name__ == "__main__":
    main()
