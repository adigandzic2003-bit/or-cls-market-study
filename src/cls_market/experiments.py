
"""Run controlled CLS experiments with one shared allocation per scenario."""

import math

from .allocation import solve_allocation
from .metrics import evaluate_outcome
from .models import MarketScenario
from .mechanisms.pab import pay_as_bid
from .mechanisms.uniform import uniform_pricing
from .mechanisms.uni_sided_vcg import uni_sided_vcg


PAYMENT_MECHANISMS = {
    "pay_as_bid": pay_as_bid,
    "uniform_pricing": uniform_pricing,
    "uni_sided_vcg": uni_sided_vcg,
}


def run_comparison(
    scenarios: list[MarketScenario],
    mechanisms: tuple[str, ...] = ("pay_as_bid", "uniform_pricing", "uni_sided_vcg"),
) -> list[dict[str, object]]:
    """
    Evaluate the same reported-cost allocation under different payments.

    This is a fixed-offer comparison, NOT an equilibrium of strategic bidding.
    Each scenario is optimized once and used for all selected mechanisms.

    Args:
        scenarios: Market cases with aggregator offers and DSO cost curves.
        mechanisms: Names of payment rules to compare.

    Returns:
        One result dictionary per scenario and mechanism, with limits,
        payments, true system costs, profits and DSO net benefit in EUR.

    Raises:
        ValueError: If a mechanism name is unknown or an output is inconsistent.
        RuntimeError: If allocation or payment calculation fails.
    """

    # Validate selected payment mechanisms
    unknown = set(mechanisms) - set(PAYMENT_MECHANISMS)
    if unknown:
        raise ValueError(f"Unknown payment mechanism(s): {sorted(unknown)}")

    if len(set(mechanisms)) != len(mechanisms):
        raise ValueError("Mechanism names must be unique")

    # Initialize experiment results
    results = []

    for scenario in scenarios:

        # One common allocation for all payment mechanisms
        try:
            allocation = solve_allocation(scenario)
        except Exception as exc:
            raise RuntimeError(
                f"Allocation failed in scenario {scenario.name!r}"
            ) from exc

        # Check that all aggregators are included
        expected_ids = {agg.aggregator_id for agg in scenario.aggregators}

        if set(allocation.limits_kw) != expected_ids:
            raise ValueError(f"Inconsistent allocation IDs in {scenario.name!r}")

        # Validate optimized power limits
        for agg in scenario.aggregators:
            limit_kw = allocation.limits_kw[agg.aggregator_id]

            if not math.isfinite(limit_kw) or not (
                agg.p_min_kw - 1e-5 <= limit_kw <= agg.p_nom_kw + 1e-5
            ):
                raise ValueError(f"Invalid allocation for {agg.aggregator_id!r}")

        # No-CLS reference -> All aggregators remain at nominal caps
        no_cls_caps_kw = sum(agg.p_nom_kw for agg in scenario.aggregators)
        no_cls_dso_cost_eur = scenario.dso.cost(no_cls_caps_kw)

        # DSO operating costs with optimized allocation
        original_dso_cost_eur = scenario.dso.cost(
            sum(allocation.limits_kw.values())
        )

        # Calculate provided flexibility per aggregator
        flexibility_kw = {
            agg.aggregator_id: agg.p_nom_kw - allocation.limits_kw[agg.aggregator_id]
            for agg in scenario.aggregators
        }

        # Compare selected payment mechanisms
        for name in mechanisms:

            try:
                # Calculate payments using the selected mechanism
                payments = PAYMENT_MECHANISMS[name](scenario, allocation)

                if set(payments.to_aggregators_eur) != expected_ids:
                    raise ValueError("Payment IDs do not match aggregator IDs")

                # Calculate economic outcome metrics
                metrics = evaluate_outcome(scenario, allocation, payments)

            except Exception as exc:
                raise RuntimeError(
                    f"Mechanism {name!r} failed in scenario {scenario.name!r}"
                ) from exc

            # DSO benefit -> Savings relative to the no-CLS reference
            dso_benefit_eur = (
                no_cls_dso_cost_eur - metrics.dso_total_expense_eur
            )

            # Store all relevant experiment results
            results.append({
                "scenario": scenario.name,
                "mechanism": name,
                "allocation_kw": dict(allocation.limits_kw),
                "flexibility_kw": dict(flexibility_kw),
                "total_flexibility_kw": sum(flexibility_kw.values()),
                "reported_objective_eur": allocation.reported_objective_eur,
                "solver_message": allocation.solver_message,
                "payments_eur": dict(payments.to_aggregators_eur),
                "total_payments_eur": metrics.total_payments_eur,
                "aggregator_profit_eur": dict(metrics.aggregator_profit_eur),
                "dso_operating_cost_eur": original_dso_cost_eur,
                "total_true_system_cost_eur": metrics.total_true_system_cost_eur,
                "dso_total_expense_eur": metrics.dso_total_expense_eur,
                "no_cls_dso_cost_eur": no_cls_dso_cost_eur,
                "dso_net_benefit_eur": dso_benefit_eur,
            })

    return results