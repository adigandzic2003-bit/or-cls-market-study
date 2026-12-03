"""Unit tests for CLS payment mechanisms based on Heinrich et al."""

import pytest

from cls_market.models import Aggregator, Allocation, DSO, MarketScenario
from cls_market.allocation import solve_allocation
from cls_market.mechanisms.pab import pay_as_bid
from cls_market.mechanisms.uniform import uniform_pricing
from cls_market.mechanisms.uni_sided_vcg import uni_sided_vcg


def test_pay_as_bid_uses_offer_not_actual_cost() -> None:
    """Verify that PAB payments use offered costs, not true costs."""

    agg = Aggregator("A", 0.0, 10.0, lambda p: 10.0 - p, lambda p: 2.0 * (10.0 - p),)

    case = MarketScenario("pab", (agg,), DSO(lambda p: p))
    allocation = Allocation({"A": 6.0}, 0.0)

    payments = pay_as_bid(case, allocation)

    # Offered costs: 2 * (10 - 6) = 8 EUR
    assert payments.to_aggregators_eur["A"] == pytest.approx(8.0)


def test_uniform_price_single_aggregator() -> None:
    """Verify uniform pricing using a linear cost curve."""

    agg = Aggregator("A", 0.0, 10.0, lambda p: 10.0 - p, lambda p: 10.0 - p,)

    case = MarketScenario("uniform", (agg,), DSO(lambda p: p))
    allocation = Allocation({"A": 5.0}, 0.0)

    payments = uniform_pricing(case, allocation)

    # Marginal price: 1 EUR/kW
    # Flexibility: 10 - 5 = 5 kW
    # Payment: 1 * 5 = 5 EUR
    assert payments.to_aggregators_eur["A"] == pytest.approx(5.0, abs=1e-3)


def test_uniform_price_multiple_aggregators() -> None:
    """Verify a common market price with different offer cost curves."""

    agg_a = Aggregator(
        "A", 0.0, 10.0, lambda p: 0.1 * (10.0 - p) ** 2, lambda p: 0.1 * (10.0 - p) ** 2,)

    agg_b = Aggregator(
        "B", 0.0, 10.0, lambda p: 0.2 * (10.0 - p) ** 2, lambda p: 0.2 * (10.0 - p) ** 2,)

    case = MarketScenario("uniform_two_aggregators", (agg_a, agg_b), DSO(lambda p: p),)

    allocation = solve_allocation(case)
    payments = uniform_pricing(case, allocation)

    # Optimal limits: A = 5 kW, B = 7.5 kW
    assert allocation.limits_kw["A"] == pytest.approx(5.0, abs=1e-2)
    assert allocation.limits_kw["B"] == pytest.approx(7.5, abs=1e-2)

    # Common marginal price: 1 EUR/kW
    # Payments: A = 5 EUR, B = 2.5 EUR
    assert payments.to_aggregators_eur["A"] == pytest.approx(5.0, abs=1e-2)
    assert payments.to_aggregators_eur["B"] == pytest.approx(2.5, abs=1e-2)


def test_vcg_with_two_aggregators() -> None:
    """Verify VCG payments using independent counterfactual calculations."""

    a = Aggregator("A", 0.0, 10.0, lambda p: 10.0 - p, lambda p: 10.0 - p,)

    b = Aggregator("B", 0.0, 10.0, lambda p: 2.0 * (10.0 - p), lambda p: 2.0 * (10.0 - p),)

    case = MarketScenario("vcg", (a, b), DSO(lambda p: 20.0 * max(0.0, p - 10.0)),)

    # Hand-calculated optimal allocation -> A = 0, B = 10
    allocation = Allocation({"A": 0.0, "B": 10.0}, 10.0)

    payments = uni_sided_vcg(case, allocation)

    # Without A's flexibility: A = 10, B = 0
    # Other costs: B = 20 EUR, DSO = 0 EUR
    # Original other costs: B = 0 EUR, DSO = 0 EUR
    # VCG payment A = 20 - 0 = 20 EUR
    assert payments.to_aggregators_eur["A"] == pytest.approx(20.0, abs=1e-2)

    # Without B's flexibility: A = 0, B = 10
    # Other costs: A = 10 EUR, DSO = 0 EUR
    # Original other costs: A = 10 EUR, DSO = 0 EUR
    # VCG payment B = 10 - 10 = 0 EUR
    assert payments.to_aggregators_eur["B"] == pytest.approx(0.0, abs=1e-2)

    # Both aggregators must appear in the payment dictionary
    assert set(payments.to_aggregators_eur) == {"A", "B"}