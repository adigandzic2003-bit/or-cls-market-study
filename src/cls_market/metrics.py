
"""Evaluate outcomes using actual costs and transfers separately."""

from dataclasses import dataclass
from .models import Allocation, MarketScenario, Payments


@dataclass(frozen=True)
class OutcomeMetrics:
    total_payments_eur: float
    total_true_system_cost_eur: float
    dso_total_expense_eur: float
    aggregator_profit_eur: dict[str, float]


def evaluate_outcome(scenario: MarketScenario, allocation: Allocation, payments: Payments) -> OutcomeMetrics:
    """
    Calculate resource costs, transfers, provider profits and DSO spending.

    Uses actual aggregator costs instead of reported offer costs.
    Payments are treated as monetary transfers, not additional system costs.

    Args:
        scenario: Market participants and their actual cost functions.
        allocation: Optimized contractual power limits for all aggregators.
        payments: Individual payments calculated by the auction mechanism.

    Returns:
        OutcomeMetrics: Total payments, actual system costs, DSO expenses
                        and individual aggregator profits in EUR.
    """

    # Sum all payments
    total_payments_eur = sum(payments.to_aggregators_eur.values())

    # Sum all optimized power limits
    total_caps_kw = sum(allocation.limits_kw.values())

    # Calculate DSO operating costs
    dso_cost_eur = scenario.dso.cost(total_caps_kw)

    # Initialize actual costs and profits
    true_aggregator_costs_eur = 0.0
    aggregator_profit_eur = {}

    # Iterate over all aggregators
    for agg in scenario.aggregators:

        # Get optimized power limit
        p_lim_kw = allocation.limits_kw[agg.aggregator_id]

        # Calculate ACTUAL costs, not offered costs
        true_cost_eur = agg.true_cost(p_lim_kw)

        # Add actual aggregator costs
        true_aggregator_costs_eur += true_cost_eur

        # Calculate individual profit -> Payment minus actual cost
        aggregator_profit_eur[agg.aggregator_id] = (
            payments.to_aggregators_eur[agg.aggregator_id] - true_cost_eur
        )

    # Calculate actual system costs -> Aggregator costs + DSO costs
    total_true_system_cost_eur = true_aggregator_costs_eur + dso_cost_eur

    # Calculate total DSO expenses -> Payments + DSO costs
    dso_total_expense_eur = total_payments_eur + dso_cost_eur

    return OutcomeMetrics(
        total_payments_eur=total_payments_eur,
        total_true_system_cost_eur=total_true_system_cost_eur,
        dso_total_expense_eur=dso_total_expense_eur,
        aggregator_profit_eur=aggregator_profit_eur,
    )