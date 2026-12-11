
"""Independent hand calculations for economic outcome metrics."""

import pytest

from cls_market.metrics import evaluate_outcome
from cls_market.models import (
    Aggregator,
    Allocation,
    DSO,
    MarketScenario,
    Payments,
)


def test_transfers_are_not_social_costs() -> None:
    """
    Independent hand calculation.

    Aggregator true cost = 10 - 5 = 5 EUR
    DSO operating cost = 5 EUR
    Payment = 100 EUR

    True system cost = 5 + 5 = 10 EUR
    DSO total expense = 100 + 5 = 105 EUR
    Aggregator profit = 100 - 5 = 95 EUR
    """

    curve = lambda p: 10.0 - p

    aggregator = Aggregator(
        "A", 0.0, 10.0, curve, curve
    )

    scenario = MarketScenario(
        "hand_calculation",
        (aggregator,),
        DSO(lambda s: s),
    )

    allocation = Allocation(
        {"A": 5.0},
        reported_objective_eur=10.0,
    )

    payments = Payments({"A": 100.0})

    result = evaluate_outcome(
        scenario,
        allocation,
        payments,
    )

    assert result.total_payments_eur == pytest.approx(100.0)

    assert result.total_true_system_cost_eur == pytest.approx(10.0)

    assert result.dso_total_expense_eur == pytest.approx(105.0)

    assert result.aggregator_profit_eur["A"] == pytest.approx(95.0)


def test_metrics_use_true_costs_not_offered_costs() -> None:
    """
    Verify that actual costs and reported offers stay separate.
    """

    aggregator = Aggregator(
        "A",
        0.0,
        10.0,
        true_cost=lambda p: 2.0 * (10.0 - p),
        offer_cost=lambda p: 10.0 - p,
    )

    scenario = MarketScenario(
        "true_vs_offer",
        (aggregator,),
        DSO(lambda s: 3.0 * s),
    )

    allocation = Allocation(
        {"A": 7.0},
        reported_objective_eur=24.0,
    )

    payments = Payments({"A": 15.0})

    result = evaluate_outcome(
        scenario,
        allocation,
        payments,
    )

    # True cost: 6 EUR
    # DSO cost: 21 EUR
    # Total system cost: 27 EUR
    assert result.total_true_system_cost_eur == pytest.approx(27.0)

    # Payments are transfers, not resource costs
    assert result.total_payments_eur == pytest.approx(15.0)

    # DSO expenses: 21 + 15
    assert result.dso_total_expense_eur == pytest.approx(36.0)

    # Aggregator profit: 15 - 6
    assert result.aggregator_profit_eur["A"] == pytest.approx(9.0)