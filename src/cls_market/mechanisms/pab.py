"""Pay-as-bid. Read Heinrich et al. Eq. (4) before implementing."""

from ..models import Allocation, MarketScenario, Payments


def pay_as_bid(scenario: MarketScenario, allocation: Allocation) -> Payments:
    """Compute transfers based on bids at the allocated contractual caps.

    """
    payments = {}

    for agg in scenario.aggregators:
    # TODO 1: Get the optimal power limit


    # TODO 2: Calculate payment using offer_cost

    # TODO 3: Store payment by aggregator ID

    return Payments(payments)
