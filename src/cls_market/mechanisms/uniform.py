
"""Uniform pricing for capacity limitation services."""

import math

from ..models import Aggregator, Allocation, MarketScenario, Payments


def marginal_offer_cost(agg: Aggregator, p_lim_kw: float) -> float:
    """Estimate marginal flexibility cost in EUR/kW."""

    # Choose a small step relative to the aggregator's power range
    h = max(1e-5, 1e-6 * (agg.p_nom_kw - agg.p_min_kw))

    # Keep both evaluation points inside the valid interval
    p_left = max(agg.p_min_kw, p_lim_kw - h)
    p_right = min(agg.p_nom_kw, p_lim_kw + h)

    if p_right <= p_left:
        raise ValueError("Invalid derivative interval")

    # Negative derivative: costs decrease as the power cap increases -> Heinrich et al
    derivative = (agg.offer_cost(p_right) - agg.offer_cost(p_left)) / (p_right - p_left)

    return -derivative


def uniform_pricing(scenario: MarketScenario, allocation: Allocation) -> Payments:
    """Calculate CLS uniform-pricing payments."""

    payments = {}
    marginal_costs = []
    interior_costs = []

    expected_ids = {agg.aggregator_id for agg in scenario.aggregators}

    if set(allocation.limits_kw) != expected_ids:
        raise ValueError("Allocation IDs do not match the scenario")

    # 1: Determine the common market price
    for agg in scenario.aggregators:
        p_lim_kw = allocation.limits_kw[agg.aggregator_id]

        if not math.isfinite(p_lim_kw):
            raise ValueError("Power limits must be finite")

        if not agg.p_min_kw <= p_lim_kw <= agg.p_nom_kw:
            raise ValueError("Power limit outside feasible bounds")

        flexibility_kw = agg.p_nom_kw - p_lim_kw

        if flexibility_kw > 1e-6:
            marginal = marginal_offer_cost(agg, p_lim_kw)
            marginal_costs.append(marginal)

            if agg.p_min_kw + 1e-6 < p_lim_kw < agg.p_nom_kw - 1e-6:
                interior_costs.append(marginal)

    # Interior marginal costs should agree at a smooth optimum
    if interior_costs:
        market_price = sum(interior_costs) / len(interior_costs)
    else:
        # Explicit convention when no aggregator has an interior solution
        market_price = max(marginal_costs, default=0.0)

    if not math.isfinite(market_price) or market_price < -1e-8:
        raise ValueError("Invalid uniform market price")

    market_price = max(0.0, market_price)

    # 2: Calculate payments
    for agg in scenario.aggregators:
        p_lim_kw = allocation.limits_kw[agg.aggregator_id]

        flexibility_kw = agg.p_nom_kw - p_lim_kw
        payment = market_price * flexibility_kw

        payments[agg.aggregator_id] = payment

    return Payments(payments)
