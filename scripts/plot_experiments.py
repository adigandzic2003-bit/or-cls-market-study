"""Visualize Heinrich-inspired CLS sensitivity experiments.

Input:
    results/heinrich_lost_load.csv

Outputs:
    results/figures/heinrich_dso_benefit.{png,pdf}
    results/figures/heinrich_vcg_payments.{png,pdf}
    results/figures/heinrich_flexibility.{png,pdf}

The input data uses synthetic, rescaled cost parameters and does NOT
constitute an exact numerical replication of Heinrich et al.
"""

import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt


# Paths are anchored at the repository root, not the current working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"


def load_experiment_results(filename: str) -> list[dict]:
    """Load and validate uni-sided VCG lost-load sensitivity results."""
    file_path = RESULTS_DIR / filename
    if not file_path.is_file():
        raise FileNotFoundError(
            f"Experiment results not found: {file_path}\n"
            "First run: python scripts/run_heinrich_sensitivity.py"
        )

    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    if not rows:
        raise ValueError(f"Experiment CSV is empty: {file_path}")

    required_columns = {
        "experiment",
        "mechanism",
        "x_value",
        "money_unit",
        "calibration_source",
        "total_flexibility_kw",
        "total_payments_eur",
        "dso_net_benefit_eur",
    }
    missing = required_columns - set(rows[0])
    if missing:
        raise ValueError(f"Missing columns in {file_path.name}: {sorted(missing)}")

    numeric_columns = (
        "x_value",
        "total_flexibility_kw",
        "total_payments_eur",
        "dso_net_benefit_eur",
    )
    for row in rows:
        if row["experiment"] != "lost_load":
            raise ValueError("Expected lost_load sensitivity results")
        if row["mechanism"] != "uni_sided_vcg":
            raise ValueError("Expected uni_sided_vcg results")
        if row["money_unit"] != "EUR":
            raise ValueError("Expected monetary results in EUR")

        for column in numeric_columns:
            value = float(row[column])
            if not math.isfinite(value):
                raise ValueError(f"Non-finite value in {column}")
            row[column] = value

    sources = {row["calibration_source"] for row in rows}
    if len(sources) != 1:
        raise ValueError("Mixed cost calibrations in sensitivity CSV")

    rows.sort(key=lambda row: row["x_value"])
    rates = [row["x_value"] for row in rows]
    if len(rates) != len(set(rates)):
        raise ValueError("Duplicate outage compensation rates")

    return rows


def plot_sensitivity(
    rows: list[dict],
    metric: str,
    ylabel: str,
    title: str,
    filename: str,
) -> None:
    """Draw one sensitivity figure and save PNG and vector PDF."""
    x_values = [row["x_value"] for row in rows]
    y_values = [row[metric] for row in rows]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(
        x_values,
        y_values,
        marker="o",
        linewidth=2,
        markersize=4,  # Small points for the 21-scenario sweep.
        label="Uni-sided VCG",
    )

    # Heinrich baseline compensation: 0.5 eurocent per customer per minute.
    baseline_rate = 0.5
    ax.axvline(
        baseline_rate,
        linestyle="--",
        linewidth=1.2,
        alpha=0.7,
        label="Baseline (0.5 ct/min)",
    )

    for x, y in zip(x_values, y_values):
        if math.isclose(x, baseline_rate, abs_tol=1e-9):
            ax.scatter(x, y, s=85, zorder=5)
            ax.annotate(
                f"{y:.2f}",
                xy=(x, y),
                xytext=(10, 12),
                textcoords="offset points",
            )
            break

    if metric == "dso_net_benefit_eur":
        ax.axhline(0, linewidth=0.8, alpha=0.5)

    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel("Outage compensation (eurocent/customer/min)")
    ax.set_ylabel(ylabel)
    # Show six readable tick labels instead of all 21 simulation values.
    ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlim(-0.02, 1.02)
    ax.grid(True, alpha=0.25)
    ax.legend()

    fig.text(
        0.5,
        0.015,
        "Synthetic cost parameters; Heinrich-inspired model, "
        "not an exact paper replication.",
        ha="center",
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf"):
        output_path = FIGURES_DIR / f"{filename}.{extension}"
        save_options = {"bbox_inches": "tight"}
        if extension == "png":
            save_options["dpi"] = 300
        fig.savefig(output_path, **save_options)
        print(f"Saved: {output_path}")

    plt.close(fig)


def plot_heinrich_lost_load() -> None:
    """Create DSO benefit, VCG payment, and flexibility plots."""
    rows = load_experiment_results("heinrich_lost_load.csv")
    print(f"Loaded {len(rows)} sensitivity scenarios")

    plot_sensitivity(
        rows=rows,
        metric="dso_net_benefit_eur",
        ylabel="DSO net benefit (EUR)",
        title="DSO Net Benefit vs. Outage Compensation",
        filename="heinrich_dso_benefit",
    )

    plot_sensitivity(
        rows=rows,
        metric="total_payments_eur",
        ylabel="Total VCG payments (EUR)",
        title="VCG Payments vs. Outage Compensation",
        filename="heinrich_vcg_payments",
    )

    plot_sensitivity(
        rows=rows,
        metric="total_flexibility_kw",
        ylabel="Procured flexibility (kW)",
        title="Procured Flexibility vs. Outage Compensation",
        filename="heinrich_flexibility",
    )

    print("\nAll figures generated successfully.")
    print("Output directory:", FIGURES_DIR)


def main() -> None:
    """Execute all available visualizations."""
    print("=" * 60)
    print("CLS MARKET STUDY - VISUALIZATION")
    print("=" * 60)
    plot_heinrich_lost_load()


if __name__ == "__main__":
    main()