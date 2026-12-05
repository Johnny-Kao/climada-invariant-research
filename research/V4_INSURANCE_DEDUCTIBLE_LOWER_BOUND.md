# V4 — Insurance Deductible Lower-Bound

**Stage:** Research

**Status:** Baseline RED confirmed; minimal fix under validation

**Upstream:** `CLIMADA-project/climada_python`

**Submission target branch:** `develop`

**Upstream base:** `4baccfa7223b1d92a4482975c908cd3e83a9044d` (2026-12-04)

**Research branch:** `research/v4-insurance-deductible-lower-bound`

## Observation

`ImpactCalc.apply_deductible_to_mat` subtracts `PAA × deductible` from the event/exposure impact matrix and removes exact zeros, but does not impose a zero lower bound. When no cover is applied (including `ignore_cover=True`), a deductible larger than the event loss leaves negative values in the insured-impact matrix. Those values are passed to the risk-metric aggregation.

Relevant implementation: `climada/engine/impact_calc.py:545-576`.

Relevant aggregation: `climada/engine/impact_calc.py:513-542`.

## Contract and mathematical hypothesis

CLIMADA defines MDD as the percentage of an exposed asset's value damaged and PAA as the proportion of assets affected; their product is MDR. The impact matrix before insurance therefore represents expected event loss per exposure, with any hazard fraction already applied.

For an affected exposure, a deductible is an attachment point: damage below it does not trigger a payment. Under the current CLIMADA approximation (PAA weighting and mean conditional damage), expected insured loss is:

`PAA × max(conditional_damage − deductible, 0)`

Equivalently, for the matrix representation:

`max(gross_impact_matrix − PAA × deductible, 0)`

The implementation subtracts the PAA-weighted deductible but omits the zero lower bound. This permits negative insured loss and can bias event and annual risk metrics downward.

## RED evidence

- Baseline Research run on the current upstream `develop` base: [Actions run 47577843319](https://github.com/Johnny-Kao/climada-invariant-research/actions/runs/47577843319).
- Exact test HEAD: `c9f29edba48d0a4d8e735f3a685bc858e8291cd0`.
- Environment creation and dependency installation: PASS.
- Focused test result: **2 failed, 2 passed, 36 deselected**.
- Direct helper regression reproduced negative cells of `-0.5` and `-0.25`.
- End-to-end `ImpactCalc.impact(ignore_cover=True)` produced negative `at_event` in **1,622 of 14,450 events**; observed values included approximately `-8.72e18` and `-5.87e19` for the test deductible of `1e20`.
- Upstream `main` and `develop` differ elsewhere, but the target `impact_calc.py` and `test_impact_calc.py` files were identical at the checked heads. The candidate branch has since been based directly on `develop`.

## Contract evidence

- `ImpactCalc.impact()` activates deductible processing when the exposure deductible column has a positive maximum; cover is optional and can be excluded with `ignore_cover=True`.
- `insured_mat_gen()` applies deductible first and applies cover only if a cover column remains.
- `Exposures` documentation lists `deductible` and `cover` as separate optional columns.
- The San Salvador application tutorial describes deductible as the amount of damage below the insurance layer that does not trigger a payment.
- The older portfolio-level `Impact.calc_risk_transfer()` explicitly floors indemnity at zero with `np.maximum(..., 0)`, consistent with the insurance lower-bound interpretation.
- Historical PR #535 concerns insured-vs-uninsured API semantics, not this numeric lower-bound behavior; it is not a duplicate fix.

## RED/GREEN test plan

1. Direct helper boundary: loss below deductible, exactly equal, and above deductible; PAA values 0, 0.1, 0.5, and 1.
2. End-to-end deductible-only impact with a deductible greater than each exposure's total value; assert no negative values in `at_event`, `eai_exp`, or `aai_agg`.
3. Preserve existing positive insured-impact results with and without cover.
4. Run the focused deductible and insured-impact tests on current upstream `develop` in Research Actions.

## Candidate correction

After subtracting the PAA-weighted deductible, clamp the sparse matrix data to a zero lower bound and eliminate zeros. Preserve existing PAA weighting, cover ordering, sparse representation, and public API. No input validation or unrelated insurance behavior is changed.

## Scope / status

Research only. No upstream Issue, PR, comment, or Staging mutation has been created. The Research repository is independent of the upstream and not a GitHub Fork.
