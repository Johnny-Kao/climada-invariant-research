"""Research-only independent deductible oracle."""
import numpy as np
from scipy import sparse
from types import SimpleNamespace
from climada.engine import ImpactCalc
from climada.engine.test.test_impact_calc import ENT, HAZ


def test_boundary_oracle():
    # Integer-valued losses and binary-exact PAA avoid rounding ambiguity.
    gross = np.array([[0., 0., 1., 2., 3.], [4., 1., 0., 2., 0.]])
    paa = np.array([[0., 1., .5, 1., 1.], [1., .5, 1., 0., 1.]])
    deductible = np.array([0., 2., 2., 2., 2.])
    hazard = SimpleNamespace(get_paa=lambda *args: sparse.csr_matrix(paa))
    expected = np.array([[0., 0., 0., 0., 1.], [4., 0., 0., 2., 0.]])
    result = ImpactCalc.apply_deductible_to_mat(
        sparse.csr_matrix(gross), deductible, hazard, np.arange(5), None
    )
    np.testing.assert_array_equal(result.toarray(), expected)
    assert sparse.isspmatrix_csr(result)
    assert result.nnz == np.count_nonzero(expected)
    assert result.nnz <= np.count_nonzero(gross)
    cover = np.array([3., 0., 1., 1., .5])
    bounded = ImpactCalc.apply_cover_to_mat(result.copy(), cover)
    np.testing.assert_array_equal(bounded.toarray(), [[0,0,0,0,.5],[3,0,0,1,0]])


def test_fixture_oracle():
    exp = ENT.exposures.copy()
    exp.gdf["cover"] /= 1e3
    exp.gdf["deductible"] += 1e5
    calc = ImpactCalc(exp, ENT.impact_funcs, HAZ)
    gross = calc.impact(ignore_cover=True, ignore_deductible=True, save_mat=True)
    raw = gross.imp_mat.toarray()
    paa = np.zeros_like(raw)
    impf_col = exp.get_impf_column(HAZ.haz_type)
    gdf = exp.gdf
    for fun_id in gdf[impf_col].unique():
        idx = np.flatnonzero(
            (gdf[impf_col].to_numpy() == fun_id)
            & (gdf[HAZ.centr_exp_col].to_numpy() >= 0)
            & np.isfinite(gdf["value"].to_numpy())
            & (gdf["value"].to_numpy() != 0)
        )
        if idx.size:
            fun = ENT.impact_funcs.get_func(haz_type=HAZ.haz_type, fun_id=fun_id)
            paa[:, idx] = HAZ.get_paa(gdf[HAZ.centr_exp_col].to_numpy()[idx], fun).toarray()
    # Independent scalar insurance contract; never calls the deductible helper.
    expected = np.zeros_like(raw)
    ded = gdf["deductible"].to_numpy()
    for i, j in np.ndindex(raw.shape):
        residual = raw[i, j] - paa[i, j] * ded[j]
        expected[i, j] = residual if residual > 0 else 0
    frequency = HAZ.frequency
    for ignore_cover in (True, False):
        ref = expected.copy()
        if not ignore_cover:
            ref = np.minimum(ref, gdf["cover"].to_numpy())
        for save in (True, False):
            actual = calc.impact(ignore_cover=ignore_cover, save_mat=save, assign_centroids=False)
            np.testing.assert_allclose(actual.at_event, ref.sum(axis=1), rtol=1e-12, atol=1e-5)
            np.testing.assert_allclose(actual.eai_exp, frequency @ ref, rtol=1e-12, atol=1e-5)
            np.testing.assert_allclose(actual.aai_agg, (frequency @ ref).sum(), rtol=1e-12, atol=1e-5)
            if save:
                np.testing.assert_allclose(actual.imp_mat.toarray(), ref, rtol=1e-12, atol=1e-5)
                assert actual.imp_mat.nnz <= gross.imp_mat.nnz
    print("Independent oracle:", expected[13809].sum(), (frequency @ expected).sum())
