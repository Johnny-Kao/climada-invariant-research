# V4 — Insurance Deductible Lower-Bound

**Stage:** Research

**Status:** RED test prepared; baseline execution pending

**Upstream:** `CLIMADA-project/climada_python`

**Upstream base:** `cc0b21516a156384f718e328c59b60138dc1775c` (`main`, 2026-11-06)

**Research branch:** `research/v4-insurance-deductible-lower-bound`

## Observation

`ImpactCalc.apply_deductible_to_mat` subtracts `PAA × deductible` from the event/exposure impact matrix and removes exact zeros, but does not impose a zero lower bound. When no cover is applied (including `ignore_cover=True`), a deductible larger than the event loss can therefore leave negative values in the insured-impact matrix. Those values flow into `at_event`, `eai_exp`, and `aai_agg`.

Relevant implementation: `climada/engine/impact_calc.py:545-576`.

Relevant aggregation: `climada/engine/impact_calc.py:513-542`.

## Contract and mathematical hypothesis

CLIMADA defines MDD as the percentage of an exposed asset's value damaged and PAA as the proportion of assets affected; their product is MDR. The current matrix entry before insurance is therefore the expected event loss for an exposure, with any hazard fraction already applied.

For an affected exposure, a deductible is an attachment point: damage below it does not trigger a payment. Under the current CLIMADA approximation (PAA weighting and mean conditional damage), the expected insured loss is:

`PAA × max(conditional_damage − deductible, 0)`

Equivalently, for the matrix representation:

`max(gross_impact_matrix − PAA × deductible, 0)`

The current implementation omits the outer lower bound. The hypothesis is that this can create negative insured losses and bias event and annual risk metrics downward.

## Falsification conditions

Stop or revise the hypothesis if any of the following is established:

- CLIMADA explicitly defines negative insured impact as an intentional signed residual rather than indemnity/payout.
- The deductible is contractually allowed to create negative payout or represent a premium/offset in this API.
- Existing callers rely on negative matrix values as a documented signal.
- The issue is already fixed on current upstream or an equivalent open/closed PR fully addresses the same path.

## Evidence so far

- `ImpactCalc.impact()` applies the deductible when the exposure deductible column has a positive maximum; cover is optional and can be excluded with `ignore_cover=True`.
- `insured_mat_gen()` applies deductible first and applies cover only if a cover column remains.
- The Spanish San Salvador application tutorial describes deductible as the amount of damage below the insurance layer that does not trigger a payment, supporting a zero payout floor.
- Existing tests exercise positive deductions but do not test deductible greater than loss with cover absent/ignored.
- Public API docs describe deductible as an insurance value per exposure but do not document negative insured outputs.
- Historical PR #535 concerns explicit insured-vs-uninsured API semantics, not this numeric lower-bound behavior; it is not a duplicate fix.

## RED/GREEN test plan

1. Direct helper boundary: loss below deductible, exactly equal, and above deductible; include PAA values 0, 0.1, 0.5, and 1.
2. End-to-end insured impact with cover ignored and a deductible above every event loss; assert `at_event`, `eai_exp`, and `aai_agg` are all nonnegative and zero for the chosen fixture.
3. Preserve current positive payout results for the existing insured-impact tests.
4. Run the focused upstream test module in the Research GitHub Actions environment.

## Candidate correction (not yet accepted)

Apply a zero lower bound to the post-deductible sparse matrix, preserving the existing PAA weighting and sparse representation. Do not change insurance ordering, cover semantics, input validation, or API behavior in this research candidate.

## Scope / status

Research only. No upstream Issue, PR, comment, or Staging mutation has been created. Research CI is intentionally scoped to the deductible regression tests; the full upstream matrix is not claimed.
