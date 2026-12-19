# Research summary | OR seminar
**19 December 2026 — computational handover; proposed paper scope, subject to supervisor and student review**

## Research question

**How do market concentration, technical scarcity and external reserve costs affect uni-sided VCG payments and the financial benefit of the distribution system operator (DSO) in local flexibility markets?**

Proposed working title: *Market Scarcity and Pivotal Aggregators: A Computational Analysis of Uni-Sided VCG in Local Flexibility Markets.*

This narrows the original proposal on scarcity and strategic bidding. Strategic bidding is not simulated; supervisor feedback on this focus is pending.

## Reference reconstruction

Heinrich et al. (2021), DOI [10.1016/j.enpol.2021.112335](https://doi.org/10.1016/j.enpol.2021.112335), provides the CLS allocation and payment framework. The implementation uses synthetic cost profiles scaled to the reference portfolios: 101 + 68 EVs and 150 heaters, 873.92 kW nominal power. It is not a reproduction of empirical Bornholm cost fits or network physics.

A fresh run produces 148.36 kW of contractual flexibility (16.98% of nominal power) with EUR 4,723.04 of true system costs. For identical truthful offers and the shared allocation:

| Mechanism | Total payments (EUR) | DSO net benefit (EUR) |
|---|---:|---:|
| Pay-as-Bid | 841.46 | 264.67 |
| Uniform Pricing | 1042.60 | 63.52 |
| Uni-sided VCG | 1078.15 | 27.97 |

All three have the same physical allocation and modeled resource costs. This is not a strategic bidding comparison. In 21 outage-compensation cases, higher outage costs increase procurement until a plateau (0 to 336.32 kW). In 36 EV-share cases, payments and DSO benefit vary, but heterogeneous cost profiles confound concentration with composition.

## Controlled extension

Three aggregators have capacity shares ranging from equal thirds (HHI 0.333) to 85/10/5% (HHI 0.735). Compared structures have the same aggregate available flexibility and normalized cost curve. In B3, a mandatory minimum procurement threshold R and priced external physical reserve are additional assumptions; the threshold can be slack at the optimum. Technical scarcity is measured as R/F (F = total available flexibility). A provider is technically pivotal in a feasible no-reserve market when the other providers cannot satisfy R.

| Experiment | Evaluations | Finding |
|---|---:|---|
| Soft-cost scarcity and concentration | 12 | Higher concentration increases VCG payments across each of the three availability levels. A technically feasible 60 kW target need not be reached in the unconstrained soft-cost model (57.14 kW with F=80). |
| Soft-cost robustness | 108 | All 27 matched comparisons show positive dominant-minus-balanced VCG changes, +3.19% to +25.02%. Analytical payment, resource-cost and procurement checks pass. |
| B3 minimum requirement and reserve | 144 | 24/36 matched comparisons positive, 12 flat (within EUR 0.05), zero negative; actual reserve used in 36 allocations. |

Total: 264 extension scenario evaluations, 322 including the reference baseline and two sensitivity series (baseline points may recur). The additional three-rule baseline CSV is a supplementary fixed-offer comparison, not three new independent scenarios.

### Main result: monetary transfers can diverge from real resource costs

At F=100 kW, R=60 kW and reserve price M=EUR 40/kW, total VCG payments rise from EUR 803.56 (balanced) to EUR 2,047.75 (dominant), a EUR 1,244.19 increase (+154.84%), with unchanged true system costs and procurement within numerical tolerances. The reserve needed after excluding the largest provider changes from 0 to 45 kW. The DSO's financial benefit deteriorates accordingly.

At F=120 kW, R=80 kW and M=EUR 40/kW the difference is EUR 1,627.20. Stronger scarcity does not automatically imply a larger concentration premium. For F=R=80 kW and M=EUR 40/kW, both balanced and dominant structures yield EUR 3,200 total VCG payments: when all aggregator flexibility is fully utilized and replacement is supplied at the fixed reserve price, total payments are M times F regardless of capacity distribution under these assumptions.

These are model-specific computational findings, not a universal theorem or empirical estimates. True resource costs exclude monetary transfers. Higher transfers are a financial burden for the DSO, not an increase in real resource costs.

## Validation and limitations

- 174 existing tests passed in a fresh run; all study and plotting scripts succeeded. Analytical reference calculations verify the soft-cost model; selected B3 hand-solvable cases and feasibility/invariance checks support the numerical results.
- Source: exact previously committed scientific implementation (c00574b, 13 December 2026). Nine regenerated CSVs and an environment/checksum record are tracked; the 10 existing plots can be reproduced.
- This is a deterministic single-network-segment model with synthetic costs, homogeneous normalized curves in controlled comparisons and exogenous, always available priced reserve. No empirical grid data, AC power flow, stochastic capacity, strategic equilibrium or strategic markup analysis.
- Robustness to cost levels/exponents is tested for the soft-cost extension, not systematically for all B3 parameter families. The results are not a proof of all mechanism-theoretic properties.
- Unused scaffold helpers are excluded from the study pipeline; student independent review of derivations, assumptions and AI-supported code remains essential. The literature gap and novelty require a focused literature review.

## Paper transition and questions for supervisor

The numerical pipeline is ready for a **proposed focused VCG study**, conditional on independent student review and supervisor feedback. Do not claim completion of the original broader strategic-bidding scope.

1. Is a reduced-form Heinrich reconstruction plus the controlled scarcity/pivotality experiments sufficient in scope for the OR seminar?
2. Is the priced-reserve minimum-requirement extension and the distinction between allocation/resource efficiency and DSO financial costs an appropriate main contribution?
3. Is strategic bidding still required, or may it remain a limitation/future work?
4. Are further robustness dimensions or theoretical derivations expected before finalizing the manuscript?

Next: source/literature review and positioning, methods and verification sections, results and limitations, student oral defense preparation, supervisor feedback; no additional research algorithms unless required.
