
"""Uni-sided VCG transfers. Compare Heinrich et al. Eq. (6)-(11)."""

from ..models import Allocation, MarketScenario, Payments
from ..allocation import solve_allocation


def uni_sided_vcg(scenario: MarketScenario, allocation: Allocation) -> Payments:
    """
    Calculate uni-sided VCG payments according to Heinrich et al. (Eq. 6-11).

    Each aggregator receives a payment based on the additional costs
    imposed on the other market participants if it cannot provide
    CLS flexibility.

    For each aggregator, a counterfactual allocation is optimized
    with its power limit fixed at nominal power. The aggregator
    remains in the network and is included in the DSO cost calculation.

    Args:
        scenario: Market participants, their reported cost functions
                  and the DSO cost function.
        allocation: Original optimized contractual power limits
                    for all aggregators.

    Returns:
        Payments: Individual VCG payments in EUR, indexed by
                  aggregator ID.
    """

    payments = {}

    for agg in scenario.aggregators:
        # Fix the current aggregator at p_nom_kw -> No CLS flexibility
        counterfactual = solve_allocation(scenario, fixed_nominal_ids=frozenset({agg.aggregator_id}))

        # Costs of OTHERS in original allocation
        original_other_costs = 0.0

        # Other aggregators' offer costs + DSO costs
        for other in scenario.aggregators:

            # Skip the current aggregator -> Do not count own costs
            if other.aggregator_id == agg.aggregator_id:
                continue

            # Add the offered costs in the ORIGINAL allocation
            original_other_costs += other.offer_cost(allocation.limits_kw[other.aggregator_id])

        # Add the DSO costs -> All aggregators remain in the network
        total_caps_kw = sum(allocation.limits_kw.values())
        original_other_costs += scenario.dso.cost(total_caps_kw)

        # Costs of OTHERS in counterfactual allocation
        counterfactual_other_costs = 0.0

        # Other aggregators' offer costs + DSO costs
        for other in scenario.aggregators:

            # Skip the current aggregator -> Do not count own costs
            if other.aggregator_id == agg.aggregator_id:
                continue

            # Add the offered costs in the COUNTERFACTUAL allocation
            counterfactual_other_costs += other.offer_cost(counterfactual.limits_kw[other.aggregator_id])

        # Add the DSO costs -> Include fixed aggregator's nominal power
        total_caps_kw = sum(counterfactual.limits_kw.values())
        counterfactual_other_costs += scenario.dso.cost(total_caps_kw)

        # Calculate VCG payment -> External costs caused without this aggregator
        vcg_costs = counterfactual_other_costs - original_other_costs

        # Store individual payment by aggregator ID
        payments[agg.aggregator_id] = vcg_costs

    # Return all VCG payments as Payments object
    return Payments(payments)