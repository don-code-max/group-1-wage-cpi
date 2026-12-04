import numpy as np
import pytest
from modules.numpy_analysis import (
    compute_real_wage,
    compute_cycle_erosion,
    bootstrap_erosion_ci,
    estimate_group_weights,
    compute_group_attribution,
    compute_growth_index,
    permutation_test_regional_spread,
)


def test_real_wage_hand_computed():
    wage = np.array([[500.0, 500.0],
                     [400.0, 440.0]])
    cpi = np.array([[100.0, 125.0],
                    [100.0, 110.0]])
    expected = np.array([[500.0, 400.0],
                         [400.0, 400.0]])
    result = compute_real_wage(wage, cpi)
    assert np.allclose(result, expected)


def test_real_wage_matches_loop():
    wage = np.array([[537.0, 537.0, 570.0],
                     [350.0, 380.0, 380.0]])
    cpi = np.array([[100.0, 105.0, 110.0],
                    [100.0, 108.0, 112.0]])
    vec_result = compute_real_wage(wage, cpi)
    loop_result = np.zeros_like(wage)
    for r in range(wage.shape[0]):
        for m in range(wage.shape[1]):
            loop_result[r, m] = wage[r, m] / (cpi[r, m] / 100.0)
    assert np.allclose(vec_result, loop_result)


def test_cycle_erosion_hand_computed():
    real_wage = np.array([500.0, 480.0, 450.0, 550.0, 500.0])
    order_ids = np.array(["WO-1", "WO-1", "WO-1", "WO-2", "WO-2"])
    nominal = np.array([500.0, 500.0, 500.0, 550.0, 550.0])
    orders, erosion, complete = compute_cycle_erosion(real_wage, nominal, order_ids)
    assert np.array_equal(orders, np.array(["WO-1", "WO-2"]))
    assert np.allclose(erosion, np.array([-0.10, (500.0 / 550.0) - 1.0]))


def test_bootstrap_same_seed_reproducible():
    erosions = np.array([-0.10, -0.08, -0.12, -0.05])
    res1 = bootstrap_erosion_ci(erosions, n_boot=500, seed=42)
    res2 = bootstrap_erosion_ci(erosions, n_boot=500, seed=42)
    assert res1 == res2
    mean_val, low, high = res1
    assert low <= mean_val <= high


def test_attribution_shares_sum_to_one():
    true_weights = np.array([0.5, 0.3, 0.2])
    group_cpi = np.array([
        [100.0, 100.0, 100.0],
        [104.0, 102.0, 101.0],
        [108.0, 105.0, 103.0],
        [112.0, 107.0, 105.0],
    ])
    all_items = group_cpi @ true_weights
    weights = estimate_group_weights(group_cpi, all_items)
    shares = compute_group_attribution(weights, group_cpi[0], group_cpi[-1])
    assert np.allclose(weights, true_weights, atol=1e-6)
    assert np.isclose(shares.sum(), 1.0)


def test_all_equal_regions_zero_spread():
    real_wage = np.array([
        [500.0, 510.0, 525.0, 550.0],
        [500.0, 510.0, 525.0, 550.0],
        [500.0, 510.0, 525.0, 550.0],
    ])
    growth_idx = compute_growth_index(real_wage)
    assert np.allclose(growth_idx[:, 0], 100.0)
    obs_spread, p_val = permutation_test_regional_spread(real_wage, n_perm=200, seed=42)
    assert np.isclose(obs_spread, 0.0)
    assert np.isclose(p_val, 1.0)


def test_tranche_inside_one_order_is_not_counted_as_erosion():
    real_wage = np.array([500.0, 500.0, 540.0, 540.0, 540.0])
    nominal = np.array([500.0, 500.0, 540.0, 540.0, 540.0])
    ids = np.array(["WO-1"] * 5)
    _, erosion, _ = compute_cycle_erosion(real_wage, nominal, ids)
    assert len(erosion) == 2
    assert np.allclose(erosion, [0.0, 0.0])


def test_first_and_last_cycles_are_flagged_partial():
    real_wage = np.array([500.0, 480.0, 550.0, 520.0, 500.0, 600.0, 580.0])
    nominal = np.array([500.0, 500.0, 550.0, 550.0, 550.0, 600.0, 600.0])
    ids = np.array(["A", "A", "B", "B", "B", "C", "C"])
    _, _, complete = compute_cycle_erosion(real_wage, nominal, ids)
    assert list(complete) == [False, True, False]


def test_cycle_erosion_rejects_nan_and_length_mismatch():
    with pytest.raises(ValueError):
        compute_cycle_erosion(np.array([1.0, np.nan]), np.array([1.0, 1.0]), np.array(["A", "A"]))
    with pytest.raises(ValueError):
        compute_cycle_erosion(np.array([1.0, 2.0, 3.0]), np.array([1.0, 1.0]), np.array(["A", "A", "A"]))


def test_bootstrap_rejects_empty_single_and_nan():
    for bad in (np.array([]), np.array([-0.05]), np.array([-0.05, np.nan])):
        with pytest.raises(ValueError):
            bootstrap_erosion_ci(bad)


def test_bootstrap_constant_values_give_zero_width_interval():
    mean, low, high = bootstrap_erosion_ci(np.array([-0.05, -0.05, -0.05]))
    assert mean == pytest.approx(-0.05) and low == pytest.approx(-0.05) and high == pytest.approx(-0.05)


def test_bootstrap_different_seeds_differ_but_stay_in_range():
    e = np.array([-0.10, -0.08, -0.12, -0.05, -0.02])
    a, b = bootstrap_erosion_ci(e, seed=1), bootstrap_erosion_ci(e, seed=2)
    assert a != b
    assert e.min() <= a[1] <= a[2] <= e.max()


def test_weights_reject_nan_and_wrong_shape():
    with pytest.raises(ValueError):
        estimate_group_weights(np.array([[1.0, np.nan], [2.0, 3.0]]), np.array([1.0, 2.0]))
    with pytest.raises(ValueError):
        estimate_group_weights(np.ones((3, 2)), np.ones(5))


def test_attribution_zero_total_change_returns_zeros():
    w = np.array([0.5, 0.5])
    flat = np.array([100.0, 100.0])
    assert np.array_equal(compute_group_attribution(w, flat, flat), np.zeros(2))


def test_permutation_rejects_for_steady_divergence():
    t = np.arange(60)
    real_wage = np.array([100 * 1.01 ** t, 100 * 0.99 ** t, np.full(60, 100.0), 100 * 1.005 ** t])
    spread, p = permutation_test_regional_spread(real_wage, n_perm=300, seed=42)
    assert spread > 0.1 and p < 0.05


def test_permutation_p_value_is_never_zero():
    t = np.arange(60)
    real_wage = np.array([100 * 1.01 ** t, 100 * 0.99 ** t, np.full(60, 100.0), 100 * 1.005 ** t])
    _, p = permutation_test_regional_spread(real_wage, n_perm=300, seed=42)
    assert p >= 1 / 301


def test_permutation_rejects_nan_and_too_few_regions():
    with pytest.raises(ValueError):
        permutation_test_regional_spread(np.array([[1.0, np.nan], [1.0, 2.0]]))
    with pytest.raises(ValueError):
        permutation_test_regional_spread(np.array([[1.0, 2.0, 3.0]]))