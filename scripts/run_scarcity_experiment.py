
"""
Run controlled market scarcity and concentration experiments.

Outputs:
    results/scarcity_experiment.csv

Important:
    Technical pivotality is measured using an additional
    required-flexibility threshold. The threshold is NOT
    a hard constraint in the original CLS optimizer.
"""

import csv
from pathlib import Path

from cls_market.experiments import run_comparison

from cls_market.experiment_cases.stress import (
    REQUIRED_FLEXIBILITY_KW,
    make_controlled_scarcity_scenarios,
)

from cls_market.experiment_cases.unresolved_questions import (
    evaluate_scarcity,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"


def main() -> None:
    """Evaluate all controlled scarcity scenarios."""

    # 1. Generate controlled markets
    scenarios = make_controlled_scarcity_scenarios()

    results = []

    for scenario in scenarios:

        # 2. Calculate technical scarcity and pivotality
        scarcity = evaluate_scarcity(
            scenario=scenario,
            required_flexibility_kw=REQUIRED_FLEXIBILITY_KW,
        )

        # 3. Run our existing CLS allocation and VCG mechanism
        market_results = run_comparison(
            scenarios=[scenario],
            mechanisms=("uni_sided_vcg",),
        )

        market = market_results[0]

        # 4. Measure market concentration using flexibility shares
        capacities = [
            agg.p_nom_kw - agg.p_min_kw
            for agg in scenario.aggregators
        ]

        total_capacity = sum(capacities)

        shares = [
            capacity / total_capacity
            for capacity in capacities
        ]

        # Herfindahl-Hirschman Index (0 to 1)
        hhi = sum(share**2 for share in shares)

        # 5. Check whether the soft-cost optimizer procures
        #    the required flexibility without enforcing it
        actual_flexibility = float(
            market["total_flexibility_kw"]
        )

        target_met = (
            actual_flexibility + 1e-6
            >= REQUIRED_FLEXIBILITY_KW
        )

        # 6. Store the results
        results.append({
            "scenario": scenario.name,
            "hhi": hhi,
            "required_flexibility_kw":
                REQUIRED_FLEXIBILITY_KW,
            "available_flexibility_kw":
                scarcity.available_flexibility_kw,
            "scarcity_ratio":
                scarcity.scarcity_ratio,
            "technically_feasible":
                scarcity.feasible,
            "pivotal_count":
                len(scarcity.pivotal_aggregators),
            "pivotal_aggregators":
                ";".join(scarcity.pivotal_aggregators),
            "actual_flexibility_kw":
                actual_flexibility,
            "target_met_by_soft_optimization":
                target_met,
            "total_vcg_payments_eur":
                float(market["total_payments_eur"]),
            "dso_net_benefit_eur":
                float(market["dso_net_benefit_eur"]),
            "true_system_cost_eur":
                float(market["total_true_system_cost_eur"]),
            "calibration_source":
                "CONTROLLED SYNTHETIC SCARCITY EXPERIMENT",
        })

    # 7. Save the CSV for later visualization
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    output_path = RESULTS_DIR / "scarcity_experiment.csv"

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0]),
        )

        writer.writeheader()
        writer.writerows(results)

    # 8. Display a compact summary
    print("\n" + "=" * 95)
    print("MARKET SCARCITY AND PIVOTAL AGGREGATORS")
    print("=" * 95)

    print(
        f"{'Scenario':<23}"
        f"{'Ratio':>8}"
        f"{'HHI':>8}"
        f"{'Pivotal':>10}"
        f"{'VCG (EUR)':>15}"
        f"{'DSO benefit':>15}"
        f"{'Target met':>13}"
    )

    print("-" * 95)

    for row in results:

        print(
            f"{row['scenario']:<23}"
            f"{row['scarcity_ratio']:>8.3f}"
            f"{row['hhi']:>8.3f}"
            f"{row['pivotal_count']:>10}"
            f"{row['total_vcg_payments_eur']:>15.2f}"
            f"{row['dso_net_benefit_eur']:>15.2f}"
            f"{str(row['target_met_by_soft_optimization']):>13}"
        )

    print("\nScenarios evaluated:", len(results))
    print("Results saved to:", output_path)

    if len(results) != 12:
        raise AssertionError("Expected exactly 12 scenarios")


if __name__ == "__main__":
    main()