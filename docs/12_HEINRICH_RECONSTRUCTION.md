
# Heinrich et al. – Reference Model and Experimental Validation

## 1. Reference

Heinrich, C., Ziras, C., Jensen, T. V., Bindner, H. W.,
and Kazempour, J. (2021).

*A Local Flexibility Market Mechanism with Capacity
Limitation Services.*

Energy Policy, 156, Article 112335.

DOI: https://doi.org/10.1016/j.enpol.2021.112335

## 2. Scope

This project implements a simplified CLS market model
based on the allocation and payment framework discussed
by Heinrich et al.

Implemented mechanisms:
- Pay-as-bid
- Uniform pricing
- Uni-sided VCG

The numerical reference experiments focus on uni-sided VCG.

The implementation is a reduced-form reconstruction,
not an exact replication of the Bornholm case study.

## 3. Model

The allocation minimizes total reported costs:

    min sum_i C_i(P_i) + C_DSO(sum_i P_i)

subject to individual power-limit bounds:

    P_min_i <= P_i <= P_nom_i

The offered aggregator cost functions and DSO cost
function are modeled using exponential curves.

Uni-sided VCG payments are calculated using a
counterfactual optimization for each aggregator.

An aggregator excluded from CLS participation remains
at its nominal power limit and remains in the DSO cost.

Economic metrics distinguish:
- Actual aggregator costs
- Reported bids
- Monetary transfers
- Aggregator profits
- DSO operating costs
- DSO total expenses
- True total system costs

## 4. Reference portfolio

The baseline uses:

| Participant | Assets | Nominal power |
|---|---:|---:|
| EV1 | 101 EVs | 371.68 kW |
| EV2 | 68 EVs | 250.24 kW |
| HEAT | 150 heaters | 252.00 kW |
| Total | | 873.92 kW |

The reference transformer rating is 1200 kVA.

This kVA value is scenario metadata, not a physical
kW constraint in our numerical optimization.

## 5. Cost calibration and data provenance

The original numerical cost curves have not been
reproduced from the underlying Bornholm measurements.

Instead, synthetic profile parameters are loaded from
the project's existing CSV database.

Selected profiles:

| Participant | Synthetic profile |
|---|---|
| EV1 | AGG_101 |
| EV2 | AGG_102 |
| HEAT | AGG_011 |
| DSO | DSO_001 |

AGG_011 represents a residential-bundle proxy,
not an empirically calibrated heater portfolio.

The parameter adapter rescales the synthetic curves
to the paper's portfolio sizes.

The resulting costs are expressed in EUR.

These coefficients and results must not be presented
as the original coefficients or DKK results in the paper.

## 6. Baseline results

Synthetic baseline results:

| Metric | Value |
|---|---:|
| Total nominal power | 873.92 kW |
| Procured flexibility | 148.36 kW |
| VCG payments | 1078.15 EUR |
| DSO no-CLS operating costs | 4987.71 EUR |
| DSO net benefit | 27.97 EUR |

These are results of our synthetic simulation (fresh run 2026-12-19),
not values reproduced from Heinrich's original tables. The prior documented VCG
payment was EUR 1,078.16; reruns vary slightly with numerical solver/library versions.

For a supplementary comparison using the same fixed truthful offers and common
allocation (148.36 kW flexibility; EUR 4,723.04 true system cost), see
[mechanism comparison CSV](../results/heinrich_mechanism_comparison.csv):

| Rule | Payments (EUR) | DSO net benefit (EUR) |
|---|---:|---:|
| Pay-as-Bid | 841.46 | 264.67 |
| Uniform Pricing | 1042.60 | 63.52 |
| Uni-sided VCG | 1078.15 | 27.97 |

This comparison does not establish relative performance under strategic bidding.

## 7. Sensitivity experiment A: Cost of lost load

Independent variable:

    Outage compensation: 0.00 to 1.00
    eurocent/customer/minute

21 scenarios are evaluated.

The implemented model assumes that all modeled
DSO costs scale linearly with outage compensation.

This assumes no additional independent DSO cost terms.

Findings from the synthetic simulation:

- Low compensation rates induce little or no CLS.
- Higher compensation rates increase procurement.
- VCG payments increase with the value of avoiding outages.
- Total procured flexibility eventually reaches a plateau.

This sensitivity is illustrative and cannot establish
the empirical response of the Bornholm distribution grid.

## 8. Sensitivity experiment B: EV market shares

Independent variable:

    Share of EV1 in the 169-EV fleet

36 scenarios are evaluated, including:
- EV1 = 0 and EV2 = 169
- The original split EV1 = 101 and EV2 = 68
- EV1 = 169 and EV2 = 0

Total EV capacity and heater portfolio remain constant.

Synthetic EV cost curves are adjusted using
a documented fleet-size scaling assumption.

Findings:

- Total VCG payments vary with EV1's fleet share.
- The DSO's net benefit varies with the portfolio split.
- EV2 earns approximately zero profit under the
  selected synthetic parameterization.

IMPORTANT:

EV1 and EV2 have different synthetic cost profiles.

The experiment therefore does NOT identify a pure
causal effect of market concentration.

Differences in participant cost structures and
portfolio composition also influence the outcomes.

## 9. Validation strategy

Validation includes:

1. Independently calculated economic accounting examples.
2. Separation of true costs and reported offers.
3. Portfolio capacity consistency.
4. Contractual power-limit feasibility.
5. Payment and profit accounting identities.
6. Baseline consistency across sensitivity experiments.
7. Tests for zero and full EV market shares.
8. CSV export and re-import checks.
9. Regression checkpoints for synthetic baseline values.

Passing these tests demonstrates internal consistency,
not an exact validation against Heinrich's empirical data.

## 10. Limitations

The main limitations are:

- No empirical Bornholm input dataset.
- No exact reproduction of original cost-curve fits.
- No detailed network power-flow simulation.
- Transformer kVA is not converted into a hard kW cap.
- Synthetic costs are not empirical observations.
- Simplified proportional scaling of outage costs.
- No strategic bidding equilibrium simulation.
- Market-share effects are confounded by cost heterogeneity.
- No numerical transformer-rating sensitivity experiment.
- No comprehensive independent verification of all
  theoretical properties of the payment mechanisms.

The paper's original numerical findings therefore
cannot be claimed as reproduced exactly.

## 11. AI assistance

The allocation and payment mechanisms were developed
and examined as part of the student's own implementation work.

AI assistance was subsequently used for experiment
runners, input adapters, plotting, regression tests,
documentation, and code review.

Numerical results and scientific interpretations remain
subject to explicit validation by the student.

AI-generated implementation and test suggestions must
not be represented as independently verified evidence.

## 12. Research transition

The Heinrich-inspired reference case serves as the
starting point for the project's own contribution:

    Market scarcity and pivotal aggregators
    in local flexibility markets.

The next research stage will define explicit scarcity
and pivotality measures, construct controlled cases,
and investigate impacts on uni-sided VCG payments,
DSO benefit, and market outcomes.

A hard required-flexibility threshold, if introduced,
will be documented as an additional model assumption
rather than attributed to Heinrich's original framework.