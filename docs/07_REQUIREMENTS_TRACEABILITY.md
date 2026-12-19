# 07 | Requirements and acceptance evidence (2026-12-19)

This maps the original project roadmap to evidence, not to official grading criteria. See [results validation](../results/VALIDATION.md) and [paper handover](14_RESEARCH_SUMMARY.md).

| Intended requirement | Evidence | Assessment |
|---|---|---|
| Heinrich CLS reconstruction | allocation.py, mechanisms/, experiment_cases/heinrich_experiment.py, docs/12, test_allocation.py, test_payments.py, test_heinrich_integration.py | Simplified synthetic reconstruction; no original Bornholm calibration |
| Three mechanisms | run_comparison API, tests/test_payments.py, results/heinrich_mechanism_comparison.csv | Implemented; fixed-offer baseline comparison, not strategic equilibrium |
| True costs vs bids/transfers | metrics.py, tests/test_metrics.py | Active accounting checks pass |
| Physical load retained in counterfactual | allocation.py, uni_sided_vcg.py, tests/test_allocation.py and test_binding_requirement.py | Tested |
| Scarcity and concentration | experiment_cases/stress.py, unresolved_questions.py, tests/test_scarcity_metrics.py and test_scarcity_validation.py; results/scarcity_experiment.csv | 12 controlled runs |
| Robustness | scripts/run_scarcity_robustness.py, results/scarcity_robustness*.csv | 108 runs; analytical checks pass; applies to soft-cost model |
| Minimum requirement and reserve | experiment_cases/binding_requirement.py, tests/test_binding_requirement.py, docs/13, results/binding_pivotal*.csv | 144 runs, 36 controlled comparisons; tested |
| Reproducibility | scripts/reproduce_results.py, README, results/VALIDATION.md | Fresh full run passed; CSVs and checksums tracked |
| Strategic bidding | Original broad proposal | Not simulated; scope decision pending |
| Scientific ownership | docs/04, docs/05, docs/06 | Student independent verification/disclosure still required |
| Literature and paper | docs/14 | Manuscript, novelty/literature check and presentation pending |

The computational work supports a focused VCG paper on scarcity and pivotal providers, subject to supervisor feedback. Do not treat the original broader research scope as fully completed.
