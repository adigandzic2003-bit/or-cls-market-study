
"""
Heinrich-inspired EV market share sensitivity.

Total EVs: 169
Heaters: 150

The EV fleet is redistributed between EV1 and EV2.
Synthetic exponential cost curves are scaled with fleet size.

This is NOT an exact replication of Heinrich's calibrated curves.
"""

import math
from dataclasses import replace
from pathlib import Path

from cls_market.experiment_cases.heinrich_experiment import (
    AggregatorFit,
    HeinrichFits,
    BASE_EV1,
    BASE_EV2,
    TOTAL_EVS,
    EV_KW_PER_ASSET,
    HEATER_COUNT,
    HEATER_KW_PER_ASSET,
    make_fits_from_existing_data,
    make_ev_share_scenarios,
    make_heinrich_baseline,
    run_heinrich_cases,
    save_heinrich_results_csv,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def scale_ev_fit(
    original: AggregatorFit,
    original_count: int,
    new_count: int,
) -> AggregatorFit:
    """
    Adjust the synthetic cost curve to a new EV fleet size.

    Assumption:
        Cost per EV at an equal relative flexibility level
        stays constant when the fleet size changes.

    Scaling:
        a_new = a_old * scale
        b_new = b_old / scale
    """

    if original_count <= 0:
        raise ValueError("Original EV count must be positive")

    if not 0 <= new_count <= TOTAL_EVS:
        raise ValueError("Invalid new EV count")

    # An empty aggregator is omitted by the scenario builder
    if new_count == 0:
        return original

    scale = new_count / original_count

    return AggregatorFit(
        a_eur=original.a_eur * scale,
        b_per_kw=original.b_per_kw / scale,
        min_cap_fraction=original.min_cap_fraction,
    )


def build_ev_share_scenarios(
    baseline_fits: HeinrichFits,
):
    """
    Build market scenarios with different EV market shares.

    Total EV count and heater portfolio remain unchanged.
    """

    # Generate counts in increments of five
    ev1_counts = set(range(0, TOTAL_EVS + 1, 5))

    # Include the original Heinrich split and the endpoint
    ev1_counts.update({BASE_EV1, TOTAL_EVS})

    # Store separate cost parameters for each scenario
    fits_by_count = {}

    for ev1_count in sorted(ev1_counts):

        ev2_count = TOTAL_EVS - ev1_count

        # Scale EV1 cost curve
        ev1_fit = scale_ev_fit(
            baseline_fits.ev1,
            BASE_EV1,
            ev1_count,
        )

        # Scale EV2 cost curve
        ev2_fit = scale_ev_fit(
            baseline_fits.ev2,
            BASE_EV2,
            ev2_count,
        )

        # Keep heater and DSO parameters unchanged
        fits_by_count[ev1_count] = replace(
            baseline_fits,
            ev1=ev1_fit,
            ev2=ev2_fit,
            calibration_source=(
                baseline_fits.calibration_source
                + "; SYNTHETIC EV SHARE SCALING"
            ),
        )

    # Reuse the scenario generator from heinrich_experiment.py
    return make_ev_share_scenarios(fits_by_count)


def main() -> None:
    """Run the EV share experiment and export results."""

    # 1. Load parameters from our existing CSV database
    fits = make_fits_from_existing_data(
        ev1_id="AGG_101",
        ev2_id="AGG_102",
        heat_id="AGG_011",
        dso_id="DSO_001",
    )

    # 2. Generate scenarios
    scenarios = build_ev_share_scenarios(fits)

    # 3. Check that total nominal capacity stays constant
    expected_nominal_kw = (
        TOTAL_EVS * EV_KW_PER_ASSET
        + HEATER_COUNT * HEATER_KW_PER_ASSET
    )

    for case in scenarios:

        assert case.ev1_count + case.ev2_count == TOTAL_EVS

        nominal_kw = sum(
            agg.p_nom_kw
            for agg in case.scenario.aggregators
        )

        assert math.isclose(
            nominal_kw,
            expected_nominal_kw,
            abs_tol=1e-8,
        )

    # 4. Run uni-sided VCG experiments
    results = run_heinrich_cases(
        cases=scenarios,
        mechanisms=("uni_sided_vcg",),
    )

    # 5. Independently rerun our established baseline
    baseline = run_heinrich_cases(
        [make_heinrich_baseline(fits)]
    )[0]

    reference = next(
        row for row in results
        if row["asset_counts"].get("EV1", 0) == BASE_EV1
    )

    # Verify that EV1=101 reproduces the previous baseline
    for metric in (
        "total_payments_eur",
        "total_flexibility_kw",
        "dso_net_benefit_eur",
    ):
        assert math.isclose(
            float(reference[metric]),
            float(baseline[metric]),
            rel_tol=0,
            abs_tol=0.05,
        ), f"Baseline mismatch: {metric}"

    # 6. Export results
    output = save_heinrich_results_csv(
        rows=results,
        destination=(
            PROJECT_ROOT / "results" / "heinrich_ev_share.csv"
        ),
    )

    # 7. Display results
    print("\n" + "=" * 78)
    print("HEINRICH - EV MARKET SHARE SENSITIVITY")
    print("=" * 78)

    print(
        f"{'EV1':>5}"
        f"{'EV2':>7}"
        f"{'EV1 Share %':>13}"
        f"{'VCG Payments':>17}"
        f"{'DSO Benefit':>17}"
    )

    print("-" * 78)

    for row in results:

        ev1 = row["asset_counts"].get("EV1", 0)
        ev2 = TOTAL_EVS - ev1

        print(
            f"{ev1:>5}"
            f"{ev2:>7}"
            f"{row['x_value']:>13.2f}"
            f"{row['total_payments_eur']:>17.2f}"
            f"{row['dso_net_benefit_eur']:>17.2f}"
        )

    print("\nBaseline consistency check: PASSED")
    print("Scenarios:", len(results))
    print("Results saved to:", output)


if __name__ == "__main__":
    main()