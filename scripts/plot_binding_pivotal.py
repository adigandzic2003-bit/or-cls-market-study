
"""Publication-oriented visualizations for B3 binding-pivotal experiments.

Inputs:
    results/binding_pivotal.csv
    results/binding_pivotal_summary.csv

Outputs:
    Four plots, each as PNG and PDF in results/figures.
"""

import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"

STRUCTURES = (
    "balanced",
    "moderate",
    "concentrated",
    "dominant",
)

LABELS = {
    "balanced": "Balanced",
    "moderate": "Moderate",
    "concentrated": "Concentrated",
    "dominant": "Dominant",
}

PRICES = (20.0, 40.0, 80.0)


def load_csv(filename: str) -> list[dict]:
    """Load one CSV and fail clearly if it is unavailable."""

    path = RESULTS / filename

    if not path.is_file():
        raise FileNotFoundError(
            f"Missing experiment output: {path}"
        )

    with path.open(
        newline="",
        encoding="utf-8",
    ) as handle:
        return list(csv.DictReader(handle))


def save_plot(fig, filename: str) -> None:
    """Save both raster and vector versions."""

    FIGURES.mkdir(parents=True, exist_ok=True)

    for extension in ("png", "pdf"):

        output = FIGURES / f"{filename}.{extension}"

        fig.savefig(
            output,
            dpi=250,
            bbox_inches="tight",
        )

        print(f"Saved: {output.name}")

    plt.close(fig)


def get_case(
    rows: list[dict],
    structure: str,
    available: float,
    required: float,
    price: float,
) -> dict:
    """Select exactly one original experiment row."""

    selected = [
        row for row in rows
        if row["structure"] == structure
        and float(row["available_kw"]) == available
        and float(row["required_kw"]) == required
        and float(row["reserve_price_eur_per_kw"]) == price
    ]

    if len(selected) != 1:
        raise ValueError(
            "Expected one row for "
            f"{structure}, F={available}, R={required}, M={price}; "
            f"found {len(selected)}"
        )

    return selected[0]


def get_summary(
    rows: list[dict],
    available: float,
    required: float,
    price: float,
) -> dict:
    """Select exactly one paired concentration comparison."""

    selected = [
        row for row in rows
        if float(row["available_kw"]) == available
        and float(row["required_kw"]) == required
        and float(row["reserve_price_eur_per_kw"]) == price
    ]

    if len(selected) != 1:
        raise ValueError(
            f"Missing comparison F={available}, "
            f"R={required}, M={price}"
        )

    return selected[0]


def plot_vcg_vs_concentration(rows: list[dict]) -> None:
    """VCG transfers at F=100 kW and R=60 kW."""

    fig, ax = plt.subplots(figsize=(8, 5))

    for price in PRICES:

        cases = [
            get_case(
                rows, structure,
                100.0, 60.0, price,
            )
            for structure in STRUCTURES
        ]

        hhi = [
            float(case["hhi"])
            for case in cases
        ]

        vcg = [
            float(case["total_vcg_eur"])
            for case in cases
        ]

        ax.plot(
            hhi,
            vcg,
            marker="o",
            linewidth=2,
            label=f"Reserve price: €{price:g}/kW",
        )

    ax.set(
        title="VCG payments vs. market concentration",
        xlabel="Herfindahl-Hirschman Index (HHI)",
        ylabel="Total VCG payments (EUR)",
    )

    ax.legend()
    ax.grid(alpha=0.25)

    fig.text(
        0.5, 0.005,
        "Binding requirement: 60 kW; available flexibility: 100 kW.",
        ha="center",
        fontsize=9,
    )

    save_plot(fig, "b3_vcg_concentration")


def plot_vcg_vs_requirement(rows: list[dict]) -> None:
    """Show how required flexibility changes the concentration effect."""

    fig, ax = plt.subplots(figsize=(8, 5))

    requirements = (40.0, 60.0, 80.0, 140.0)

    for structure in STRUCTURES:

        values = [
            float(
                get_case(
                    rows,
                    structure,
                    100.0,
                    required,
                    40.0,
                )["total_vcg_eur"]
            )
            for required in requirements
        ]

        ax.plot(
            requirements,
            values,
            marker="o",
            linewidth=2,
            label=LABELS[structure],
        )

    ax.axvline(
        100.0,
        linestyle="--",
        linewidth=1.5,
        color="gray",
        label="Available flexibility: 100 kW",
    )

    ax.set(
        title="VCG payments vs. binding flexibility requirement",
        xlabel="Required flexibility (kW)",
        ylabel="Total VCG payments (EUR)",
    )

    ax.legend()
    ax.grid(alpha=0.25)

    fig.text(
        0.5, 0.005,
        "Available flexibility: 100 kW; reserve price: €40/kW.",
        ha="center",
        fontsize=9,
    )

    save_plot(fig, "b3_vcg_requirement")


def plot_concentration_heatmap(summary: list[dict]) -> None:
    """Dominant-minus-balanced VCG payment difference."""

    available_levels = (80.0, 100.0, 120.0)
    requirements = (40.0, 60.0, 80.0, 140.0)

    differences = np.zeros(
        (len(available_levels), len(requirements))
    )

    for i, available in enumerate(available_levels):

        for j, required in enumerate(requirements):

            row = get_summary(
                summary,
                available,
                required,
                40.0,
            )

            differences[i, j] = float(
                row["vcg_change_eur"]
            )

    fig, ax = plt.subplots(figsize=(8, 4.8))

    image = ax.imshow(
        differences,
        aspect="auto",
        cmap="YlGnBu",
        vmin=0,
    )

    ax.set_xticks(
        range(len(requirements)),
        [f"{value:g}" for value in requirements],
    )

    ax.set_yticks(
        range(len(available_levels)),
        [f"{value:g}" for value in available_levels],
    )

    ax.set(
        title="Concentration premium under binding requirements",
        xlabel="Required flexibility (kW)",
        ylabel="Available market flexibility (kW)",
    )

    threshold = (
        float(differences.min())
        + float(differences.max())
    ) / 2.0

    for i in range(len(available_levels)):

        for j in range(len(requirements)):

            value = differences[i, j]

            ax.text(
                j, i,
                f"€{value:,.1f}",
                ha="center",
                va="center",
                color=(
                    "white"
                    if value > threshold
                    else "black"
                ),
                fontsize=10,
            )

    colorbar = fig.colorbar(image, ax=ax)

    colorbar.set_label(
        "Dominant minus balanced VCG payments (EUR)"
    )

    fig.text(
        0.5, 0.005,
        "External reserve price: €40/kW. "
        "All scenarios use the same normalized cost curves.",
        ha="center",
        fontsize=9,
    )

    save_plot(fig, "b3_concentration_heatmap")


def plot_pivotal_counterfactual(rows: list[dict]) -> None:
    """
    AGG_1 payment and external reserve when AGG_1 is removed.

    A pivotal provider cannot be replaced by other aggregators
    alone. Counterfactual reserve makes the comparison feasible.
    """

    cases = [
        get_case(
            rows,
            structure,
            100.0,
            60.0,
            40.0,
        )
        for structure in STRUCTURES
    ]

    payments = [
        float(
            json.loads(
                case["payments_eur"]
            )["AGG_1"]
        )
        for case in cases
    ]

    reserves = [
        float(
            json.loads(
                case["counterfactual_reserve_kw"]
            )["AGG_1"]
        )
        for case in cases
    ]

    pivotal = [
        "AGG_1" in case["pivotal_ids"].split(";")
        for case in cases
    ]

    x = np.arange(len(STRUCTURES))

    fig, axes = plt.subplots(
        1, 2,
        figsize=(11, 4.8),
    )

    axes[0].bar(x, payments)

    axes[0].set(
        title="Individual VCG payment to AGG_1",
        ylabel="Payment (EUR)",
    )

    axes[1].bar(x, reserves)

    axes[1].set(
        title="Reserve needed without AGG_1",
        ylabel="Counterfactual reserve (kW)",
    )

    for ax in axes:

        ax.set_xticks(
            x,
            [LABELS[name] for name in STRUCTURES],
            rotation=15,
        )

        ax.grid(
            axis="y",
            alpha=0.25,
        )

    axes[1].set_ylim(0, max(reserves) * 1.2)
    for i, is_pivotal in enumerate(pivotal):

        if is_pivotal:

            axes[1].annotate(
                "Pivotal",
                (i, reserves[i]),
                xytext=(0, 6),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )

    fig.suptitle(
        "VCG externality and technical pivotality",
        fontweight="bold",
    )

    fig.text(
        0.5, 0.005,
        "F=100 kW; R=60 kW; reserve price €40/kW. "
        "Pivotality refers to the no-reserve market.",
        ha="center",
        fontsize=9,
    )

    fig.tight_layout(rect=(0, 0.06, 1, 0.94))

    save_plot(fig, "b3_pivotal_counterfactual")


def main() -> None:

    print("=" * 65)
    print("B3 VISUALIZATION")
    print("=" * 65)

    rows = load_csv("binding_pivotal.csv")
    summary = load_csv("binding_pivotal_summary.csv")

    if len(rows) != 144 or len(summary) != 36:
        raise ValueError(
            f"Expected 144/36 rows, got "
            f"{len(rows)}/{len(summary)}"
        )

    plot_vcg_vs_concentration(rows)
    plot_vcg_vs_requirement(rows)
    plot_concentration_heatmap(summary)
    plot_pivotal_counterfactual(rows)

    print("\nFour figures created.")
    print("Eight PNG/PDF output files generated.")
    print(f"Directory: {FIGURES}")


if __name__ == "__main__":
    main()