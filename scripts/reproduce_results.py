"""Re-run the existing seminar experiments and plots from the repository root."""
import os
from pathlib import Path
import subprocess
import sys

from cls_market.experiment_cases.heinrich_experiment import (
    make_fits_from_existing_data,
    make_heinrich_baseline,
    run_heinrich_cases,
    save_heinrich_results_csv,
)

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = (
    "run_heinrich_experiment.py",
    "run_heinrich_sensitivity.py",
    "run_heinrich_ev_share.py",
    "run_scarcity_experiment.py",
    "run_scarcity_robustness.py",
    "run_binding_pivotal.py",
    "plot_experiments.py",
    "plot_binding_pivotal.py",
)


def main() -> None:
    env = dict(os.environ, MPLBACKEND="Agg")
    subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, env=env, check=True)
    for script in SCRIPTS:
        print(f"\n=== {script} ===", flush=True)
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script)],
            cwd=ROOT, env=env, check=True,
        )

    # Supplementary fixed-offer comparison; no new allocation or payment rule.
    fits = make_fits_from_existing_data(
        ev1_id="AGG_101", ev2_id="AGG_102", heat_id="AGG_011", dso_id="DSO_001"
    )
    rows = run_heinrich_cases(
        [make_heinrich_baseline(fits)],
        mechanisms=("pay_as_bid", "uniform_pricing", "uni_sided_vcg"),
    )
    assert len(rows) == 3
    assert all(row["allocation_kw"] == rows[0]["allocation_kw"] for row in rows)
    save_heinrich_results_csv(rows, ROOT / "results" / "heinrich_mechanism_comparison.csv")
    print("All existing tests, experiment runners and plotting scripts completed.")


if __name__ == "__main__":
    main()
