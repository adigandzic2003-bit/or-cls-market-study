
"""Run Heinrich baseline using our existing synthetic CSV database."""

from cls_market.experiment_cases.heinrich_experiment import (
    make_fits_from_existing_data,
    make_heinrich_baseline,
    run_heinrich_cases,
    save_heinrich_results_csv,
)


def main() -> None:
    """
    Run our Heinrich-inspired baseline experiment.

    Steps:
        1. Load synthetic cost parameters from existing CSV files.
        2. Adapt parameters to Heinrich's three portfolios.
        3. Build the baseline market.
        4. Run allocation and uni-sided VCG.
        5. Display and export the results.
    """

    # STEP 1: Load parameters from the existing CSV database
    fits = make_fits_from_existing_data(
        ev1_id="AGG_101",
        ev2_id="AGG_102",
        heat_id="AGG_011",
        dso_id="DSO_001",
    )

    # STEP 2: Build the Heinrich baseline
    baseline = make_heinrich_baseline(fits)

    # STEP 3: Run allocation and uni-sided VCG payments
    results = run_heinrich_cases(
        cases=[baseline],
        mechanisms=("uni_sided_vcg",),
    )

    # STEP 4: Display experiment results
    print("\n" + "=" * 60)
    print("HEINRICH-INSPIRED BASELINE EXPERIMENT")
    print("=" * 60)

    print("\nCalibration source:")
    print(fits.calibration_source)

    for result in results:
        print("\nScenario:", result["scenario"])
        print("Mechanism:", result["mechanism"])

        print("\nAllocation (kW):")
        for aggregator, value in result["allocation_kw"].items():
            print(f"  {aggregator}: {float(value):.2f}")

        print("\nFlexibility (kW):")
        for aggregator, value in result["flexibility_kw"].items():
            print(f"  {aggregator}: {float(value):.2f}")

        print("\nPayments (EUR):")
        for aggregator, value in result["payments_eur"].items():
            print(f"  {aggregator}: {float(value):.2f}")

        print("\nAggregator profits (EUR):")
        for aggregator, value in result["aggregator_profit_eur"].items():
            print(f"  {aggregator}: {float(value):.2f}")

        print("\nDSO results:")
        print(
            "  No-CLS DSO cost: "
            f"{result['no_cls_dso_cost_eur']:.2f} EUR"
        )
        print(
            "  Total payments: "
            f"{result['total_payments_eur']:.2f} EUR"
        )
        print(
            "  Total DSO expense: "
            f"{result['dso_total_expense_eur']:.2f} EUR"
        )
        print(
            "  Net DSO benefit: "
            f"{result['dso_net_benefit_eur']:.2f} EUR"
        )

    # STEP 5: Save results to CSV for Excel or Python analysis
    output_path = save_heinrich_results_csv(
        rows=results,
        destination="results/heinrich_baseline.csv",
    )

    print("\nResults saved to:", output_path)
    print("\nExperiment finished successfully.")


if __name__ == "__main__":
    main()