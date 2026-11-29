"""Payments intentionally untested until source equations are verified."""

import pytest
from cls_market.models import Aggregator, Allocation, DSO, MarketScenario
from cls_market.mechanisms.pab import pay_as_bid
from cls_market.mechanisms.uniform import uniform_pricing
from cls_market.mechanisms.uni_sided_vcg import uni_sided_vcg


@pytest.mark.skip(reason="TODO P01-P05: check pay-as-bid equation first")
def test_pay_as_bid_uses_offer_not_actual_cost() -> None:
    a = Aggregator("A", 0.0, 10.0, lambda p: 10.0-p, lambda p: 2.0*(10.0-p))
    case = MarketScenario("pab", (a,), DSO(lambda p: p))
    chosen = Allocation({"A": 6.0}, 0.0)
    payments = pay_as_bid(case, chosen)
    assert payments.to_aggregators_eur["A"] >= 0.0
    # TODO: Replace weak assertion with a hand-derived EUR value.


@pytest.mark.skip(reason="TODO U01-U07: clarify uniform-price convention")
def test_uniform_price_from_original_paper() -> None:
    a = Aggregator("A", 0.0, 10.0, lambda p: 10.0-p, lambda p: 10.0-p)
    case = MarketScenario("uniform", (a,), DSO(lambda p: p))
    payments = uniform_pricing(case, Allocation({"A": 5.0}, 0.0))
    assert "A" in payments.to_aggregators_eur
    # TODO: Independently compute the common price.


@pytest.mark.skip(reason="TODO V01-V11: derive VCG counterfactual payments")
def test_vcg_with_two_aggregators() -> None:
    a = Aggregator("A", 0.0, 10.0, lambda p: 10-p, lambda p: 10-p)
    b = Aggregator("B", 0.0, 10.0, lambda p: 2*(10-p), lambda p: 2*(10-p))
    case = MarketScenario("vcg", (a, b), DSO(lambda p: 20*max(0.0, p-10)))
    chosen = Allocation({"A": 0.0, "B": 10.0}, 10.0)
    payments = uni_sided_vcg(case, chosen)
    assert "A" in payments.to_aggregators_eur
    # TODO: Calculate counterfactual costs and replace with numeric assertion.


"""Unit tests for CLS payment mechanisms based on Heinrich et al."""

import pytest

from cls_market.models import Aggregator, Allocation, DSO, MarketScenario
from cls_market.allocation import solve_allocation
from cls_market.mechanisms.pab import pay_as_bid
from cls_market.mechanisms.uniform import uniform_pricing
from cls_market.mechanisms.uni_sided_vcg import uni_sided_vcg


def test_pay_as_bid_uses_offer_not_actual_cost() -> None:
    """PAB payments must use reported offers, not actual costs."""

    agg = Aggregator(
        "A",
        0.0,
        10.0,
        lambda p: 10.0 - p,           # True costs
        lambda p: 2.0 * (10.0 - p),   # Offered costs
    )

    case = MarketScenario("pab", (agg,), DSO(lambda p: p))
    allocation = Allocation({"A": 6.0}, 0.0)

    payments = pay_as_bid(case, allocation)

    # Expected: 2 * (10 - 6) = 8 EUR
    assert payments.to_aggregators_eur["A"] == pytest.approx(8.0)


def test_uniform_price_single_aggregator() -> None:
    """Verify uniform pricing using a linear cost curve."""

    agg = Aggregator(
        "A",
        0.0,
        10.0,
        lambda p: 10.0 - p,
        lambda p: 10.0 - p,
    )

    case = MarketScenario("uniform", (agg,), DSO(lambda p: p))
    allocation = Allocation({"A": 5.0}, 0.0)

    payments = uniform_pricing(case, allocation)

    # Marginal flexibility cost: 1 EUR/kW
    # Provided flexibility: 10 - 5 = 5 kW
    # Expected payment: 1 * 5 = 5 EUR
    assert payments.to_aggregators_eur["A"] == pytest.approx(5.0, abs=1e-3)


def test_uniform_price_multiple_aggregators() -> None:
    """Verify one common price with different aggregator cost curves."""

    agg_a = Aggregator(
        "A", 0.0, 10.0,
        lambda p: 0.1 * (10.0 - p) ** 2,
        lambda p: 0.1 * (10.0 - p) ** 2,
    )

    agg_b = Aggregator(
        "B", 0.0, 10.0,
        lambda p: 0.2 * (10.0 - p) ** 2,
        lambda p: 0.2 * (10.0 - p) ** 2,
    )

    case = MarketScenario(
        "uniform_two_aggregators",
        (agg_a, agg_b),
        DSO(lambda p: p),
    )

    allocation = solve_allocation(case)
    payments = uniform_pricing(case, allocation)

    # Independent optimum:
    # A: 5 kW, B: 7.5 kW
    # Both marginal costs: 1 EUR/kW
    assert allocation.limits_kw["A"] == pytest.approx(5.0, abs=1e-2)
    assert allocation.limits_kw["B"] == pytest.approx(7.5, abs=1e-2)

    # Common price = 1 EUR/kW
    # A provides 5 kW; B provides 2.5 kW
    assert payments.to_aggregators_eur["A"] == pytest.approx(5.0, abs=1e-2)
    assert payments.to_aggregators_eur["B"] == pytest.approx(2.5, abs=1e-2)


@pytest.mark.skip(reason="VCG implementation scheduled next")
def test_vcg_with_two_aggregators() -> None:
    """Verify VCG payments against an independent counterfactual."""

    a = Aggregator("A", 0.0, 10.0,
                   lambda p: 10.0-p, lambda p: 10.0-p)

    b = Aggregator("B", 0.0, 10.0,
                   lambda p: 2.0*(10.0-p), lambda p: 2.0*(10.0-p))

    case = MarketScenario(
        "vcg", (a, b),
        DSO(lambda p: 20.0 * max(0.0, p-10.0)),
    )

    allocation = Allocation({"A": 0.0, "B": 10.0}, 10.0)
    payments = uni_sided_vcg(case, allocation)

    assert "A" in payments.to_aggregators_eur
