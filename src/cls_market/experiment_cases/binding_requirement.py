
"""B3: binding CLS flexibility requirement with a priced outside reserve.

New research model; does NOT modify the Heinrich soft-cost auction.
All flexibility is in kW and all expenses are in EUR for one contract horizon.
"""

from dataclasses import dataclass
import math

import numpy as np
from scipy.optimize import minimize

from ..models import MarketScenario


@dataclass(frozen=True)
class BindingAllocation:
    limits_kw: dict[str, float]
    reserve_kw: float
    market_flex_kw: float
    required_kw: float
    reported_total_cost_eur: float
    solver_message: str


def _valid_nonnegative(label: str, value: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite nonnegative number")

    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            f"{label} must be a finite nonnegative number"
        ) from exc

    if not math.isfinite(result) or result < 0:
        raise ValueError(
            f"{label} must be a finite nonnegative number"
        )

    return result


def solve_binding_allocation(
    scenario: MarketScenario,
    required_kw: float,
    reserve_price_eur_per_kw: float,
    fixed_nominal_ids: frozenset[str] = frozenset(),
) -> BindingAllocation:
    """
    Minimize reported aggregator costs, DSO costs, and reserve costs.

    x_i = P_nom_i - P_lim_i
    z = external physical reserve

    Constraint:
        sum(x_i) + z >= required_kw

    Additional constraint:
        N - sum(x_i) - z >= 0

    The reserve is capped at the required amount.
    """

    required = _valid_nonnegative("required_kw", required_kw)

    reserve_price = _valid_nonnegative(
        "reserve_price_eur_per_kw",
        reserve_price_eur_per_kw,
    )

    if reserve_price == 0:
        raise ValueError(
            "reserve_price_eur_per_kw must be strictly positive"
        )

    participants = scenario.aggregators
    ids = {a.aggregator_id for a in participants}

    if not fixed_nominal_ids.issubset(ids):
        raise ValueError("Unknown participant in fixed_nominal_ids")

    nominal_total = sum(
        a.p_nom_kw for a in participants
    )

    if required > nominal_total + 1e-8:
        raise ValueError(
            "Required flexibility cannot exceed nominal network load"
        )

    capacities = [
        a.p_nom_kw - a.p_min_kw
        for a in participants
    ]

    # Fixing a participant at nominal means zero flexibility.
    bounds = [
        (0.0, 0.0)
        if a.aggregator_id in fixed_nominal_ids
        else (0.0, cap)
        for a, cap in zip(participants, capacities)
    ] + [(0.0, required)]

    def objective(x):
        supplied = float(sum(x[:-1]))
        reserve = float(x[-1])

        net_load = nominal_total - supplied - reserve

        if net_load < -1e-7:
            return 1e12 + 1e9 * abs(net_load)

        agg_cost = sum(
            a.offer_cost(
                max(
                    a.p_min_kw,
                    min(
                        a.p_nom_kw,
                        a.p_nom_kw - float(x_i),
                    ),
                )
            )
            for a, x_i in zip(participants, x[:-1])
        )

        value = (
            agg_cost
            + scenario.dso.cost(max(0.0, net_load))
            + reserve_price * reserve
        )

        if not math.isfinite(value):
            raise ValueError("Market objective is not finite")

        return float(value)

    constraints = [
        {
            "type": "ineq",
            "fun": lambda x: float(
                sum(x[:-1]) + x[-1] - required
            ),
        },
        {
            "type": "ineq",
            "fun": lambda x: float(
                nominal_total - sum(x[:-1]) - x[-1]
            ),
        },
    ]

    active = [
        bound[1]
        for bound in bounds[:-1]
    ]

    available = sum(active)

    # Construct a feasible initial allocation.
    if available > 0:
        initial = [
            min(cap, required * cap / available)
            for cap in active
        ]
    else:
        initial = [
            0.0 for _ in active
        ]

    initial.append(
        max(0.0, required - sum(initial))
    )

    result = minimize(
        objective,
        np.asarray(initial, dtype=float),
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={
            "ftol": 1e-10,
            "maxiter": 500,
        },
    )

    x = result.x

    if (
        not result.success
        or sum(x[:-1]) + x[-1] < required - 1e-5
        or nominal_total - sum(x[:-1]) - x[-1] < -1e-5
    ):
        raise RuntimeError(
            f"Binding allocation failed for "
            f"{scenario.name}: {result.message}"
        )

    limits = {
        a.aggregator_id: float(a.p_nom_kw - x_i)
        for a, x_i in zip(participants, x[:-1])
    }

    return BindingAllocation(
        limits_kw=limits,
        reserve_kw=float(x[-1]),
        market_flex_kw=float(sum(x[:-1])),
        required_kw=required,
        reported_total_cost_eur=float(result.fun),
        solver_message=str(result.message),
    )


def run_binding_vcg(
    scenario: MarketScenario,
    required_kw: float,
    reserve_price_eur_per_kw: float,
) -> dict[str, object]:
    """
    Run uni-sided Clarke-pivot VCG with finite counterfactuals.

    Removing i fixes its flexibility to zero, while its nominal
    power remains part of the electricity network load.

    The DSO and outside reserve are included in other-agent costs.
    """

    allocation = solve_binding_allocation(
        scenario,
        required_kw,
        reserve_price_eur_per_kw,
    )

    participants = scenario.aggregators

    total_nominal = sum(
        a.p_nom_kw for a in participants
    )

    def network_cost(a: BindingAllocation) -> float:
        effective_caps = (
            sum(a.limits_kw.values())
            - a.reserve_kw
        )

        return float(
            scenario.dso.cost(effective_caps)
        )

    original_network = network_cost(allocation)

    original_reserve = (
        float(reserve_price_eur_per_kw)
        * allocation.reserve_kw
    )

    payments = {}
    counterfactual_reserve = {}

    for agent in participants:

        # Counterfactual: provider offers no CLS flexibility.
        counterfactual = solve_binding_allocation(
            scenario,
            required_kw,
            reserve_price_eur_per_kw,
            fixed_nominal_ids=frozenset({
                agent.aggregator_id
            }),
        )

        # All costs EXCEPT the removed provider's own bid.
        without_others_cost = (
            sum(
                other.offer_cost(
                    counterfactual.limits_kw[
                        other.aggregator_id
                    ]
                )
                for other in participants
                if other.aggregator_id != agent.aggregator_id
            )
            + network_cost(counterfactual)
            + float(reserve_price_eur_per_kw)
            * counterfactual.reserve_kw
        )

        with_others_cost = (
            sum(
                other.offer_cost(
                    allocation.limits_kw[
                        other.aggregator_id
                    ]
                )
                for other in participants
                if other.aggregator_id != agent.aggregator_id
            )
            + original_network
            + original_reserve
        )

        payments[agent.aggregator_id] = float(
            without_others_cost - with_others_cost
        )

        counterfactual_reserve[
            agent.aggregator_id
        ] = counterfactual.reserve_kw

    # Actual resource costs, not reported bid costs.
    actual_costs = {
        a.aggregator_id: float(
            a.true_cost(
                allocation.limits_kw[a.aggregator_id]
            )
        )
        for a in participants
    }

    profits = {
        identifier: payments[identifier]
        - actual_costs[identifier]
        for identifier in payments
    }

    # Consistent no-CLS reference:
    # all aggregators at nominal; reserve supplies full requirement.
    no_cls_cost = (
        float(
            scenario.dso.cost(
                total_nominal - float(required_kw)
            )
        )
        + float(reserve_price_eur_per_kw)
        * float(required_kw)
    )

    true_system_cost = (
        sum(actual_costs.values())
        + original_network
        + original_reserve
    )

    dso_expense = (
        sum(payments.values())
        + original_network
        + original_reserve
    )

    return {
        "scenario": scenario.name,
        "required_kw": float(required_kw),
        "reserve_price_eur_per_kw": float(
            reserve_price_eur_per_kw
        ),
        "limits_kw": allocation.limits_kw,
        "market_flex_kw": allocation.market_flex_kw,
        "reserve_kw": allocation.reserve_kw,
        "total_supplied_kw": (
            allocation.market_flex_kw
            + allocation.reserve_kw
        ),
        "counterfactual_reserve_kw":
            counterfactual_reserve,
        "payments_eur": payments,
        "total_vcg_eur": sum(payments.values()),
        "profits_eur": profits,
        "dso_network_cost_eur": original_network,
        "reserve_expense_eur": original_reserve,
        "true_system_cost_eur": true_system_cost,
        "dso_total_expense_eur": dso_expense,
        "no_cls_expense_eur": no_cls_cost,
        "dso_net_benefit_eur": (
            no_cls_cost - dso_expense
        ),
        "reported_objective_eur":
            allocation.reported_total_cost_eur,
        "solver_message": allocation.solver_message,
    }