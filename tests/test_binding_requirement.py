
"""Independent numerical and hand-solvable checks for B3."""

import pytest

from cls_market.models import (
    Aggregator,
    DSO,
    MarketScenario,
)

from cls_market.experiment_cases.binding_requirement import (
    run_binding_vcg,
    solve_binding_allocation,
)

from cls_market.experiment_cases.stress import (
    make_controlled_scarcity_scenarios,
)


def toy_market():
    """
    A provides up to 8 kW at 2 EUR/kW.
    B provides up to 2 kW at 4 EUR/kW.

    Required: 6 kW.
    External reserve: 10 EUR/kW.
    """

    a_cost = lambda p: 2.0 * (8.0 - p)
    b_cost = lambda p: 4.0 * (2.0 - p)

    return MarketScenario(
        "hand_solvable",
        (
            Aggregator(
                "A", 0.0, 8.0, a_cost, a_cost
            ),
            Aggregator(
                "B", 0.0, 2.0, b_cost, b_cost
            ),
        ),
        DSO(lambda load: 0.0),
    )


def test_pivotal_externality_by_hand():

    result = run_binding_vcg(
        toy_market(), 6.0, 10.0
    )

    assert result["market_flex_kw"] == pytest.approx(6)

    assert result["reserve_kw"] == pytest.approx(
        0, abs=1e-6
    )

    # Without A:
    # B supplies 2 kW at cost 8 EUR.
    # Reserve supplies 4 kW at cost 40 EUR.
    # A's VCG payment = 48 EUR.
    assert result["payments_eur"]["A"] == pytest.approx(48)

    assert result["payments_eur"]["B"] == pytest.approx(
        0, abs=1e-6
    )

    assert result["counterfactual_reserve_kw"][
        "A"
    ] == pytest.approx(4)

    assert result["counterfactual_reserve_kw"][
        "B"
    ] == pytest.approx(0, abs=1e-6)

    assert result["true_system_cost_eur"] == pytest.approx(12)

    assert result["dso_total_expense_eur"] == pytest.approx(48)

    assert result["no_cls_expense_eur"] == pytest.approx(60)

    assert result["dso_net_benefit_eur"] == pytest.approx(12)

    assert result["profits_eur"]["A"] == pytest.approx(36)


def test_reserve_price_changes_pivotal_vcg_but_not_dispatch():

    low = run_binding_vcg(
        toy_market(), 6.0, 10.0
    )

    high = run_binding_vcg(
        toy_market(), 6.0, 20.0
    )

    assert high["market_flex_kw"] == pytest.approx(
        low["market_flex_kw"]
    )

    assert high["payments_eur"]["A"] == pytest.approx(88)

    assert (
        high["payments_eur"]["A"]
        - low["payments_eur"]["A"]
    ) == pytest.approx(40)

    assert high["counterfactual_reserve_kw"][
        "A"
    ] == pytest.approx(4)


def test_nonpivotal_provider_can_still_receive_vcg():

    a = lambda p: 2 * (8 - p)
    b = lambda p: 4 * (8 - p)

    scenario = MarketScenario(
        "nonpivotal",
        (
            Aggregator("A", 0, 8, a, a),
            Aggregator("B", 0, 8, b, b),
        ),
        DSO(lambda total: 0),
    )

    result = run_binding_vcg(
        scenario, 6, 10
    )

    # B can replace A, so A is not technically pivotal.
    # However, replacing A costs more money.
    assert result["payments_eur"]["A"] == pytest.approx(24)

    assert result["counterfactual_reserve_kw"][
        "A"
    ] == pytest.approx(0, abs=1e-6)


def test_shortfall_is_supplied_by_real_reserve():

    scenario = MarketScenario(
        "shortfall",
        (
            Aggregator(
                "A", 8, 10,
                lambda _: 0,
                lambda _: 0,
            ),
            Aggregator(
                "B", 7, 10,
                lambda _: 0,
                lambda _: 0,
            ),
        ),
        DSO(lambda _: 0),
    )

    result = run_binding_vcg(
        scenario, 8, 10
    )

    # Market capacity = 5 kW.
    # Required = 8 kW.
    # Reserve must supply 3 kW.
    assert result["market_flex_kw"] == pytest.approx(5)

    assert result["reserve_kw"] == pytest.approx(3)

    assert result["total_supplied_kw"] == pytest.approx(8)

    assert result["reserve_expense_eur"] == pytest.approx(30)

    assert result["true_system_cost_eur"] == pytest.approx(30)

    assert result["payments_eur"]["A"] == pytest.approx(20)

    assert result["payments_eur"]["B"] == pytest.approx(30)

    assert result["dso_net_benefit_eur"] == pytest.approx(0)


def test_counterfactual_fix_keeps_agent_load_in_network():

    scenario = toy_market()

    result = solve_binding_allocation(
        scenario,
        6,
        10,
        fixed_nominal_ids=frozenset({"A"}),
    )

    assert result.limits_kw["A"] == pytest.approx(8)

    assert result.limits_kw["B"] == pytest.approx(0)

    assert result.reserve_kw == pytest.approx(4)


def test_invalid_inputs_are_rejected():

    scenario = toy_market()

    invalid_inputs = (
        (-1, 10),
        (6, -1),
        (6, 0),
        (float("nan"), 10),
        (6, float("inf")),
        (True, 10),
        (11, 10),
    )

    for requirement, price in invalid_inputs:
        with pytest.raises(ValueError):
            solve_binding_allocation(
                scenario,
                requirement,
                price,
            )

    with pytest.raises(ValueError):
        solve_binding_allocation(
            scenario,
            6,
            10,
            fixed_nominal_ids=frozenset({"UNKNOWN"}),
        )


def test_same_resources_different_vcg_under_binding_requirement():

    scenarios = {
        s.name: s
        for s in make_controlled_scarcity_scenarios()
    }

    balanced = run_binding_vcg(
        scenarios["balanced_F100"], 60, 40
    )

    dominant = run_binding_vcg(
        scenarios["dominant_F100"], 60, 40
    )

    assert balanced["market_flex_kw"] == pytest.approx(
        dominant["market_flex_kw"],
        abs=0.02,
    )

    assert balanced["true_system_cost_eur"] == pytest.approx(
        dominant["true_system_cost_eur"],
        abs=0.05,
    )

    assert (
        dominant["total_vcg_eur"]
        > balanced["total_vcg_eur"]
    )

    assert (
        dominant["dso_net_benefit_eur"]
        < balanced["dso_net_benefit_eur"]
    )


def test_full_scarcity_can_make_concentration_effect_flat():

    scenarios = {
        s.name: s
        for s in make_controlled_scarcity_scenarios()
    }

    balanced = run_binding_vcg(
        scenarios["balanced_F80"], 80, 40
    )

    dominant = run_binding_vcg(
        scenarios["dominant_F80"], 80, 40
    )

    assert balanced["total_vcg_eur"] == pytest.approx(
        3200,
        abs=0.1,
    )

    assert dominant["total_vcg_eur"] == pytest.approx(
        3200,
        abs=0.1,
    )

    assert balanced["total_vcg_eur"] == pytest.approx(
        dominant["total_vcg_eur"],
        abs=0.1,
    )


def test_old_soft_problem_is_untouched():

    scenario = toy_market()

    before = tuple(
        (a.p_min_kw, a.p_nom_kw)
        for a in scenario.aggregators
    )

    run_binding_vcg(
        scenario, 6, 10
    )

    after = tuple(
        (a.p_min_kw, a.p_nom_kw)
        for a in scenario.aggregators
    )

    assert before == after