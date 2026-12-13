
"""
Robustness analysis for market concentration and VCG payments.

108 synthetic experiments:
    3 aggregator cost levels
    3 aggregator cost exponents
    3 flexibility levels
    4 market structures

Independent analytical checks are performed for every
scenario, including VCG counterfactual payments.

No changes to the existing CLS optimization are required.
"""

import csv
from collections import defaultdict
from pathlib import Path

from cls_market.models import Aggregator, DSO, MarketScenario
from cls_market.experiments import run_comparison

from cls_market.experiment_cases.stress import (
    FLEXIBILITY_LEVELS_KW,
    MARKET_STRUCTURES,
    REQUIRED_FLEXIBILITY_KW,
    TOTAL_NOMINAL_KW,
)

from cls_market.experiment_cases.unresolved_questions import (
    evaluate_scarcity,
)


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"

COST_LEVELS = (4.0, 8.0, 16.0)
COST_EXPONENTS = (1.5, 2.0, 3.0)

DSO_COEFFICIENT = 0.04


def make_market(
    name: str,
    shares: tuple[float, ...],
    total_flex_kw: float,
    cost_level: float,
    exponent: float,
) -> MarketScenario:
    """Build a market with identical normalized cost parameters."""

    aggregators = []

    for index, share in enumerate(shares, start=1):

        nominal_kw = TOTAL_NOMINAL_KW * share
        max_flex_kw = total_flex_kw * share
        minimum_kw = nominal_kw - max_flex_kw

        def cost(
            limit_kw: float,
            nominal: float = nominal_kw,
            maximum: float = max_flex_kw,
            c: float = cost_level,
            r: float = exponent,
        ) -> float:

            procured = max(0.0, nominal - limit_kw)

            return c * procured**r / maximum**(r - 1.0)

        aggregators.append(
            Aggregator(
                aggregator_id=f"AGG_{index}",
                p_min_kw=minimum_kw,
                p_nom_kw=nominal_kw,
                true_cost=cost,
                offer_cost=cost,
            )
        )

    return MarketScenario(
        name=name,
        aggregators=tuple(aggregators),
        dso=DSO(
            lambda total_caps: (
                DSO_COEFFICIENT * total_caps**2
            )
        ),
    )


def analytical_optimum(
    available_kw: float,
    cost_level: float,
    exponent: float,
) -> float:
    """
    Independently optimize aggregate flexibility Q.

    C(Q) = c * Q^r / F^(r-1)
           + d * (N-Q)^2

    Convex objective for r > 1.

    A bisection search solves its first-order condition,
    respecting the aggregate availability bound.
    """

    if available_kw <= 0:
        return 0.0

    c = cost_level
    r = exponent
    f = available_kw
    d = DSO_COEFFICIENT
    n = TOTAL_NOMINAL_KW

    def derivative(q: float) -> float:
        return (
            c * r * (q / f)**(r - 1.0)
            - 2.0 * d * (n - q)
        )

    # The upper physical flexibility bound can be optimal.
    if derivative(f) <= 0:
        return f

    low = 0.0
    high = f

    for _ in range(90):

        middle = (low + high) / 2.0

        if derivative(middle) > 0:
            high = middle
        else:
            low = middle

    return (low + high) / 2.0


def analytical_system_cost(
    available_kw: float,
    cost_level: float,
    exponent: float,
) -> float:
    """Calculate minimum resource cost independently."""

    q = analytical_optimum(
        available_kw,
        cost_level,
        exponent,
    )

    return (
        cost_level * q**exponent
        / available_kw**(exponent - 1.0)
        + DSO_COEFFICIENT * (TOTAL_NOMINAL_KW - q)**2
    )


def analytical_total_vcg(
    shares: tuple[float, ...],
    available_kw: float,
    cost_level: float,
    exponent: float,
) -> float:
    """Sum analytical VCG externalities of all providers."""

    f = available_kw
    c = cost_level
    r = exponent
    d = DSO_COEFFICIENT
    n = TOTAL_NOMINAL_KW

    q = analytical_optimum(f, c, r)

    total_payments = 0.0

    for share in shares:

        remaining_f = f * (1.0 - share)

        q_without = analytical_optimum(
            remaining_f,
            c,
            r,
        )

        original_other_cost = (
            c * q**r / f**(r - 1.0) * (1.0 - share)
            + d * (n - q)**2
        )

        counterfactual_other_cost = (
            c * q_without**r
            / remaining_f**(r - 1.0)
            + d * (n - q_without)**2
        )

        total_payments += (
            counterfactual_other_cost
            - original_other_cost
        )

    return total_payments


def write_csv(path: Path, rows: list[dict]) -> None:
    """Write a reproducible results table."""

    if not rows:
        raise ValueError("No experiment results")

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=list(rows[0]),
        )

        writer.writeheader()
        writer.writerows(rows)


def main() -> None:

    rows = []
    grouped = defaultdict(dict)

    for cost_level in COST_LEVELS:

        for exponent in COST_EXPONENTS:

            for available_kw in FLEXIBILITY_LEVELS_KW:

                for structure, shares in MARKET_STRUCTURES.items():

                    name = (
                        f"{structure}_F{available_kw:g}"
                        f"_C{cost_level:g}"
                        f"_R{exponent:g}"
                    )

                    scenario = make_market(
                        name,
                        shares,
                        available_kw,
                        cost_level,
                        exponent,
                    )

                    # Existing numerical CLS mechanism
                    result = run_comparison(
                        [scenario],
                        mechanisms=("uni_sided_vcg",),
                    )[0]

                    # Additional diagnostic scarcity assumption
                    scarcity = evaluate_scarcity(
                        scenario,
                        REQUIRED_FLEXIBILITY_KW,
                    )

                    # Independent reference calculations
                    expected_flex = analytical_optimum(
                        available_kw,
                        cost_level,
                        exponent,
                    )

                    expected_cost = analytical_system_cost(
                        available_kw,
                        cost_level,
                        exponent,
                    )

                    expected_vcg = analytical_total_vcg(
                        shares,
                        available_kw,
                        cost_level,
                        exponent,
                    )

                    actual_flex = float(
                        result["total_flexibility_kw"]
                    )

                    actual_cost = float(
                        result["total_true_system_cost_eur"]
                    )

                    actual_vcg = float(
                        result["total_payments_eur"]
                    )

                    # Check our numerical solution against
                    # independently derived reference results.
                    if abs(actual_flex - expected_flex) > 0.05:
                        raise AssertionError(
                            f"{name}: allocation mismatch "
                            f"{actual_flex} vs {expected_flex}"
                        )

                    if abs(actual_cost - expected_cost) > 0.20:
                        raise AssertionError(
                            f"{name}: resource cost mismatch "
                            f"{actual_cost} vs {expected_cost}"
                        )

                    if abs(actual_vcg - expected_vcg) > 0.30:
                        raise AssertionError(
                            f"{name}: VCG mismatch "
                            f"{actual_vcg} vs {expected_vcg}"
                        )

                    hhi = sum(share**2 for share in shares)

                    row = {
                        "scenario": name,
                        "structure": structure,
                        "total_flex_kw": available_kw,
                        "cost_level": cost_level,
                        "cost_exponent": exponent,
                        "hhi": hhi,
                        "scarcity_ratio": scarcity.scarcity_ratio,
                        "pivotal_count": len(
                            scarcity.pivotal_aggregators
                        ),
                        "pivotal_aggregators": ";".join(
                            scarcity.pivotal_aggregators
                        ),
                        "optimal_flex_kw": actual_flex,
                        "true_system_cost_eur": actual_cost,
                        "total_vcg_eur": actual_vcg,
                        "dso_net_benefit_eur": float(
                            result["dso_net_benefit_eur"]
                        ),
                        "target_met": (
                            actual_flex + 1e-6
                            >= REQUIRED_FLEXIBILITY_KW
                        ),
                        "analytical_vcg_eur": expected_vcg,
                    }

                    rows.append(row)

                    grouped[
                        (cost_level, exponent, available_kw)
                    ][structure] = row

    # Compare concentration structures at fixed conditions.
    summary = []

    structure_order = list(MARKET_STRUCTURES)

    for (c, r, f), by_structure in sorted(grouped.items()):

        baseline = by_structure["balanced"]
        dominant = by_structure["dominant"]

        payments = [
            by_structure[name]["total_vcg_eur"]
            for name in structure_order
        ]

        costs = [
            by_structure[name]["true_system_cost_eur"]
            for name in structure_order
        ]

        allocations = [
            by_structure[name]["optimal_flex_kw"]
            for name in structure_order
        ]

        delta_payment = (
            dominant["total_vcg_eur"]
            - baseline["total_vcg_eur"]
        )

        percentage = (
            100.0 * delta_payment
            / baseline["total_vcg_eur"]
        )

        monotonic = all(
            right > left + 1e-6
            for left, right in zip(payments, payments[1:])
        )

        cost_spread = max(costs) - min(costs)
        flex_spread = max(allocations) - min(allocations)

        # These invariants follow from the common normalized
        # cost structure, regardless of concentration.
        if cost_spread > 0.20:
            raise AssertionError(
                f"Resource costs vary too much: C={c}, R={r}, F={f}"
            )

        if flex_spread > 0.05:
            raise AssertionError(
                f"Procurement varies too much: C={c}, R={r}, F={f}"
            )

        summary.append({
            "cost_level": c,
            "cost_exponent": r,
            "total_flex_kw": f,
            "balanced_vcg_eur":
                baseline["total_vcg_eur"],
            "dominant_vcg_eur":
                dominant["total_vcg_eur"],
            "vcg_change_eur": delta_payment,
            "vcg_change_pct": percentage,
            "strictly_increasing_vcg": monotonic,
            "resource_cost_spread_eur": cost_spread,
            "procurement_spread_kw": flex_spread,
        })

    # Save both complete and paired-comparison outputs.
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    write_csv(
        RESULTS_DIR / "scarcity_robustness.csv",
        rows,
    )

    write_csv(
        RESULTS_DIR / "scarcity_robustness_summary.csv",
        summary,
    )

    # Report results without presupposing the outcome.
    positive = sum(
        row["vcg_change_eur"] > 0
        for row in summary
    )

    monotonic_count = sum(
        row["strictly_increasing_vcg"]
        for row in summary
    )

    percentages = [
        row["vcg_change_pct"]
        for row in summary
    ]

    print("\n" + "=" * 70)
    print("SCARCITY ROBUSTNESS STUDY")
    print("=" * 70)

    print(f"Simulations:               {len(rows)}")
    print(f"Controlled comparisons:    {len(summary)}")
    print(f"Positive concentration effects: {positive}/{len(summary)}")
    print(f"Strictly increasing VCG:   {monotonic_count}/{len(summary)}")

    print(
        f"VCG percentage change:     "
        f"{min(percentages):.2f}% to {max(percentages):.2f}%"
    )

    print("\nAnalytical reference checks: PASSED")
    print("Resource-cost invariance: PASSED")
    print("Procurement invariance: PASSED")

    print("\nFiles saved:")
    print(" - results/scarcity_robustness.csv")
    print(" - results/scarcity_robustness_summary.csv")

    if len(rows) != 108 or len(summary) != 27:
        raise AssertionError("Unexpected experiment count")


if __name__ == "__main__":
    main()