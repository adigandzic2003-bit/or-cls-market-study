"""Heinrich et al. (2022): CLS baseline and sensitivity experiments.

Paper: https://doi.org/10.1016/j.enpol.2021.112335
Section 5.3, Figs. 10-12. This is a reduced-form reconstruction,
NOT an exact Bornholm grid/EV scheduling replication.

Paper portfolio sizes are fixed below. Numeric exponential fit parameters
are NOT supplied here: provide verified or explicitly synthetic parameters.
All curve parameters and monetary outputs use EUR (NOT the paper's DKK).
"""

from dataclasses import dataclass, replace
from collections.abc import Mapping, Sequence
from pathlib import Path
import csv
import json
import math

from ..curves import exponential_aggregator_cost, exponential_dso_cost
from ..models import Aggregator, DSO, MarketScenario
from ..experiments import run_comparison


# Paper, Section 5.1: portfolio sizes and electrical nameplate capacities.
TOTAL_EVS = 169
BASE_EV1 = 101
BASE_EV2 = 68
HEATER_COUNT = 150
EV_KW_PER_ASSET = 3.68
HEATER_KW_PER_ASSET = 1.68
BASE_TRANSFORMER_KVA = 1200.0  # NOT directly interchangeable with kW.
BASE_LOST_LOAD_EUROCENT_PER_MIN = 0.5


@dataclass(frozen=True)
class AggregatorFit:
    """Exponential aggregator cost: a * exp(b * P_lim) + c [EUR].

    c = -a * exp(b * P_nom), ensuring zero cost at nominal cap.
    min_cap_fraction is an EXPLICIT MODEL INPUT, not taken from the paper.
    """

    a_eur: float
    b_per_kw: float
    min_cap_fraction: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.a_eur) and self.a_eur > 0):
            raise ValueError("a_eur must be positive and finite")
        if not (math.isfinite(self.b_per_kw) and self.b_per_kw < 0):
            raise ValueError("b_per_kw must be negative and finite")
        if not (math.isfinite(self.min_cap_fraction)
                and 0 <= self.min_cap_fraction < 1):
            raise ValueError("min_cap_fraction must lie in [0, 1)")


@dataclass(frozen=True)
class DSOFit:
    """Exponential DSO cost: alpha * exp(beta * total_caps) + gamma [EUR]."""

    alpha_eur: float
    beta_per_kw: float
    gamma_eur: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.alpha_eur) and self.alpha_eur > 0):
            raise ValueError("alpha_eur must be positive and finite")
        if not (math.isfinite(self.beta_per_kw) and self.beta_per_kw > 0):
            raise ValueError("beta_per_kw must be positive and finite")
        if not math.isfinite(self.gamma_eur):
            raise ValueError("gamma_eur must be finite")


@dataclass(frozen=True)
class HeinrichFits:
    """Curve coefficients. Record provenance in calibration_source."""

    ev1: AggregatorFit
    ev2: AggregatorFit
    heaters: AggregatorFit
    dso: DSOFit
    calibration_source: str

    def __post_init__(self) -> None:
        if not self.calibration_source.strip():
            raise ValueError("Document whether fits are reconstructed or synthetic")


@dataclass(frozen=True)
class HeinrichCase:
    scenario: MarketScenario
    experiment: str
    x_value: float
    x_unit: str
    ev1_count: int
    ev2_count: int
    transformer_kva: float
    lost_load_eurocent_per_customer_min: float
    calibration_source: str


def _aggregator(name: str, count: int, kw_per_asset: float,
                fit: AggregatorFit) -> Aggregator:
    nominal_kw = count * kw_per_asset
    minimum_kw = nominal_kw * fit.min_cap_fraction
    curve = exponential_aggregator_cost(
        a=fit.a_eur,
        b=fit.b_per_kw,
        p_nom_kw=nominal_kw,
        p_min_kw=minimum_kw,
    )
    return Aggregator(name, minimum_kw, nominal_kw, curve, curve)


def _build_case(fits: HeinrichFits, experiment: str,
                x_value: float, x_unit: str,
                ev1_count: int = BASE_EV1,
                transformer_kva: float = BASE_TRANSFORMER_KVA,
                lost_load: float = BASE_LOST_LOAD_EUROCENT_PER_MIN) -> HeinrichCase:
    if type(ev1_count) is not int or not (0 <= ev1_count <= TOTAL_EVS):
        raise ValueError("ev1_count must be an integer between 0 and 169")
    if not (math.isfinite(transformer_kva) and transformer_kva > 0):
        raise ValueError("transformer_kva must be positive")
    if not (math.isfinite(lost_load) and lost_load >= 0):
        raise ValueError("lost_load must be nonnegative and finite")

    ev2_count = TOTAL_EVS - ev1_count
    aggregators = []
    # At zero market share, omit the empty provider rather than fabricate
    # a participant with positive capacity.
    if ev1_count:
        aggregators.append(_aggregator("EV1", ev1_count, EV_KW_PER_ASSET, fits.ev1))
    if ev2_count:
        aggregators.append(_aggregator("EV2", ev2_count, EV_KW_PER_ASSET, fits.ev2))
    aggregators.append(_aggregator("HEAT", HEATER_COUNT, HEATER_KW_PER_ASSET,
                                   fits.heaters))

    base_curve = exponential_dso_cost(
        fits.dso.alpha_eur, fits.dso.beta_per_kw, fits.dso.gamma_eur
    )
    # This sensitivity assumes ALL modeled DSO costs arise from customer
    # outage compensation and are proportional to the compensation rate.
    # It does not replace a calibrated transformer-specific network model.
    multiplier = lost_load / BASE_LOST_LOAD_EUROCENT_PER_MIN

    def dso_cost(total_caps_kw: float) -> float:
        return multiplier * base_curve(total_caps_kw)

    # Do NOT insert transformer_kva as network_limit_kw: kVA is not kW.
    label = f"heinrich_{experiment}_{x_value:g}{x_unit}"
    scenario = MarketScenario(label, tuple(aggregators), DSO(dso_cost))
    return HeinrichCase(
        scenario=scenario,
        experiment=experiment,
        x_value=float(x_value),
        x_unit=x_unit,
        ev1_count=ev1_count,
        ev2_count=ev2_count,
        transformer_kva=float(transformer_kva),
        lost_load_eurocent_per_customer_min=float(lost_load),
        calibration_source=fits.calibration_source,
    )


def make_heinrich_baseline(fits: HeinrichFits) -> HeinrichCase:
    """Original portfolio sizes, with supplied (not fabricated) curve fits."""
    return _build_case(fits, "baseline", BASE_TRANSFORMER_KVA, "kVA")


def make_ev_share_scenarios(
    fits_by_ev1_count: Mapping[int, HeinrichFits],
) -> list[HeinrichCase]:
    """Figure 11a/12a: change EV1 share, holding total EVs = 169.

    Provide separately justified curve fits for EACH portfolio split.
    Reusing fixed exponential coefficients across differently sized EV
    fleets is not automatically equivalent to Heinrich's recalibration.
    """
    return [
        _build_case(fits, "ev_share", 100.0 * count / TOTAL_EVS, "pct",
                    ev1_count=count)
        for count, fits in sorted(fits_by_ev1_count.items())
    ]


def make_transformer_scenarios(
    baseline_fits: HeinrichFits,
    dso_fit_by_kva: Mapping[float, DSOFit],
) -> list[HeinrichCase]:
    """Figure 11b/12b: transformer-rating sweep.

    Each kVA rating requires its OWN DSO curve fit from network analysis.
    Simply updating a metadata field cannot produce this sensitivity.
    """
    return [
        _build_case(replace(baseline_fits, dso=dso_fit),
                    "transformer", kva, "kVA", transformer_kva=kva)
        for kva, dso_fit in sorted(dso_fit_by_kva.items())
    ]


def make_lost_load_scenarios(
    baseline_fits: HeinrichFits,
    eurocent_per_customer_min: Sequence[float],
) -> list[HeinrichCase]:
    """Figure 11c: vary outage compensation (eurocent/customer/minute).

    Assumes DSO operating costs scale linearly with outage compensation.
    This simplification is valid only if other DSO cost terms are excluded.
    """
    return [
        _build_case(baseline_fits, "lost_load", rate, "eurocent_per_min",
                    lost_load=rate)
        for rate in eurocent_per_customer_min
    ]


def run_heinrich_cases(
    cases: Sequence[HeinrichCase],
    mechanisms: tuple[str, ...] = ("uni_sided_vcg",),
) -> list[dict[str, object]]:
    """Execute cases through the common CLS optimizer and payment rules.

    Uni-sided VCG is the paper's numerical case-study mechanism.
    Other mechanisms are optional *additional* fixed-offer comparisons.
    """
    rows: list[dict[str, object]] = []
    for case in cases:
        counts = {"EV1": case.ev1_count, "EV2": case.ev2_count,
                  "HEAT": HEATER_COUNT}
        for result in run_comparison([case.scenario], mechanisms=mechanisms):
            profits = result["aggregator_profit_eur"]
            assert isinstance(profits, dict)
            rows.append({
                **result,
                "experiment": case.experiment,
                "x_value": case.x_value,
                "x_unit": case.x_unit,
                "transformer_kva": case.transformer_kva,
                "lost_load_eurocent_per_customer_min": (
                    case.lost_load_eurocent_per_customer_min
                ),
                "asset_counts": {key: n for key, n in counts.items() if n},
                "profit_per_asset_eur": {
                    key: profit / counts[key]
                    for key, profit in profits.items()
                },
                "calibration_source": case.calibration_source,
                "money_unit": "EUR",
            })
    return rows


def save_heinrich_results_csv(
    rows: Sequence[dict[str, object]], destination: str | Path
) -> Path:
    """Export all experiment values; nested dictionaries become JSON cells."""
    if not rows:
        raise ValueError("No experiment results to save")
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(value, sort_keys=True)
                if isinstance(value, (dict, list, tuple)) else value
                for key, value in row.items()
            })
    return path


def make_illustrative_fits() -> HeinrichFits:
    """Synthetic smoke-test coefficients; NOT calibrated Heinrich values.

    This is only to demonstrate that the pipeline runs, NOT to use
    as a paper replication or to compare against the original figures.
    """
    return HeinrichFits(
        ev1=AggregatorFit(500.0, -0.010, 0.10),
        ev2=AggregatorFit(350.0, -0.014, 0.10),
        heaters=AggregatorFit(2500.0, -0.012, 0.65),
        dso=DSOFit(2.0, 0.007, 0.0),
        calibration_source="SYNTHETIC DEMO - NOT HEINRICH CALIBRATION",
    )

def make_fits_from_existing_data(
    ev1_id: str = "AGG_101",
    ev2_id: str = "AGG_102",
    heat_id: str = "AGG_011",
    dso_id: str = "DSO_001",
) -> HeinrichFits:
    """
    Build Heinrich-inspired cost parameters from our existing CSV database.

    Reuses:
        data/aggregators/catalog.csv
        data/aggregators/technical.csv
        data/aggregators/costs.csv
        data/dsos/catalog.csv
        data/dsos/technical.csv
        data/dsos/costs.csv

    The parameters are synthetic and rescaled to Heinrich's
    baseline portfolio sizes. They are NOT original paper fits.

    Returns:
        HeinrichFits containing the adjusted cost parameters.
    """

    # Import our existing, validated data loaders
    from ..aggregator_data import load_aggregator_pool
    from ..dso_data import load_dso_pool

    # Load all available profiles from the CSV database
    agg_pool = load_aggregator_pool()
    dso_pool = load_dso_pool()

    # Each Heinrich participant must use a distinct source profile
    if len({ev1_id, ev2_id, heat_id}) != 3:
        raise ValueError(
            "Select three different source aggregator IDs"
        )

    def adjusted_aggregator_fit(
        source_id: str,
        expected_type: str,
        target_nominal_kw: float,
    ) -> AggregatorFit:
        """
        Adapt a synthetic aggregator profile to a Heinrich portfolio.

        Preserve:
            - Minimum-cap fraction
            - Full-flexibility cost
            - Exponential curve shape relative to flexibility

        Args:
            source_id: Identifier in our aggregator database.
            expected_type: Required portfolio category.
            target_nominal_kw: Heinrich nominal power in kW.

        Returns:
            AggregatorFit with adjusted parameters.
        """

        # Find the selected aggregator profile
        profile = agg_pool[source_id]

        # Verify the source portfolio category
        if profile["catalog"]["portfolio_type"] != expected_type:
            raise ValueError(
                f"{source_id} is not a {expected_type} source profile"
            )

        technical = profile["technical"]
        costs = profile["costs"]["heinrich_exponential"]

        # Original synthetic technical parameters
        original_nominal_kw = float(
            technical["p_nom_kw"]
        )
        original_minimum_kw = float(
            technical["p_min_kw"]
        )

        original_flex_kw = (
            original_nominal_kw - original_minimum_kw
        )

        # Preserve the minimum power as a fraction of nominal power
        min_fraction = (
            original_minimum_kw / original_nominal_kw
        )

        # Apply this fraction to the Heinrich portfolio
        target_minimum_kw = (
            target_nominal_kw * min_fraction
        )
        target_flex_kw = (
            target_nominal_kw - target_minimum_kw
        )

        # Adjust the exponential curvature for the new power range
        original_b = float(costs["b"])
        target_b = (
            original_b * original_flex_kw / target_flex_kw
        )

        # Preserve the source profile's total full-flexibility cost
        full_cost_eur = float(
            costs["full_cost_eur"]
        )

        # C(P_min) = full_cost and C(P_nom) = 0
        denominator = (
            math.exp(target_b * target_minimum_kw)
            - math.exp(target_b * target_nominal_kw)
        )

        if denominator <= 0 or not math.isfinite(denominator):
            raise ValueError(
                f"Invalid resized cost curve for {source_id}"
            )

        # Calculate the adjusted exponential scaling coefficient
        target_a = full_cost_eur / denominator

        return AggregatorFit(
            a_eur=target_a,
            b_per_kw=target_b,
            min_cap_fraction=min_fraction,
        )

    # Heinrich baseline: 101 EVs, 68 EVs, 150 heaters
    ev1_nominal_kw = BASE_EV1 * EV_KW_PER_ASSET
    ev2_nominal_kw = BASE_EV2 * EV_KW_PER_ASSET
    heat_nominal_kw = HEATER_COUNT * HEATER_KW_PER_ASSET

    total_nominal_kw = (
        ev1_nominal_kw
        + ev2_nominal_kw
        + heat_nominal_kw
    )

    # Create EV1 cost parameters from our synthetic EV database
    ev1_fit = adjusted_aggregator_fit(
        source_id=ev1_id,
        expected_type="ev_charging_fleets",
        target_nominal_kw=ev1_nominal_kw,
    )

    # Create EV2 cost parameters
    ev2_fit = adjusted_aggregator_fit(
        source_id=ev2_id,
        expected_type="ev_charging_fleets",
        target_nominal_kw=ev2_nominal_kw,
    )

    # Use a residential bundle as a synthetic heater proxy
    heat_fit = adjusted_aggregator_fit(
        source_id=heat_id,
        expected_type="residential_bundle",
        target_nominal_kw=heat_nominal_kw,
    )

    # Load the selected DSO from our existing database
    dso_profile = dso_pool[dso_id]

    dso_technical = dso_profile["technical"]
    dso_costs = dso_profile["costs"]["heinrich_exponential"]

    original_reference_kw = float(
        dso_technical["reference_total_caps_kw"]
    )

    # Rescale the DSO cost curve along the power axis.
    # This preserves its cost at the reference load.
    # It does NOT model transformer kVA as an equivalent kW limit.
    dso_fit = DSOFit(
        alpha_eur=float(dso_costs["alpha"]),
        beta_per_kw=(
            float(dso_costs["beta"])
            * original_reference_kw
            / total_nominal_kw
        ),
        gamma_eur=float(dso_costs["gamma"]),
    )

    # Return the parameter object expected by make_heinrich_baseline()
    return HeinrichFits(
        ev1=ev1_fit,
        ev2=ev2_fit,
        heaters=heat_fit,
        dso=dso_fit,
        calibration_source=(
            "SYNTHETIC CSV PROFILES, RESCALED TO HEINRICH PORTFOLIOS; "
            f"EV1={ev1_id}, EV2={ev2_id}, "
            f"HEAT={heat_id}, DSO={dso_id}; "
            "NOT AN ORIGINAL PAPER CALIBRATION"
        ),
    )