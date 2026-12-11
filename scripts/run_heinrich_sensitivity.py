"""Run Heinrich-inspired lost-load sensitivity with 21 scenarios.

The cost curves come from rescaled synthetic CSV profiles, not calibrated
original Heinrich data. The DSO-cost scaling assumes outage compensation
is the sole modeled DSO operating-cost component.
"""

from pathlib import Path

from cls_market.experiment_cases.heinrich_experiment import (
    make_fits_from_existing_data,
    make_heinrich_baseline,
    make_lost_load_scenarios,
    run_heinrich_cases,
    save_heinrich_results_csv,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Run 21 lost-load cases, validate baseline, and export results."""
    # Reuse the repository's existing synthetic aggregator and DSO CSVs.
    fits = make_fits_from_existing_data(
        ev1_id="AGG_101",
        ev2_id="AGG_102",
        heat_id="AGG_011",
        dso_id="DSO_001",
    )

    # 0.00, 0.05, 0.10, ..., 1.00 eurocent/customer/minute.
    lost_load_rates = [i / 20 for i in range(21)]
    scenarios = make_lost_load_scenarios(
        baseline_fits=fits,
        eurocent_per_customer_min=lost_load_rates,
    )
    results = run_heinrich_cases(
        cases=scenarios,
        mechanisms=("uni_sided_vcg",),
    )

    print("\nHEINRICH - LOST LOAD SENSITIVITY")
    print("-" * 85)
    print(
        f"{'Rate (ct/min)':<17}"
        f"{'Flexibility (kW)':<21}"
        f"{'Payments (EUR)':<20}"
        f"{'DSO benefit (EUR)':<20}"
    )
    print("-" * 85)

    for result in results:
        print(
            f"{float(result['x_value']):<17.2f}"
            f"{float(result['total_flexibility_kw']):<21.2f}"
            f"{float(result['total_payments_eur']):<20.2f}"
            f"{float(result['dso_net_benefit_eur']):<20.2f}"
        )

    # Verify that the 0.50 case reproduces the separate baseline run.
    baseline = run_heinrich_cases([make_heinrich_baseline(fits)])[0]
    sensitivity_baseline = next(
        row for row in results if abs(float(row["x_value"]) - 0.5) < 1e-9
    )
    for key in (
            "dso_net_benefit_eur",
            "total_payments_eur",
            "total_flexibility_kw",
    ):
        if abs(float(baseline[key]) - float(sensitivity_baseline[key])) >= 0.01:
            raise AssertionError(f"Baseline consistency check failed: {key}")

    print("\nBaseline consistency check: PASSED")

    output_path = save_heinrich_results_csv(
        rows=results,
        destination=PROJECT_ROOT / "results" / "heinrich_lost_load.csv",
    )
    print("Results saved to:", output_path)
    print("Scenarios:", len(results))


if __name__ == "__main__":
    main()