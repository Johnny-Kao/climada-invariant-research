# V4 — Insurance Deductible Lower-Bound

**Stage:** Research

**Status:** Baseline RED reproduced; minimal correction GREEN on the complete affected test module and upstream pre-commit hooks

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

**Modeling boundary:** this correction enforces non-negative indemnity within CLIMADA's existing MDD/PAA mean-damage approximation. It does not add a conditional damage-severity distribution, so it does not claim to compute `E[max(L − D, 0)]` for an arbitrary stochastic loss distribution.

## RED evidence

- Baseline Research run on current upstream `develop`: [Actions run 47577843319](https://github.com/Johnny-Kao/climada-invariant-research/actions/runs/47577843319).
- Exact test HEAD: `c9f29edba48d0a4d8e735f3a685bc858e8291cd0`.
- Environment creation and dependency installation: PASS.
- Focused test result: **2 failed, 2 passed, 36 deselected**.
- Direct helper regression reproduced negative cells of `-0.5` and `-0.25`.
- End-to-end `ImpactCalc.impact(ignore_cover=True)` produced negative `at_event` in **1,622 of 14,450 events**; observed values included approximately `-8.72e18` and `-5.87e19` for the initial test deductible of `1e20`.
- This is a deterministic regression in the CLIMADA test fixture, not a measured field incidence or real-world loss estimate.
- Upstream `main` and `develop` differ elsewhere, but the target `impact_calc.py` and `test_impact_calc.py` files were identical at the checked heads. The candidate branch is based directly on `develop`.

## Correction

After subtracting the PAA-weighted deductible, clamp the sparse matrix data to a zero lower bound and eliminate zeros. Preserve existing PAA weighting, cover ordering, sparse representation, and public API. No input validation or unrelated insurance behavior is changed.

## GREEN evidence

- Exact-head Research run: [Actions #47579024216](https://github.com/Johnny-Kao/climada-invariant-research/actions/runs/47579024216), HEAD `069a03d858ccaf2c66517a5268c2ba25c8d17947`.
- Complete `climada/engine/test/test_impact_calc.py`: **40 passed**, 20 warnings, 1 subtest passed.
- Upstream pre-commit hooks: **4/4 PASS** — end-of-file, trailing whitespace, isort, and Black/Jupyter.
- The new deductible-only end-to-end test covers both `save_mat=True` and streaming `save_mat=False`; both produce zero `at_event`, `eai_exp`, and `aai_agg` when each exposure's deductible exceeds its total value, and the two execution paths match.
- Direct helper boundary test covers below-deductible, exact-boundary, and above-deductible cells with PAA values 0, 0.1, 0.5, and 1.
- Existing positive insured-impact tests with cover continue to pass.
- The existing deductible-only `test_calc_insured_impact_no_cover` had expected values that incorporated negative exposure payouts. Correcting those expectations changes event 13809 from 147,188,636 to 147,205,186 (about +16,550), and `aai_agg` from 6,511,839,456 to 6,511,845,498 (about +6,042); selected `eai_exp` values also increase. This is the expected removal of negative indemnity offsets, not a change to gross hazard impact.

## Contract evidence and duplicate scan

- `ImpactCalc.impact()` activates deductible processing when the exposure deductible column has a positive maximum; cover is optional and can be excluded with `ignore_cover=True`.
- `insured_mat_gen()` applies deductible first and applies cover only if a cover column remains.
- `Exposures` documentation lists `deductible` and `cover` as separate optional columns.
- The San Salvador application tutorial describes deductible as the amount of damage below the insurance layer that does not trigger a payment.
- The older portfolio-level `Impact.calc_risk_transfer()` explicitly floors indemnity at zero with `np.maximum(..., 0)`, consistent with the lower-bound interpretation.
- Scoped open/closed Issue and PR searches found no duplicate fix. Historical PR #535 concerns insured-vs-uninsured API semantics, not this numeric lower-bound behavior.

## Remaining validation / promotion gate

- Research validation is complete for the affected test module and pre-commit hooks.
- Pylint and the full upstream CI matrix have not yet been run on a Staging branch.
- Do not create an upstream Issue, PR, comment, or Staging branch without the separate promotion decision.

## Scope / status

Research only. No upstream Issue, PR, comment, or Staging mutation has been created. The Research repository is independent of the upstream and not a GitHub Fork.
