
"""
Controlled scarcity and market concentration experiments.

Research extension of the CLS model.

The required flexibility threshold is a diagnostic assumption.
It is NOT enforced by the original Heinrich allocation model.
"""

from cls_market.models import Aggregator, DSO, MarketScenario


# ---------------------------------------------------------
# 1. Experimental assumptions
# ---------------------------------------------------------

REQUIRED_FLEXIBILITY_KW = 60.0
TOTAL_NOMINAL_KW = 200.0

# Vary available flexibility while keeping nominal power fixed
FLEXIBILITY_LEVELS_KW = (80.0, 100.0, 120.0)

# Market shares of three aggregators
MARKET_STRUCTURES = {
    "balanced": (1 / 3, 1 / 3, 1 / 3),
    "moderate": (0.50, 0.30, 0.20),
    "concentrated": (0.70, 0.20, 0.10),
    "dominant": (0.85, 0.10, 0.05),
}


# ---------------------------------------------------------
# 2. Common cost curves
# ---------------------------------------------------------

def aggregator_cost(
    limit_kw: float,
    nominal_kw: float,
    max_flex_kw: float,
) -> float:
    """
    Synthetic aggregator cost in EUR.

    Flexibility supplied = nominal_kw - limit_kw.

    All aggregators use the same normalized cost function.
    This keeps cost assumptions comparable across structures.
    """

    flexibility_kw = nominal_kw - limit_kw

    return (
        8.0 * flexibility_kw**2 / max_flex_kw
    )


def dso_cost(total_caps_kw: float) -> float:
    """
    Synthetic convex DSO operating cost in EUR.

    Identical in every experimental scenario.
    """

    return 0.04 * total_caps_kw**2


# ---------------------------------------------------------
# 3. Generate controlled market scenarios
# ---------------------------------------------------------

def make_controlled_scarcity_scenarios(
) -> list[MarketScenario]:
    """
    Generate 12 controlled markets.

    Experiment dimensions:
        - Four market concentration structures
        - Three total flexibility levels

    Controlled variables:
        - Total nominal power: 200 kW
        - Required flexibility: 60 kW
        - DSO cost function
        - Normalized aggregator cost function

    Returns:
        List of 12 reproducible MarketScenario objects.
    """

    scenarios = []

    for structure_name, shares in MARKET_STRUCTURES.items():

        # Market shares must add up to one
        assert abs(sum(shares) - 1.0) < 1e-9

        for total_flex_kw in FLEXIBILITY_LEVELS_KW:

            aggregators = []

            for index, share in enumerate(shares):

                aggregator_id = f"AGG_{index + 1}"

                # Allocate nominal power according to market share
                nominal_kw = TOTAL_NOMINAL_KW * share

                # Allocate technical flexibility accordingly
                max_flex_kw = total_flex_kw * share

                # Minimum contractual cap
                minimum_kw = nominal_kw - max_flex_kw

                # Bind the current parameters to this cost curve
                def cost(
                    limit_kw: float,
                    nominal: float = nominal_kw,
                    maximum: float = max_flex_kw,
                ) -> float:

                    return aggregator_cost(
                        limit_kw=limit_kw,
                        nominal_kw=nominal,
                        max_flex_kw=maximum,
                    )

                aggregator = Aggregator(
                    aggregator_id=aggregator_id,
                    p_min_kw=minimum_kw,
                    p_nom_kw=nominal_kw,
                    true_cost=cost,
                    offer_cost=cost,
                )

                aggregators.append(aggregator)

            # Create an identical DSO cost model for each market
            dso = DSO(cost=dso_cost)

            scenario = MarketScenario(
                name=f"{structure_name}_F{total_flex_kw:g}",
                aggregators=tuple(aggregators),
                dso=dso,
            )

            # Verify the controlled experiment assumptions
            total_nominal = sum(
                agg.p_nom_kw for agg in scenario.aggregators
            )

            total_available = sum(
                agg.p_nom_kw - agg.p_min_kw
                for agg in scenario.aggregators
            )

            assert abs(total_nominal - TOTAL_NOMINAL_KW) < 1e-8
            assert abs(total_available - total_flex_kw) < 1e-8

            scenarios.append(scenario)

    return scenarios