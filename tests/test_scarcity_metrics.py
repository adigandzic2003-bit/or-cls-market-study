
"""Tests for technical scarcity and pivotality."""

import pytest

from cls_market.models import Aggregator, DSO, MarketScenario
from cls_market.experiment_cases.unresolved_questions import (
    evaluate_scarcity,
)


@pytest.fixture
def market():
    """Three aggregators offering 40, 35 and 25 kW."""

    aggregators = tuple(
        Aggregator(
            aggregator_id=name,
            p_min_kw=0.0,
            p_nom_kw=capacity,
            true_cost=lambda p: 0.0,
            offer_cost=lambda p: 0.0,
        )
        for name, capacity in (
            ("A", 40.0),
            ("B", 35.0),
            ("C", 25.0),
        )
    )

    return MarketScenario(
        name="scarcity_toy",
        aggregators=aggregators,
        dso=DSO(lambda s: s),
    )


def test_pivotal_aggregators(market):
    result = evaluate_scarcity(market, 70.0)

    assert result.feasible
    assert result.available_flexibility_kw == 100.0
    assert result.scarcity_ratio == pytest.approx(0.7)
    assert result.pivotal_aggregators == ("A", "B")


def test_no_pivotal_aggregators(market):
    result = evaluate_scarcity(market, 50.0)

    assert result.feasible
    assert result.pivotal_aggregators == ()


def test_infeasible_market(market):
    result = evaluate_scarcity(market, 110.0)

    assert not result.feasible
    assert result.scarcity_ratio == pytest.approx(1.1)
    assert result.pivotal_aggregators == ()


def test_zero_flexibility_requirement(market):
    result = evaluate_scarcity(market, 0.0)

    assert result.feasible
    assert result.scarcity_ratio == 0.0
    assert result.pivotal_aggregators == ()


def test_invalid_requirement(market):
    for value in (-1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            evaluate_scarcity(market, value)