
"""
Visualization pipeline for CLS market experiments.

Experiments:
    1. Heinrich lost-load sensitivity (21 scenarios)
    2. Heinrich EV market-share sensitivity (36 scenarios)

Inputs:
    results/heinrich_lost_load.csv
    results/heinrich_ev_share.csv

Outputs:
    results/figures/*.png
    results/figures/*.pdf

Important:
    All results use synthetic Heinrich-inspired cost parameters.
    They are NOT an exact numerical replication of Heinrich et al.
"""

import csv
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt


# ---------------------------------------------------------
# 1. Project directories
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RESULTS_DIR = PROJECT_ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"


# ---------------------------------------------------------
# 2. Read and validate experiment results
# ---------------------------------------------------------

def load_experiment_results(
    filename: str,
    experiment: str,
) -> list[dict]:
    """
    Load experiment results from a CSV file.

    Args:
        filename: CSV file inside the results directory.
        experiment: Expected experiment type.

    Returns:
        Validated and sorted experiment results.
    """

    file_path = RESULTS_DIR / filename

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Experiment results not found: {file_path}"
        )

    # Read CSV
    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        rows = list(csv.DictReader(file))

    if not rows:
        raise ValueError(f"Empty experiment CSV: {filename}")

    # Required columns for both experiments
    required_columns = {
        "experiment",
        "mechanism",
        "x_value",
        "money_unit",
        "calibration_source",
        "total_payments_eur",
        "dso_net_benefit_eur",
    }

    if experiment == "lost_load":
        required_columns.add("total_flexibility_kw")

    elif experiment == "ev_share":
        required_columns.add("profit_per_asset_eur")

    else:
        raise ValueError(f"Unknown experiment: {experiment}")

    # Verify CSV structure
    missing = required_columns - set(rows[0])

    if missing:
        raise ValueError(
            f"Missing columns in {filename}: {sorted(missing)}"
        )

    # Convert numeric results
    numeric_columns = [
        "x_value",
        "total_payments_eur",
        "dso_net_benefit_eur",
    ]

    if experiment == "lost_load":
        numeric_columns.append("total_flexibility_kw")

    for row in rows:

        # Verify experiment identity
        if row["experiment"] != experiment:
            raise ValueError(
                f"Expected {experiment}, got {row['experiment']}"
            )

        # All current Heinrich experiments use uni-sided VCG
        if row["mechanism"] != "uni_sided_vcg":
            raise ValueError("Expected uni_sided_vcg mechanism")

        if row["money_unit"] != "EUR":
            raise ValueError("Expected EUR monetary values")

        # Convert and validate numeric fields
        for column in numeric_columns:

            value = float(row[column])

            if not math.isfinite(value):
                raise ValueError(
                    f"Non-finite value in {column}"
                )

            row[column] = value

        # EV experiment includes a dictionary of profits
        if experiment == "ev_share":

            profits = json.loads(
                row["profit_per_asset_eur"]
            )

            if not isinstance(profits, dict):
                raise ValueError("Invalid profit dictionary")

            row["profit_per_asset_eur"] = {
                key: float(value)
                for key, value in profits.items()
            }

    # Prevent mixing different synthetic calibrations
    calibration_sources = {
        row["calibration_source"]
        for row in rows
    }

    if len(calibration_sources) != 1:
        raise ValueError("Mixed calibration sources")

    # Sort experiments by their independent variable
    rows.sort(key=lambda row: row["x_value"])

    # Check duplicate scenarios
    x_values = [row["x_value"] for row in rows]

    if len(x_values) != len(set(x_values)):
        raise ValueError("Duplicate experiment x-values")

    print(f"Loaded {len(rows)} {experiment} scenarios")

    return rows


# ---------------------------------------------------------
# 3. Save figures
# ---------------------------------------------------------

def save_figure(fig, filename: str) -> None:
    """
    Save a Matplotlib figure as PNG and PDF.

    Args:
        fig: Matplotlib figure.
        filename: Filename without extension.
    """

    FIGURES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # High-resolution PNG
    png_path = FIGURES_DIR / f"{filename}.png"

    fig.savefig(
        png_path,
        dpi=300,
        bbox_inches="tight",
    )

    # Vector PDF
    pdf_path = FIGURES_DIR / f"{filename}.pdf"

    fig.savefig(
        pdf_path,
        bbox_inches="tight",
    )

    plt.close(fig)

    print("Saved:", png_path.name)
    print("Saved:", pdf_path.name)


# ---------------------------------------------------------
# 4. Generic sensitivity plotting function
# ---------------------------------------------------------

def plot_sensitivity(
    rows: list[dict],
    metric: str,
    ylabel: str,
    title: str,
    filename: str,
    xlabel: str,
    baseline_x: float,
    baseline_label: str,
    synthetic_note: str,
    x_ticks: list[float],
) -> None:
    """
    Plot one numerical sensitivity result.

    Args:
        rows: Experiment results.
        metric: Y-axis metric.
        ylabel: Y-axis label.
        title: Plot title.
        filename: Output filename.
        xlabel: X-axis label.
        baseline_x: Reference value.
        baseline_label: Reference legend text.
        synthetic_note: Scientific limitation.
        x_ticks: Tick positions.
    """

    x_values = [row["x_value"] for row in rows]
    y_values = [row[metric] for row in rows]

    # Create one independent figure
    fig, ax = plt.subplots(figsize=(8, 5))

    # Plot experimental data
    ax.plot(
        x_values,
        y_values,
        marker="o",
        markersize=3.5,
        linewidth=1.8,
        label="Uni-sided VCG",
    )

    # Mark baseline
    ax.axvline(
        x=baseline_x,
        linestyle="--",
        linewidth=1.2,
        alpha=0.7,
        label=baseline_label,
    )

    # Highlight baseline result when present
    for x, y in zip(x_values, y_values):

        if math.isclose(x, baseline_x, abs_tol=1e-8):

            ax.scatter(
                x,
                y,
                s=85,
                zorder=5,
            )

            ax.annotate(
                f"{y:.2f}",
                xy=(x, y),
                xytext=(10, 12),
                textcoords="offset points",
            )

            break

    # Zero reference for net benefit
    if metric == "dso_net_benefit_eur":
        ax.axhline(
            y=0,
            linewidth=0.8,
            alpha=0.5,
        )

    # Labels
    ax.set_title(
        title,
        fontsize=12,
        fontweight="bold",
    )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)

    ax.set_xticks(x_ticks)

    ax.set_xlim(
        min(x_ticks) - 0.02 * (max(x_ticks) - min(x_ticks)),
        max(x_ticks) + 0.02 * (max(x_ticks) - min(x_ticks)),
    )

    ax.grid(True, alpha=0.25)
    ax.legend()

    # Scientific disclaimer
    fig.text(
        0.5,
        0.015,
        synthetic_note,
        ha="center",
        fontsize=8,
    )

    fig.tight_layout(rect=(0, 0.05, 1, 1))

    save_figure(fig, filename)


# ---------------------------------------------------------
# 5. Heinrich lost-load sensitivity
# ---------------------------------------------------------

def plot_heinrich_lost_load() -> None:
    """
    Create three lost-load sensitivity plots.

    Figures:
        1. DSO net benefit
        2. Total VCG payments
        3. Procured flexibility
    """

    rows = load_experiment_results(
        filename="heinrich_lost_load.csv",
        experiment="lost_load",
    )

    # Common plot parameters
    xlabel = (
        "Outage compensation "
        "(eurocent/customer/min)"
    )

    baseline_x = 0.5
    baseline_label = "Baseline (0.5 ct/min)"

    note = (
        "Synthetic cost parameters; Heinrich-inspired model, "
        "not an exact paper replication."
    )

    x_ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]

    # Plot 1: DSO net benefit
    plot_sensitivity(
        rows=rows,
        metric="dso_net_benefit_eur",
        ylabel="DSO net benefit (EUR)",
        title="DSO Net Benefit vs. Outage Compensation",
        filename="heinrich_dso_benefit",
        xlabel=xlabel,
        baseline_x=baseline_x,
        baseline_label=baseline_label,
        synthetic_note=note,
        x_ticks=x_ticks,
    )

    # Plot 2: VCG payments
    plot_sensitivity(
        rows=rows,
        metric="total_payments_eur",
        ylabel="Total VCG payments (EUR)",
        title="VCG Payments vs. Outage Compensation",
        filename="heinrich_vcg_payments",
        xlabel=xlabel,
        baseline_x=baseline_x,
        baseline_label=baseline_label,
        synthetic_note=note,
        x_ticks=x_ticks,
    )

    # Plot 3: Procured flexibility
    plot_sensitivity(
        rows=rows,
        metric="total_flexibility_kw",
        ylabel="Procured flexibility (kW)",
        title="Procured Flexibility vs. Outage Compensation",
        filename="heinrich_flexibility",
        xlabel=xlabel,
        baseline_x=baseline_x,
        baseline_label=baseline_label,
        synthetic_note=note,
        x_ticks=x_ticks,
    )

    print("Lost-load figures generated successfully.")


# ---------------------------------------------------------
# 6. Heinrich EV market-share sensitivity
# ---------------------------------------------------------

def plot_heinrich_ev_share() -> None:
    """
    Create three EV market-share plots.

    Figures:
        1. DSO net benefit
        2. Total VCG payments
        3. Aggregator profit per EV
    """

    rows = load_experiment_results(
        filename="heinrich_ev_share.csv",
        experiment="ev_share",
    )

    # Heinrich baseline: 101 EVs out of 169
    baseline_share = 100.0 * 101 / 169

    xlabel = "EV1 share of total EV fleet (%)"

    baseline_label = "Baseline: 101 / 68 EVs"

    note = (
        "Synthetic fleet-size scaling; "
        "not an exact Heinrich replication."
    )

    x_ticks = [0, 20, 40, 60, 80, 100]

    # Plot 4: DSO net benefit
    plot_sensitivity(
        rows=rows,
        metric="dso_net_benefit_eur",
        ylabel="DSO net benefit (EUR)",
        title="DSO Net Benefit vs. EV Market Share",
        filename="heinrich_ev_share_dso_benefit",
        xlabel=xlabel,
        baseline_x=baseline_share,
        baseline_label=baseline_label,
        synthetic_note=note,
        x_ticks=x_ticks,
    )

    # Plot 5: VCG payments
    plot_sensitivity(
        rows=rows,
        metric="total_payments_eur",
        ylabel="Total VCG payments (EUR)",
        title="VCG Payments vs. EV Market Share",
        filename="heinrich_ev_share_vcg_payments",
        xlabel=xlabel,
        baseline_x=baseline_share,
        baseline_label=baseline_label,
        synthetic_note=note,
        x_ticks=x_ticks,
    )

    # -----------------------------------------------------
    # Plot 6: Aggregator profit per EV
    # -----------------------------------------------------

    shares = [row["x_value"] for row in rows]

    fig, ax = plt.subplots(figsize=(8, 5))

    for aggregator in ("EV1", "EV2"):

        # Missing providers have no defined profit per EV
        profits = []

        for row in rows:

            profit = row["profit_per_asset_eur"].get(
                aggregator
            )

            if profit is None:
                profits.append(float("nan"))
            else:
                profits.append(float(profit))

        ax.plot(
            shares,
            profits,
            marker="o",
            markersize=3.5,
            linewidth=1.8,
            label=f"{aggregator} profit per EV",
        )

    # Mark original market share
    ax.axvline(
        x=baseline_share,
        linestyle="--",
        linewidth=1.2,
        alpha=0.7,
        label=baseline_label,
    )

    # Plot labels
    ax.set_title(
        "Aggregator Profit per EV vs. EV Market Share",
        fontsize=12,
        fontweight="bold",
    )

    ax.set_xlabel(xlabel)
    ax.set_ylabel("Aggregator profit per EV (EUR)")

    ax.set_xlim(-2, 102)
    ax.set_xticks(x_ticks)

    ax.grid(True, alpha=0.25)
    ax.legend()

    fig.text(
        0.5,
        0.015,
        "Synthetic costs; missing providers have "
        "no defined profit per EV.",
        ha="center",
        fontsize=8,
    )

    fig.tight_layout(rect=(0, 0.05, 1, 1))

    save_figure(
        fig,
        "heinrich_ev_share_profit_per_ev",
    )

    print("EV-share figures generated successfully.")


# ---------------------------------------------------------
# 7. Main entry point
# ---------------------------------------------------------

def main() -> None:
    """
    Generate all Heinrich experiment visualizations.
    """

    print("=" * 60)
    print("CLS MARKET STUDY - VISUALIZATION")
    print("=" * 60)

    # Experiment 1: Outage compensation
    print("\n[1/2] Lost-load sensitivity")
    plot_heinrich_lost_load()

    # Experiment 2: EV market shares
    print("\n[2/2] EV market-share sensitivity")
    plot_heinrich_ev_share()

    print("\n" + "=" * 60)
    print("ALL FIGURES GENERATED SUCCESSFULLY")
    print("=" * 60)

    print("Output directory:", FIGURES_DIR)
    print("Total figures: 6")
    print("Total output files: 12")


if __name__ == "__main__":
    main()