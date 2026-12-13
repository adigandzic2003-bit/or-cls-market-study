
"""B3 research experiment: binding flexibility needs and priced backup.

Creates 144 scenarios and 36 controlled structure comparisons.
Original Heinrich and scarcity experiments are left untouched.
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

from cls_market.experiment_cases.binding_requirement import (
    run_binding_vcg,
)

from cls_market.experiment_cases.stress import (
    MARKET_STRUCTURES,
    make_controlled_scarcity_scenarios,
)

from cls_market.experiment_cases.unresolved_questions import (
    evaluate_scarcity,
)


ROOT = Path(__file__).resolve().parents[1]

REQUIREMENTS_KW = (
    40.0,
    60.0,
    80.0,
    140.0,
)

RESERVE_PRICES_EUR_PER_KW = (
    20.0,
    40.0,
    80.0,
)


def save_csv(
    path: Path,
    records: list[dict],
) -> None:
    """Save experiment records with JSON-encoded nested values."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=list(records[0]),
        )

        writer.writeheader()

        for row in records:
            writer.writerow({
                key: json.dumps(
                    value,
                    sort_keys=True,
                )
                if isinstance(
                    value,
                    (dict, list, tuple),
                )
                else value
                for key, value in row.items()
            })


def main() -> None:

    all_rows = []
    groups = defaultdict(dict)

    for scenario in make_controlled_scarcity_scenarios():

        structure, flex_label = scenario.name.split("_F")
        available_kw = float(flex_label)

        shares = MARKET_STRUCTURES[structure]
        hhi = sum(share**2 for share in shares)

        for required in REQUIREMENTS_KW:

            diagnosis = evaluate_scarcity(
                scenario,
                required,
            )

            for reserve_price in RESERVE_PRICES_EUR_PER_KW:

                outcome = run_binding_vcg(
                    scenario,
                    required,
                    reserve_price,
                )

                # The physical requirement must always be met.
                if (
                    outcome["total_supplied_kw"]
                    < required - 1e-5
                ):
                    raise AssertionError(
                        "Binding requirement not fulfilled"
                    )

                row = {
                    "scenario": scenario.name,
                    "structure": structure,
                    "available_kw": available_kw,
                    "required_kw": required,
                    "reserve_price_eur_per_kw":
                        reserve_price,
                    "hhi": hhi,
                    "scarcity_ratio":
                        diagnosis.scarcity_ratio,
                    "feasible_without_reserve":
                        diagnosis.feasible,
                    "pivotal_count": (
                        len(
                            diagnosis.pivotal_aggregators
                        )
                        if diagnosis.feasible
                        else None
                    ),
                    "pivotal_ids": (
                        ";".join(
                            diagnosis.pivotal_aggregators
                        )
                        if diagnosis.feasible
                        else "UNDEFINED"
                    ),
                    "market_flex_kw":
                        outcome["market_flex_kw"],
                    "reserve_kw":
                        outcome["reserve_kw"],
                    "total_supplied_kw":
                        outcome["total_supplied_kw"],
                    "total_vcg_eur":
                        outcome["total_vcg_eur"],
                    "dso_net_benefit_eur":
                        outcome["dso_net_benefit_eur"],
                    "true_system_cost_eur":
                        outcome["true_system_cost_eur"],
                    "dso_total_expense_eur":
                        outcome["dso_total_expense_eur"],
                    "no_cls_expense_eur":
                        outcome["no_cls_expense_eur"],
                    "payments_eur":
                        outcome["payments_eur"],
                    "counterfactual_reserve_kw":
                        outcome["counterfactual_reserve_kw"],
                    "model":
                        "B3_BINDING_WITH_PHYSICAL_RESERVE",
                }

                all_rows.append(row)

                groups[
                    (
                        available_kw,
                        required,
                        reserve_price,
                    )
                ][structure] = row

    # Compare market structures under otherwise identical inputs.
    summary = []

    for (
        available,
        required,
        reserve_price,
    ), group in sorted(groups.items()):

        balanced = group["balanced"]
        dominant = group["dominant"]

        payments = [
            group[name]["total_vcg_eur"]
            for name in MARKET_STRUCTURES
        ]

        resources = [
            group[name]["true_system_cost_eur"]
            for name in MARKET_STRUCTURES
        ]

        procurement = [
            group[name]["market_flex_kw"]
            for name in MARKET_STRUCTURES
        ]

        backup = [
            group[name]["reserve_kw"]
            for name in MARKET_STRUCTURES
        ]

        # Controlled comparison: physical outcomes should
        # remain equal under homogeneous normalized costs.
        if max(resources) - min(resources) > 0.1:
            raise AssertionError(
                "Resource costs differ across controlled structures"
            )

        if max(procurement) - min(procurement) > 0.05:
            raise AssertionError(
                "Market procurement differs across controlled structures"
            )

        if max(backup) - min(backup) > 0.05:
            raise AssertionError(
                "Reserve dispatch differs across controlled structures"
            )

        delta = (
            dominant["total_vcg_eur"]
            - balanced["total_vcg_eur"]
        )

        summary.append({
            "available_kw": available,
            "required_kw": required,
            "reserve_price_eur_per_kw": reserve_price,
            "scarcity_ratio":
                required / available,
            "feasible_without_reserve":
                balanced["feasible_without_reserve"],
            "balanced_pivotal_count":
                balanced["pivotal_count"],
            "dominant_pivotal_count":
                dominant["pivotal_count"],
            "balanced_vcg_eur":
                balanced["total_vcg_eur"],
            "dominant_vcg_eur":
                dominant["total_vcg_eur"],
            "vcg_change_eur": delta,
            "vcg_change_pct": (
                100.0 * delta
                / balanced["total_vcg_eur"]
                if balanced["total_vcg_eur"] > 1e-9
                else None
            ),
            "monotonic_non_decreasing": all(
                right >= left - 0.05
                for left, right in zip(
                    payments,
                    payments[1:],
                )
            ),
            "resource_cost_spread_eur":
                max(resources) - min(resources),
            "market_procurement_spread_kw":
                max(procurement) - min(procurement),
        })

    output = ROOT / "results"

    save_csv(
        output / "binding_pivotal.csv",
        all_rows,
    )

    save_csv(
        output / "binding_pivotal_summary.csv",
        summary,
    )

    positive = sum(
        row["vcg_change_eur"] > 0.05
        for row in summary
    )

    flat = sum(
        abs(row["vcg_change_eur"]) <= 0.05
        for row in summary
    )

    negative = len(summary) - positive - flat

    backup_cases = sum(
        row["reserve_kw"] > 0.001
        for row in all_rows
    )

    print("\n" + "=" * 66)
    print("B3: BINDING REQUIREMENT AND PIVOTAL AGGREGATORS")
    print("=" * 66)

    print(f"Scenarios:                    {len(all_rows)}")
    print(f"Controlled comparisons:       {len(summary)}")

    print(
        f"Positive / flat / negative:  "
        f"{positive} / {flat} / {negative}"
    )

    print(
        f"Cases using actual reserve:  {backup_cases}"
    )

    print(
        "Feasibility and cost invariance checks: PASSED"
    )

    print("Saved: results/binding_pivotal.csv")
    print("Saved: results/binding_pivotal_summary.csv")

    assert len(all_rows) == 144
    assert len(summary) == 36


if __name__ == "__main__":
    main()