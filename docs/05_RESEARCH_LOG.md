# 05 | Research log

A short record of decisions, validations and open questions. Do not record every tutoring question.

## 2026-11-18 | Initial research scaffold

- Choice: preserve Heinrich's CLS allocation and payment mechanisms as baseline.
- Potential extension: scarcity, concentration and counterfactual edge cases.
- Scope boundary: no second equilibrium model or reinforcement learning.
- Pending: exact original equations, toy versus paper-calibrated DSO costs, numerical solver, uniform price convention, and benchmark scarcity definition.
- Validation state: no research algorithms implemented; smoke tests are not research validation.
- AI involvement: project structure, TODO prompts, docstrings and testing templates prepared with ChatGPT. Student will derive, implement and validate the mechanisms.

## 2026-12-11 | Heinrich-inspired baseline (9a00998)

- Reconstructed the three payment rules and the reference portfolio using synthetic cost profiles, not Bornholm measurements.
- Recorded baseline, 21 outage-compensation and 36 EV-share evaluations plus integration/regression tests in docs/12_HEINRICH_RECONSTRUCTION.md.
- EV-share effects mix changes in market shares and heterogeneous synthetic costs.

## 2026-12-13 | Controlled scarcity, robustness and B3 (c00574b)

- Controlled market structures hold total available flexibility, nominal load and normalized costs fixed.
- B3 introduces a minimum flexibility threshold and priced reserve as an explicit extension, not a feature attributed to Heinrich.
- Documented 144 B3 evaluations, 36 comparisons and 174 passing tests; strategic bidding not simulated.

## 2026-12-19 | Reproduction and computational handover

- ChatGPT fetched exact tracked source/data blobs at c00574b57f8c6b60c413161b8df6277061758778 and re-ran all 174 tests (all passed) and existing experiment/plot scripts.
- Reproduced 322 scenario evaluations, including 264 extension evaluations and repeated baseline points. Saved nine CSVs, including a supplementary fixed-offer three-mechanism baseline comparison and two comparison summaries.
- Soft-cost robustness: 27/27 positive dominant-minus-balanced VCG changes (3.19–25.02%); B3: 24 positive, 12 flat, zero negative (0.05 EUR tolerance). The actual reserve is used in 36 B3 allocations.
- Added a reproducibility runner wrapping the existing experiment APIs; no core market algorithms changed. Removed the CSV ignore rule and saved checksums.
- Decision proposed for review: freeze code for the narrower VCG scarcity/pivotality paper and ask Alexander whether the scope is sufficient. No strategy analysis, novelty claim or email sent.
- Student review remains necessary: confirm derived assumptions and test interpretation, source attribution, and personal contribution; see AI record and paper handover.

## Entry template

### YYYY-MM-DD | [Task and commit]

- Problem and relevant equation:
- My chosen assumptions:
- My own predicted result:
- Changes I implemented:
- Tests / independent cross-checks:
- Result and limitations:
- AI / library assistance:
- Remaining uncertainty:
