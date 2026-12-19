# CLS Market Study | Operations Research Seminar

**Status (2026-12-19):** Existing computational research code frozen for the proposed focused VCG paper, following a fresh reproduction of the experiments and 174 passing tests. Supervisor feedback and student review are still pending. This is a simplified, synthetic reconstruction of Heinrich et al., not an empirical replication of Bornholm.

## Research question and scope

How do market concentration, technical scarcity and the price of external reserve affect uni-sided VCG payments, true system costs and the DSO's financial benefit?

- One local network segment, one DSO and multiple aggregators.
- Common reported-cost-minimizing allocation; Pay-as-Bid, CLS Uniform Pricing and uni-sided VCG payment rules.
- True costs, reported offers, transfers and profits are separate quantities.
- The Heinrich-inspired baseline uses synthetic CSV profiles scaled to the reference portfolios.
- Controlled scarcity experiments hold aggregate flexibility and normalized cost functions fixed across market structures. The B3 extension explicitly imposes a minimum flexibility requirement and a priced physical reserve.
- Strategic bidding was in the original proposal but is not simulated in the current study. A fixed-offer comparison does not establish strategic incentives or equilibrium. The focused scope is proposed, not yet approved by the supervisor.

## Reproduce

Python 3.11+ is supported by the project configuration. From the repository root:

```bash
git clone https://github.com/adigandzic2003-bit/or-cls-market-study.git
cd or-cls-market-study
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,analysis]'
python scripts/reproduce_results.py
```

This runs the existing test suite, the six experiment series, the two plot scripts, and a supplementary three-mechanism baseline comparison using the existing API. It fails on an unsuccessful subprocess. CSVs are committed in `results/`; plots are in `results/figures/`. Exact environment, counts and checksums: [reproduction record](results/VALIDATION.md). Minor floating-point variation across dependency versions is expected.

## Experiment inventory

| Study | Scenario evaluations | Results |
|---|---:|---|
| Heinrich-inspired synthetic baseline | 1 | [CSV](results/heinrich_baseline.csv) |
| Outage compensation | 21 | [CSV](results/heinrich_lost_load.csv) |
| EV fleet market shares | 36 | [CSV](results/heinrich_ev_share.csv) |
| Controlled soft-cost scarcity | 12 | [CSV](results/scarcity_experiment.csv) |
| Soft-cost robustness | 108 | [CSV](results/scarcity_robustness.csv), [summary](results/scarcity_robustness_summary.csv) |
| B3 minimum requirement and priced reserve | 144 | [CSV](results/binding_pivotal.csv), [summary](results/binding_pivotal_summary.csv) |

These are 322 scenario evaluations (including baseline points repeated in sweeps), of which 264 are extension evaluations. The [supplementary baseline comparison](results/heinrich_mechanism_comparison.csv) contains three payment-rule rows for the same allocation, not three additional independent market scenarios.

## Main findings

- In the synthetic baseline, 148.36 kW of contractual flexibility is procured from 873.92 kW nominal power; VCG payments are about EUR 1,078.15 and DSO net benefit EUR 27.97 on the December 19 run.
- In the soft-cost robustness study, total VCG payments rise in 27/27 controlled dominant-versus-balanced comparisons (+3.19% to +25.02%); true resource costs and procurement are invariant within numerical tolerances.
- In B3, 24/36 matched comparisons are positive, 12 approximately flat and none negative (EUR 0.05 classification tolerance). Greater concentration may increase transfers without raising resource costs. The effect depends on scarcity and the reserve price and can vanish when all provider capacity is used.
- These results apply to the specified synthetic model. They neither establish empirical network impacts nor prove a universal concentration effect.

## Research documentation

- [Research summary and paper handover](docs/14_RESEARCH_SUMMARY.md)
- [Scope](docs/01_SCOPE.md), [model specification](docs/02_MODEL_SPEC.md), [roadmap/status](docs/03_IMPLEMENTATION_TODOS.md)
- [Hand-calculation worksheet](docs/04_HAND_CALCULATIONS.md), [research log](docs/05_RESEARCH_LOG.md), [AI use](docs/06_AI_USAGE.md), [traceability](docs/07_REQUIREMENTS_TRACEABILITY.md)
- [Heinrich reconstruction](docs/12_HEINRICH_RECONSTRUCTION.md), [B3 research](docs/13_BINDING_PIVOTAL_RESEARCH.md)

Historical unused scaffold helpers (`make_toy_scenario`, `make_scarcity_scenarios`, `run_toy_example.py`) are not part of the verified experiment pipeline. The actual implemented study uses `experiment_cases/` and the runners above. Do not equate 174 passing tests with complete verification of every theoretical property or student ownership.

## Reference and contribution policy

Heinrich et al. (2021), *A Local Flexibility Market Mechanism with Capacity Limitation Services*, Energy Policy 156, 112335. https://doi.org/10.1016/j.enpol.2021.112335

MIT License ([LICENSE](LICENSE)). The public repository is for transparency and reproducibility. The owner retains write and merge control. Research and AI assistance are documented; the student must independently understand and defend the mathematical mechanisms and interpretations.
