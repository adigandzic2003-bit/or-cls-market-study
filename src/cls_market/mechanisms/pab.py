"""Pay-as-bid. Read Heinrich et al. Eq. (4) before implementing."""

from ..models import Allocation, MarketScenario, Payments


def pay_as_bid(scenario: MarketScenario, allocation: Allocation) -> Payments:
    """
    Calculate pay-as-bid payments according to Heinrich et al. (Eq. 4).

    Each aggregator receives a payment equal to its reported offer cost
    evaluated at the optimized contractual power limit.

    Args:
        scenario: Market participants and their reported cost functions.
        allocation: Optimized contractual power limits for all aggregators.

    Returns:
        Payments: Individual aggregator payments in EUR, indexed by
        aggregator ID.
    """

    payments = {}

    for agg in scenario.aggregators:

        p_lim_kw = allocation.limits_kw[agg.aggregator_id]  # Get optimized power limit from allocation
        payment = agg.offer_cost(p_lim_kw)  # Calculate payment using offer costs, not true costs
        payments[agg.aggregator_id] = payment   # Store payment by aggregator ID

    return Payments(payments)
