"""Allocation tests must use paper-calculated optima before activation."""

import pytest
from cls_market.allocation import solve_allocation
from cls_market.models import Aggregator, DSO, MarketScenario


def test_single_aggregator_allocation() -> None:
    """Verify the optimizer against a hand-calculated optimum."""

    curve = lambda p: 2.0 * (10.0 - p)
    agg = Aggregator("A", 0.0, 10.0, curve, curve)

    case = MarketScenario("one", (agg,), DSO(lambda p: 5.0 * max(0.0, p - 6.0)))

    result = solve_allocation(case)

    assert 0.0 <= result.limits_kw["A"] <= 10.0
    assert result.limits_kw["A"] == pytest.approx(6.0, abs=1e-2)
    assert result.reported_objective_eur == pytest.approx(8.0, abs=1e-2)


def test_no_cls_participation_does_not_remove_consumption() -> None:
    """Verify that a fixed aggregator remains in the DSO cost calculation."""

    curve = lambda p: 10.0 - p
    a = Aggregator("A", 0.0, 10.0, curve, curve)
    b = Aggregator("B", 0.0, 10.0, curve, curve)

    case = MarketScenario(
        "counterfactual",
        (a, b),
        DSO(lambda p: 5.0 * max(0.0, p - 8.0))
    )

    # VCG: A cannot provide flexibility, but remains in the network
    got = solve_allocation(case, fixed_nominal_ids=frozenset({"A"}))

    # A remains at nominal power
    assert got.limits_kw["A"] == pytest.approx(10.0)

    # B is optimized to its minimum power limit
    assert got.limits_kw["B"] == pytest.approx(0.0, abs=1e-3)

    # Verify the DSO still counts A's nominal power
    total_caps_kw = sum(got.limits_kw.values())
    assert total_caps_kw == pytest.approx(10.0)

    # DSO costs: 5 * (10 - 8) = 10 EUR
    assert case.dso.cost(total_caps_kw) == pytest.approx(10.0)

    # Total costs: 10 EUR (B) + 10 EUR (DSO) = 20 EUR
    assert got.reported_objective_eur == pytest.approx(20.0, abs=1e-3)