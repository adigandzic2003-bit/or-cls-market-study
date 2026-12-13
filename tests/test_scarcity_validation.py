
"""
Independent validation of scarcity and concentration experiments.

Tests:
1. Controlled scenario construction
2. Analytical optimal allocation
3. Analytical true system costs
4. Independent uni-sided VCG payment calculations
5. Financial impact of concentration
6. Technical pivotality and target feasibility

This is a synthetic theoretical experiment, not an
empirical study of electricity markets.
"""

import pytest

from cls_market.experiments import run_comparison

from cls_market.experiment_cases.stress import (
    FLEXIBILITY_LEVELS_KW,
    MARKET_STRUCTURES,
    REQUIRED_FLEXIBILITY_KW,
    TOTAL_NOMINAL_KW,
    make_controlled_scarcity_scenarios,
)

from cls_market.experiment_cases.unresolved_questions import (
    evaluate_scarcity,
)


# ---------------------------------------------------------
# 1. Independent analytical model
# ---------------------------------------------------------

# The exact coefficients used in the synthetic experiment
AGGREGATOR_COEFFICIENT = 8.0
DSO_COEFFICIENT = 0.04


def analytical_optimum(total_flex_kw: float) -> float:
    """
    Analytical solution for optimal total flexibility Q.

    Aggregator costs:
        C_agg(Q) = 8 * Q^2 / F

    DSO costs:
        C_DSO(Q) = 0.04 * (200 - Q)^2

    First-order condition:
        16 * Q / F = 0.08 * (200 - Q)

    Returns:
        Optimal total flexibility in kW.
    """

    f = total_flex_kw
    c = AGGREGATOR_COEFFICIENT
    d = DSO_COEFFICIENT
    n = TOTAL_NOMINAL_KW

    return d * n * f / (c + d * f)


def analytical_system_cost(total_flex_kw: float) -> float:
    """Calculate minimum true system costs without SciPy."""

    q = analytical_optimum(total_flex_kw)

    aggregator_cost = (
        AGGREGATOR_COEFFICIENT * q**2 / total_flex_kw
    )

    dso_cost = (
        DSO_COEFFICIENT * (TOTAL_NOMINAL_KW - q)**2
    )

    return aggregator_cost + dso_cost


def analytical_vcg_payment(
    total_flex_kw: float,
    provider_share: float,
) -> float:
    """
    Independently calculate one provider's uni-sided VCG payment.

    We calculate:
        1. Original optimal allocation
        2. Optimal allocation without the provider's flexibility
        3. Other participants' costs in both allocations

    The absent provider remains at nominal power.
    """

    if not 0 < provider_share < 1:
        raise ValueError("Provider share must be between 0 and 1")

    f = total_flex_kw
    s = provider_share
    n = TOTAL_NOMINAL_KW
    c = AGGREGATOR_COEFFICIENT
    d = DSO_COEFFICIENT

    # Original market optimum
    q = analytical_optimum(f)

    # Original costs of OTHER providers
    original_other_aggregator_cost = (
        c * q**2 / f * (1.0 - s)
    )

    original_dso_cost = d * (n - q)**2

    original_other_costs = (
        original_other_aggregator_cost
        + original_dso_cost
    )

    # Counterfactual market without this provider's flexibility
    remaining_flex = f * (1.0 - s)

    q_without = analytical_optimum(remaining_flex)

    # Other providers' optimal costs
    counterfactual_aggregator_cost = (
        c * q_without**2 / remaining_flex
    )

    counterfactual_dso_cost = (
        d * (n - q_without)**2
    )

    counterfactual_other_costs = (
        counterfactual_aggregator_cost
        + counterfactual_dso_cost
    )

    # Uni-sided VCG externality payment
    return (
        counterfactual_other_costs - original_other_costs
    )


# ---------------------------------------------------------
# 2. Execute all scenarios once
# ---------------------------------------------------------

@pytest.fixture(scope="module")
def outcomes():
    """Run all 12 controlled scenarios through our actual CLS code."""

    results = {}

    for scenario in make_controlled_scarcity_scenarios():

        row = run_comparison(
            [scenario],
            mechanisms=("uni_sided_vcg",),
        )[0]

        results[scenario.name] = (scenario, row)

    return results


def test_scenario_count(outcomes):
    """Four market structures times three flexibility levels."""

    assert len(outcomes) == 12


# ---------------------------------------------------------
# 3. Validate optimal allocation and system costs
# ---------------------------------------------------------

@pytest.mark.parametrize("f", FLEXIBILITY_LEVELS_KW)
def test_allocation_and_system_costs_are_invariant(outcomes, f):
    """
    At fixed total flexibility, concentration must not
    alter the analytical optimal total procurement or
    the true total system cost under our assumptions.
    """

    expected_q = analytical_optimum(f)
    expected_cost = analytical_system_cost(f)

    for name, shares in MARKET_STRUCTURES.items():

        scenario, result = outcomes[f"{name}_F{f:g}"]

        # Total optimal flexibility
        assert result["total_flexibility_kw"] == pytest.approx(
            expected_q,
            abs=0.05,
        )

        # True total resource costs
        assert result["total_true_system_cost_eur"] == pytest.approx(
            expected_cost,
            abs=0.10,
        )

        # DSO operating costs must also remain equal
        expected_dso_cost = (
            DSO_COEFFICIENT
            * (TOTAL_NOMINAL_KW - expected_q)**2
        )

        assert result["dso_operating_cost_eur"] == pytest.approx(
            expected_dso_cost,
            abs=0.10,
        )

        # Each provider supplies flexibility proportional
        # to its maximum technical flexibility
        for index, share in enumerate(shares, start=1):

            aggregator_id = f"AGG_{index}"

            observed = result["flexibility_kw"][aggregator_id]
            expected = expected_q * share

            assert observed == pytest.approx(
                expected,
                abs=0.05,
            )

        # Check the model's total nominal capacity
        assert sum(
            agg.p_nom_kw for agg in scenario.aggregators
        ) == pytest.approx(TOTAL_NOMINAL_KW)


# ---------------------------------------------------------
# 4. Independently validate VCG payments
# ---------------------------------------------------------

@pytest.mark.parametrize("f", FLEXIBILITY_LEVELS_KW)
def test_vcg_matches_analytical_externalities(outcomes, f):
    """
    Compare every numerical VCG payment against an
    analytical counterfactual calculation.
    """

    for name, shares in MARKET_STRUCTURES.items():

        _, result = outcomes[f"{name}_F{f:g}"]

        expected_total_payments = 0.0

        for index, share in enumerate(shares, start=1):

            aggregator_id = f"AGG_{index}"

            expected_payment = analytical_vcg_payment(
                total_flex_kw=f,
                provider_share=share,
            )

            observed_payment = result[
                "payments_eur"
            ][aggregator_id]

            assert observed_payment == pytest.approx(
                expected_payment,
                abs=0.20,
            )

            expected_total_payments += expected_payment

        assert result["total_payments_eur"] == pytest.approx(
            expected_total_payments,
            abs=0.25,
        )


# ---------------------------------------------------------
# 5. Validate concentration effects
# ---------------------------------------------------------

@pytest.mark.parametrize("f", FLEXIBILITY_LEVELS_KW)
def test_concentration_affects_transfers_not_resource_costs(
    outcomes,
    f,
):
    """
    Higher concentration increases VCG transfers in this
    particular quadratic model.

    True resource costs stay unchanged.
    """

    names = list(MARKET_STRUCTURES)

    payments = [
        outcomes[f"{name}_F{f:g}"][1]["total_payments_eur"]
        for name in names
    ]

    benefits = [
        outcomes[f"{name}_F{f:g}"][1]["dso_net_benefit_eur"]
        for name in names
    ]

    system_costs = [
        outcomes[f"{name}_F{f:g}"][1]["total_true_system_cost_eur"]
        for name in names
    ]

    # VCG transfers increase with concentration
    assert all(
        right > left
        for left, right in zip(payments, payments[1:])
    )

    # DSO net benefit decreases with concentration
    assert all(
        right < left
        for left, right in zip(benefits, benefits[1:])
    )

    # Actual resource costs remain identical
    assert max(system_costs) - min(system_costs) < 0.10

    # Financial change is caused by transfers
    for payment, benefit in zip(payments, benefits):

        assert (
            (payment - payments[0])
            + (benefit - benefits[0])
        ) == pytest.approx(0.0, abs=0.10)


# ---------------------------------------------------------
# 6. Technical pivotality and feasibility
# ---------------------------------------------------------

@pytest.mark.parametrize("f", FLEXIBILITY_LEVELS_KW)
def test_pivotality_is_a_separate_technical_measure(
    outcomes,
    f,
):
    """
    The required threshold is a diagnostic assumption,
    not a hard constraint of the CLS optimizer.
    """

    for name, shares in MARKET_STRUCTURES.items():

        scenario, result = outcomes[f"{name}_F{f:g}"]

        scarcity = evaluate_scarcity(
            scenario,
            REQUIRED_FLEXIBILITY_KW,
        )

        assert scarcity.available_flexibility_kw == pytest.approx(f)

        assert scarcity.scarcity_ratio == pytest.approx(
            REQUIRED_FLEXIBILITY_KW / f
        )

        # Independent pivotality calculation
        expected_pivotal = tuple(
            f"AGG_{index}"
            for index, share in enumerate(shares, start=1)
            if f * (1 - share) < REQUIRED_FLEXIBILITY_KW - 1e-8
        )

        assert scarcity.pivotal_aggregators == expected_pivotal

        # Threshold fulfillment is separate from feasibility
        actual_q = result["total_flexibility_kw"]

        if f == 80:
            assert actual_q < REQUIRED_FLEXIBILITY_KW
        else:
            assert actual_q >= REQUIRED_FLEXIBILITY_KW


def test_soft_optimization_does_not_enforce_required_demand(outcomes):
    """80 kW is technically sufficient, yet only ~57.14 kW is procured."""

    scenario, result = outcomes["balanced_F80"]

    scarcity = evaluate_scarcity(
        scenario,
        REQUIRED_FLEXIBILITY_KW,
    )

    assert scarcity.feasible

    assert result["total_flexibility_kw"] == pytest.approx(
        57.142857,
        abs=0.05,
    )

    assert (
        result["total_flexibility_kw"]
        < REQUIRED_FLEXIBILITY_KW
    )