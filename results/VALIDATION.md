# Reproduction record — 2026-12-19

Input implementation: c00574b57f8c6b60c413161b8df6277061758778. Source/data blobs were retrieved by exact commit and verified against GitHub blob identifiers. Core algorithms unchanged.

Environment: Python 3.12.16; NumPy 1.26.4; SciPy 1.17.1; pytest 9.2.0; Matplotlib 3.11.2; pandas 2.3.3.

Command: `python scripts/reproduce_results.py` from the repository root with package available on PYTHONPATH. Exit code 0.

- **174 passed** (no failures or skips reported).
- Six experiment runners succeeded (1 + 21 + 36 + 12 + 108 + 144 = 322 scenario evaluations, with some baseline points repeated).
- All 27 soft-cost robustness comparisons positive; 3.19%–25.02%. Analytical reference, resource-cost and procurement invariance checks passed.
- B3: 24 positive / 12 approximately flat / 0 negative; 36 actual reserve scenarios. Feasibility and cost invariance checks passed.
- Both plotting scripts succeeded (10 figures, each in PNG and PDF). Previously committed figure files retained; regenerated figures available via the runner.
- Supplementary three-mechanism baseline comparison generated with the existing API and a shared allocation check.

## CSV integrity

| File | Data rows | SHA-256 |
|---|---:|---|
| binding_pivotal.csv | 144 | `feb750cb958503bc97f9985be0b0cc72333bce438b6a61b319735952cb0c5a63` |
| binding_pivotal_summary.csv | 36 | `0e8b707ba824fd6046d7c2d1f85bd5f91130b2d69d8e49e5fc162cde06cb136d` |
| heinrich_baseline.csv | 1 | `a38682a425e25f20bf8a0aff9f1ff1f01f3150bd4e4ab909c062333e02016b96` |
| heinrich_ev_share.csv | 36 | `3608b403120e3ddf8d8af75c86fae27f8886d9c258e3c137ba3d9a99fce90834` |
| heinrich_lost_load.csv | 21 | `939f2c1ca40279526eaa78da625a82b63eb8a4233222247679a890d59c5351c3` |
| heinrich_mechanism_comparison.csv | 3 | `c0ceb7acfc10fc2acaef2cbd64ace0467b732d361b55c9b0db50e39c9f2e970f` |
| scarcity_experiment.csv | 12 | `1f3d134b83798ad04e68e161f50ad70e93327034471ba82afd1130e336ca3f41` |
| scarcity_robustness.csv | 108 | `05715f6f2929fee021dd7521c41d2e757db6945710237f6b8778cbe21930ec05` |
| scarcity_robustness_summary.csv | 27 | `893fcf6c842b56277d30a1c6c5e296b5dfb61aae82030faa8bbba645a792ccb1` |

Checksums describe this exact archived run; regenerated numerical values can differ slightly across solver/library versions. Test and analytical tolerances, not exact bitwise equality, are the scientific checks.

Assistance: the execution and documentation were performed by ChatGPT; student independent interpretation and verification remain pending.
