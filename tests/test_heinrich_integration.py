
"""Integration tests for the synthetic Heinrich-inspired case study.

These checks validate our implementation, NOT the original
Bornholm calibration from Heinrich et al.
"""

import csv
import json
import math
import runpy
from pathlib import Path

import pytest

from cls_market.experiment_cases.heinrich_experiment import (
    BASE_EV1,
    BASE_EV2,
    EV_KW_PER_ASSET,
    HEATER_COUNT,
    HEATER_KW_PER_ASSET,
    TOTAL_EVS,
    make_fits_from_existing_data,
    make_heinrich_baseline,
    make_lost_load_scenarios,
    run_heinrich_cases,
    save_heinrich_results_csv,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------
# 1. Shared test data
# ---------------------------------------------------------

@pytest.fixture(scope="module")
def fits():
    """Load the same synthetic profiles as our baseline runner."""

    return make_fits_from_existing_data(
        ev1_id="AGG_101",
        ev2_id="AGG_102",
        heat_id="AGG_011",
        dso_id="DSO_001",
    )


@pytest.fixture(scope="module")
def baseline_case(fits):
    """Build the established Heinrich-inspired baseline."""

    return make_heinrich_baseline(fits)


@pytest.fixture(scope="module")
def baseline_row(baseline_case):
    """Calculate baseline once for all tests."""

    return run_heinrich_cases([baseline_case])[0]


# ---------------------------------------------------------
# 2. Independent accounting consistency checks
# ---------------------------------------------------------

def assert_accounting_is_consistent(case, row) -> None:
    """Verify economic identities and physical power bounds."""

    participants = {
        agg.aggregator_id: agg
        for agg in case.scenario.aggregators
    }

    limits = row["allocation_kw"]
    payments = row["payments_eur"]
    profits = row["aggregator_profit_eur"]

    # Every active participant must have an allocation and payment
    assert set(limits) == set(payments) == set(profits)
    assert set(limits) == set(participants)

    assert math.isfinite(float(row["reported_objective_eur"]))

    # Check every aggregator independently
    for identifier, agg in participants.items():

        limit = float(limits[identifier])

        # Feasible contractual power interval
        assert agg.p_min_kw - 1e-5 <= limit
        assert limit <= agg.p_nom_kw + 1e-5

        # Flexibility = nominal power - contractual cap
        assert row["flexibility_kw"][identifier] == pytest.approx(
            agg.p_nom_kw - limit,
            abs=1e-5,
        )

        # Economic profit = payment - true cost
        assert profits[identifier] == pytest.approx(
            payments[identifier] - agg.true_cost(limit),
            abs=1e-5,
        )

    # Calculate economic costs independently
    total_caps = sum(
        float(limit) for limit in limits.values()
    )

    dso_cost = case.scenario.dso.cost(total_caps)

    true_aggregator_cost = sum(
        agg.true_cost(float(limits[identifier]))
        for identifier, agg in participants.items()
    )

    # Payments must equal the sum of individual transfers
    assert row["total_payments_eur"] == pytest.approx(
        sum(payments.values()),
        abs=1e-5,
    )

    # Total procured flexibility
    assert row["total_flexibility_kw"] == pytest.approx(
        sum(row["flexibility_kw"].values()),
        abs=1e-5,
    )

    # DSO operating costs
    assert row["dso_operating_cost_eur"] == pytest.approx(
        dso_cost,
        abs=1e-5,
    )

    # True social cost excludes payments
    assert row["total_true_system_cost_eur"] == pytest.approx(
        true_aggregator_cost + dso_cost,
        abs=1e-5,
    )

    # DSO expenditure includes payments
    assert row["dso_total_expense_eur"] == pytest.approx(
        dso_cost + row["total_payments_eur"],
        abs=1e-5,
    )

    # Net financial benefit relative to no CLS
    assert row["dso_net_benefit_eur"] == pytest.approx(
        row["no_cls_dso_cost_eur"]
        - row["dso_total_expense_eur"],
        abs=1e-5,
    )


# ---------------------------------------------------------
# 3. Baseline tests
# ---------------------------------------------------------

def test_baseline_portfolio_and_provenance(
    baseline_case,
    baseline_row,
) -> None:
    """Verify portfolio sizes, units, provenance and accounting."""

    assert baseline_case.ev1_count == BASE_EV1
    assert baseline_case.ev2_count == BASE_EV2

    assert baseline_case.transformer_kva == pytest.approx(1200.0)

    # Our input parameters are explicitly synthetic
    assert "SYNTHETIC" in baseline_case.calibration_source
    assert "NOT AN ORIGINAL" in baseline_case.calibration_source

    assert baseline_row["mechanism"] == "uni_sided_vcg"
    assert baseline_row["money_unit"] == "EUR"

    total_nominal = sum(
        agg.p_nom_kw
        for agg in baseline_case.scenario.aggregators
    )

    expected_nominal = (
        TOTAL_EVS * EV_KW_PER_ASSET
        + HEATER_COUNT * HEATER_KW_PER_ASSET
    )

    assert total_nominal == pytest.approx(expected_nominal)

    assert_accounting_is_consistent(
        baseline_case,
        baseline_row,
    )


def test_baseline_regression_from_current_synthetic_data(
    baseline_row,
) -> None:
    """
    Regression checkpoints from our previous CSV simulation.

    These are NOT published Heinrich reference values.
    """

    assert baseline_row["total_flexibility_kw"] == pytest.approx(
        148.36,
        abs=0.5,
    )

    assert baseline_row["total_payments_eur"] == pytest.approx(
        1078.16,
        abs=1.0,
    )

    assert baseline_row["dso_net_benefit_eur"] == pytest.approx(
        27.97,
        abs=1.0,
    )


# ---------------------------------------------------------
# 4. Lost-load sensitivity tests
# ---------------------------------------------------------

def test_lost_load_scenarios_include_same_baseline(
    fits,
    baseline_row,
) -> None:
    """Compare compensation-rate sensitivity with the baseline."""

    rates = (0.0, 0.5, 1.0)

    cases = make_lost_load_scenarios(
        fits,
        rates,
    )

    results = run_heinrich_cases(cases)

    assert len(results) == len(rates)

    for case, row in zip(cases, results):

        assert_accounting_is_consistent(case, row)

        assert row["experiment"] == "lost_load"

        assert row["x_value"] == pytest.approx(
            case.x_value
        )

    # At 0.5 ct/min the established baseline must reappear
    for field in (
        "total_flexibility_kw",
        "total_payments_eur",
        "dso_net_benefit_eur",
    ):

        assert results[1][field] == pytest.approx(
            baseline_row[field],
            abs=0.05,
        )

    # With zero modeled DSO outage costs, no CLS is economical
    assert results[0]["total_flexibility_kw"] == pytest.approx(
        0.0,
        abs=0.01,
    )

    assert results[0]["total_payments_eur"] == pytest.approx(
        0.0,
        abs=0.01,
    )


# ---------------------------------------------------------
# 5. EV market-share sensitivity tests
# ---------------------------------------------------------

def test_ev_share_sweep_includes_baseline_and_endpoints(
    fits,
    baseline_row,
) -> None:
    """
    Check the existing EV-share scenario generator.

    Total EVs and heater power must remain constant.
    """

    script = (
        PROJECT_ROOT
        / "scripts"
        / "run_heinrich_ev_share.py"
    )

    # Load the generator without executing its main() function
    namespace = runpy.run_path(str(script))

    cases = namespace["build_ev_share_scenarios"](fits)

    assert len(cases) == 36

    by_count = {
        case.ev1_count: case
        for case in cases
    }

    # No duplicated market-share cases
    assert len(by_count) == len(cases)

    # Both extremes and the original 101/68 split
    assert {0, BASE_EV1, TOTAL_EVS} <= set(by_count)

    nominal_total = (
        TOTAL_EVS * EV_KW_PER_ASSET
        + HEATER_COUNT * HEATER_KW_PER_ASSET
    )

    for case in cases:

        assert case.ev1_count + case.ev2_count == TOTAL_EVS

        total_kw = sum(
            agg.p_nom_kw
            for agg in case.scenario.aggregators
        )

        assert total_kw == pytest.approx(
            nominal_total,
            abs=1e-8,
        )

    # A provider with zero EVs must not participate
    for count, absent in (
        (0, "EV1"),
        (TOTAL_EVS, "EV2"),
    ):

        active_ids = {
            agg.aggregator_id
            for agg in by_count[count].scenario.aggregators
        }

        assert absent not in active_ids
        assert "HEAT" in active_ids

    # Test the two extremes and the original baseline
    selected = [
        by_count[count]
        for count in (0, BASE_EV1, TOTAL_EVS)
    ]

    outputs = run_heinrich_cases(selected)

    for case, row in zip(selected, outputs):

        assert_accounting_is_consistent(case, row)

        assert row["experiment"] == "ev_share"

        assert row["x_value"] == pytest.approx(
            100.0 * case.ev1_count / TOTAL_EVS
        )

        # No-CLS DSO cost stays fixed:
        # total nominal power does not change
        assert row["no_cls_dso_cost_eur"] == pytest.approx(
            baseline_row["no_cls_dso_cost_eur"],
            abs=0.01,
        )

    # EV1=101 must reproduce the established baseline
    for field in (
        "total_flexibility_kw",
        "total_payments_eur",
        "dso_net_benefit_eur",
    ):

        assert outputs[1][field] == pytest.approx(
            baseline_row[field],
            abs=0.05,
        )


# ---------------------------------------------------------
# 6. CSV export test
# ---------------------------------------------------------

def test_csv_export_is_readable(
    baseline_row,
    tmp_path,
) -> None:
    """Check that downstream analysis can read our saved results."""

    output = save_heinrich_results_csv(
        [baseline_row],
        tmp_path / "baseline.csv",
    )

    with output.open(
        newline="",
        encoding="utf-8",
    ) as handle:

        saved = list(csv.DictReader(handle))

    assert len(saved) == 1

    assert saved[0]["experiment"] == "baseline"
    assert saved[0]["money_unit"] == "EUR"

    assert set(
        json.loads(saved[0]["allocation_kw"])
    ) == {"EV1", "EV2", "HEAT"}

    assert float(
        saved[0]["total_payments_eur"]
    ) == pytest.approx(
        baseline_row["total_payments_eur"]
    )