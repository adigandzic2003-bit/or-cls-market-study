
"""
Market scarcity and pivotal aggregator definitions.

Research extension of the CLS market model.

A required flexibility threshold is an additional model
assumption, not part of the original Heinrich allocation.
"""

from dataclasses import dataclass
import math

from ..models import MarketScenario


@dataclass(frozen=True)
class ScarcityMetrics:
    """Technical scarcity indicators for one market."""

    required_flexibility_kw: float
    available_flexibility_kw: float
    scarcity_ratio: float
    feasible: bool
    pivotal_aggregators: tuple[str, ...]


def evaluate_scarcity(
    scenario: MarketScenario,
    required_flexibility_kw: float,
) -> ScarcityMetrics:
    """
    Evaluate technical scarcity and pivotality.

    Args:
        scenario: Existing CLS market scenario.
        required_flexibility_kw: Minimum flexibility required
            by the DSO, in kW.

    Returns:
        ScarcityMetrics with technical feasibility and
        pivotal aggregator identities.

    Note:
        Does not change the original market allocation.
        A technically infeasible case has no pivotality
        classification.
    """

    # Validate the additional flexibility requirement
    if (
        isinstance(required_flexibility_kw, bool)
        or not math.isfinite(required_flexibility_kw)
        or required_flexibility_kw < 0
    ):
        raise ValueError(
            "Required flexibility must be finite and nonnegative"
        )

    # Maximum available flexibility of each aggregator
    flexibility = {
        agg.aggregator_id: agg.p_nom_kw - agg.p_min_kw
        for agg in scenario.aggregators
    }

    # Total technical flexibility available
    available = sum(flexibility.values())

    # Measure how scarce the available flexibility is
    scarcity_ratio = required_flexibility_kw / available

    # Technical feasibility check
    tolerance = 1e-8
    feasible = required_flexibility_kw <= available + tolerance

    pivotal = []

    if feasible:

        for aggregator_id, own_flexibility in flexibility.items():

            # Remaining capacity if this provider is unavailable
            available_without = available - own_flexibility

            # Pivotal if the other providers cannot satisfy demand
            if available_without + tolerance < required_flexibility_kw:
                pivotal.append(aggregator_id)

    return ScarcityMetrics(
        required_flexibility_kw=float(required_flexibility_kw),
        available_flexibility_kw=available,
        scarcity_ratio=scarcity_ratio,
        feasible=feasible,
        pivotal_aggregators=tuple(pivotal),
    )
