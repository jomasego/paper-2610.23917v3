"""Run the Paper 02 reproduction on Modal.

    modal run modal_app.py --reps 1000

CPU-only.  The function returns the experiment JSON and the run log; the local
entrypoint writes them next to this file.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import modal

APP_NAME = "neurips26-repro-2610-23917"
HERE = Path(__file__).resolve().parent

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("numpy==2.1.3")
    .add_local_file(str(HERE / "experiment.py"), "/root/experiment.py")
)

app = modal.App(APP_NAME)


@app.function(image=image, cpu=4.0, memory=4096, timeout=3600)
def reproduce(reps: int = 1000) -> dict:
    import subprocess
    import sys

    t0 = time.time()
    proc = subprocess.run(
        [sys.executable, "experiment.py", "--reps", str(reps),
         "--workers", "4", "--out", "experiment_results.json"],
        cwd="/root", capture_output=True, text=True,
    )
    elapsed = time.time() - t0
    if proc.returncode != 0:
        raise RuntimeError(proc.stdout + "\n" + proc.stderr)
    payload = Path("/root/experiment_results.json").read_text()
    return {
        "elapsed_seconds": elapsed,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "results_json": payload,
        "cpu_cores": 4.0,
        "memory_mb": 4096,
        "app": APP_NAME,
    }


@app.local_entrypoint()
def main(reps: int = 1000):
    t0 = time.time()
    out = reproduce.remote(reps)
    wall = time.time() - t0

    (HERE / "experiment_results_modal.json").write_text(out["results_json"])
    (HERE / "execution_modal.log").write_text(
        f"# Modal run: {APP_NAME}\n"
        f"# cpu=4.0 memory=4096MB reps={reps}\n"
        f"# remote elapsed: {out['elapsed_seconds']:.1f}s\n"
        f"# local wall time: {wall:.1f}s\n\n"
        + out["stdout"]
        + ("\n[stderr]\n" + out["stderr"] if out["stderr"].strip() else "")
    )
    # Modal CPU list price: $0.000038 per core-second (2026 list price)
    est = out["elapsed_seconds"] * 4.0 * 0.000038
    (HERE / "modal_ledger.json").write_text(json.dumps({
        "app": APP_NAME,
        "cpu_cores": 4.0,
        "memory_mb": 4096,
        "remote_elapsed_seconds": round(out["elapsed_seconds"], 2),
        "local_wall_seconds": round(wall, 2),
        "estimated_usd": round(est, 5),
        "price_note": "Modal CPU list price $0.000038/core-s, 4 cores; "
                      "memory not billed separately in this estimate",
        "reps": reps,
    }, indent=2) + "\n")

    data = json.loads(out["results_json"])
    print(out["stdout"])
    print(f"modal elapsed {out['elapsed_seconds']:.1f}s, "
          f"estimated ${est:.5f}")
    for r in data["results"]:
        print(f"{r['config']:22s} {r['mean_reduction_pct']:6.2f}% "
              f"[{r['reduction_ci95'][0]:.2f}, {r['reduction_ci95'][1]:.2f}]")
