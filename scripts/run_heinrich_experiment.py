
"""Run the illustrative Heinrich baseline experiment."""

from cls_market.experiment_cases.heinrich_experiment import (
    make_illustrative_fits,
    make_heinrich_baseline,
    run_heinrich_cases,
)


def main() -> None:
    # Create synthetic demonstration parameters
    fits = make_illustrative_fits()

    # Build Heinrich-inspired baseline scenario
    baseline = make_heinrich_baseline(fits)

    # Run the market experiment
    results = run_heinrich_cases([baseline])

    # Display results
    for result in results:
        print("Scenario:", result["scenario"])
        print("Allocation:", result["allocation_kw"])
        print("Payments:", result["payments_eur"])
        print("DSO benefit:", result["dso_net_benefit_eur"])


if __name__ == "__main__":
    main()