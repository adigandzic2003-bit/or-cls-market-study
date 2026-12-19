
# B3 – Binding Flexibility Requirements and Pivotal Aggregators

## 1. Research question

How do market concentration, technical pivotality and
external reserve costs affect uni-sided VCG payments
in local flexibility markets?

This experiment extends the simplified Heinrich-inspired
CLS market implementation.

## 2. Model extension

Unlike the original soft-cost allocation, the B3 model
introduces a binding minimum flexibility requirement.

Let:

- x_i: flexibility provided by aggregator i, in kW
- F_i: maximum available flexibility of aggregator i
- z: external physical reserve, in kW
- R: mandatory flexibility requirement, in kW
- M: external reserve price, in EUR/kW
- N: aggregate nominal network load, in kW

The optimization minimizes:

    sum_i C_i(x_i)
    + C_DSO(N - sum_i x_i - z)
    + M * z

Subject to:

    sum_i x_i + z >= R
    0 <= x_i <= F_i
    0 <= z <= R
    N - sum_i x_i - z >= 0

The external reserve provides a finite-cost fallback if
aggregators cannot fulfill the requirement.

## 3. Synthetic cost assumptions

The main B3 experiment uses:

    N = 200 kW

    C_i(x_i) = 8 * x_i^2 / F_i

    C_DSO(L) = 0.04 * L^2

The same normalized aggregator cost function is used for
all market structures.

The reserve has a constant marginal cost M.

All cost parameters are synthetic and are not calibrated
to an actual electricity distribution network.

## 4. Technical pivotality

A provider i is technically pivotal if:

    sum_j F_j - F_i < R <= sum_j F_j

This means that the mandatory requirement cannot be met
by the other aggregators alone.

If total market flexibility is less than R, the market
is infeasible without reserve and the no-reserve
pivotality classification is undefined.

Technical pivotality is not equivalent to positive
VCG payments.

## 5. VCG implementation

For each aggregator, the model calculates a
counterfactual optimization in which the aggregator
cannot provide flexibility.

Its nominal power remains part of the network load.

All other aggregators and the external reserve remain
available.

The uni-sided VCG payment is the difference between
the costs imposed on the other participants in the
counterfactual and original allocations.

External reserve costs are included in these costs.

## 6. Experimental design

Four market structures:

    Balanced:      33.33 / 33.33 / 33.33 percent
    Moderate:      50 / 30 / 20 percent
    Concentrated:  70 / 20 / 10 percent
    Dominant:      85 / 10 / 5 percent

Three available flexibility levels:

    80, 100, 120 kW

Four mandatory flexibility requirements:

    40, 60, 80, 140 kW

Three reserve prices:

    20, 40, 80 EUR/kW

Total:

    4 * 3 * 4 * 3 = 144 simulations

These generate 36 controlled comparisons between
market structures.

## 7. Numerical results

The experiment completed successfully and was reproduced on 2026-12-19 (see [validation record](../results/VALIDATION.md)). The minimum requirement is imposed in all scenarios, but need not be active at the optimum in every scenario.

Results:

- 144 simulated market scenarios
- 36 controlled concentration comparisons
- 24 positive dominant-minus-balanced concentration effects (> EUR 0.05)
- 12 approximately flat concentration effects (absolute difference <= EUR 0.05)
- 0 negative concentration effects (< -EUR 0.05)
- 36 scenarios with external reserve in the allocation

The existing full test suite passed:

    174 tests passed

Resource-cost invariance and feasibility checks passed
within the implemented numerical tolerances.

## 8. Main findings

### Finding 1: Concentration can increase VCG transfers

Under identical aggregate flexibility, total nominal
load and normalized cost functions, concentrated market
structures can generate substantially higher total
VCG payments.

The effect arises through the externality calculation,
rather than through higher actual resource costs.

### Finding 2: Technical pivotality explains replacement needs

At F = 100 kW and R = 60 kW, removing AGG_1 requires:

    Balanced:       0 kW external reserve
    Moderate:      10 kW external reserve
    Concentrated:  30 kW external reserve
    Dominant:      45 kW external reserve

A positive VCG payment is possible even for a
nonpivotal aggregator because replacing its flexibility
may still be economically costly.

### Finding 3: Reserve price changes payment exposure

Higher reserve prices can substantially amplify the
VCG payments associated with concentrated markets.

The reserve price influences the counterfactual cost
of replacing an aggregator.

### Finding 4: The effect is not monotonic in scarcity

At an external reserve price of EUR 40/kW, the largest
observed dominant-minus-balanced VCG differences include:

    F=100 kW, R=60 kW: EUR 1,244.2

    F=120 kW, R=80 kW: EUR 1,627.2

The concentration effect is not simply increasing
with the ratio R/F.

### Finding 5: Concentration effects can disappear

When the flexibility requirement equals or exceeds
total available market flexibility, all aggregator
capacity can be fully utilized.

Under the selected cost assumptions, the VCG payment
to each provider then equals its capacity valued at
the external reserve price.

Total payments consequently depend on aggregate
capacity rather than the distribution of that capacity.

Thus, a zero concentration premium in this regime
does not mean that scarcity is absent.

## 9. Interpretation

Technical pivotality and VCG externalities are
related but distinct economic concepts.

Market concentration affects the cost of replacing
individual aggregators.

However, whether this raises total VCG transfers
depends on the available flexibility, required
procurement level and outside reserve price.

The strongest concentration premium does not
necessarily occur under maximum scarcity.

## 10. Scientific limitations

- All numerical scenarios are synthetic.
- The model represents one network segment.
- There is no detailed AC power-flow model.
- The external reserve is perfectly available.
- Reserve costs are linear and exogenously specified.
- Providers use truthful reported cost functions.
- Strategic bidding is not simulated.
- No stochastic availability or network uncertainty.
- The same normalized cost structure is used across
  the controlled market structures.
- Results do not establish a general theorem about
  arbitrary electricity market designs.
- This B3 extension is not part of the original
  Heinrich numerical case study.

## 11. Reproducibility

Implementation:

    src/cls_market/experiment_cases/binding_requirement.py

Experiment runner:

    scripts/run_binding_pivotal.py

Visualization:

    scripts/plot_binding_pivotal.py

Tests:

    tests/test_binding_requirement.py

Results:

    results/binding_pivotal.csv
    results/binding_pivotal_summary.csv

Figures:

    results/figures/b3_vcg_concentration.*
    results/figures/b3_vcg_requirement.*
    results/figures/b3_concentration_heatmap.*
    results/figures/b3_pivotal_counterfactual.*

## 12. Conclusion

In the investigated synthetic CLS markets, increased
market concentration can substantially raise VCG
payments even without increasing true system costs.

The size of this concentration premium depends on
technical scarcity and the external reserve price.

Under fully utilized capacity conditions, the
concentration premium can disappear entirely.

This establishes a model-specific and analytically
interpretable research result for the project.