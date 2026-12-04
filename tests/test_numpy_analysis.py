import numpy as np
import pytest
from modules.numpy_analysis import (
    compute_real_wage,
    compute_cycle_erosion,
    aggregate_cycles_by_order,
    bootstrap_erosion_ci,
    estimate_group_weights,
    compute_group_attribution,
    compute_growth_index,
    block_bootstrap_growth,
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


def test_aggregate_compounds_segments_of_one_order():
    orders = np.array(["WO-1", "WO-1", "WO-2"])
    erosion = np.array([-0.10, -0.05, -0.08])
    complete = np.array([True, True, True])

    agg_orders, agg_erosion, agg_complete = aggregate_cycles_by_order(orders, erosion, complete)
    assert np.array_equal(agg_orders, np.array(["WO-1", "WO-2"]))
    assert np.allclose(agg_erosion, np.array([0.90 * 0.95 - 1.0, -0.08]))
    assert list(agg_complete) == [True, True]


def test_aggregate_order_is_partial_if_any_segment_is_partial():
    orders = np.array(["A", "B", "B", "C"])
    erosion = np.array([-0.05, -0.04, -0.03, -0.02])
    complete = np.array([False, True, False, False])

    agg_orders, _, agg_complete = aggregate_cycles_by_order(orders, erosion, complete)
    assert np.array_equal(agg_orders, np.array(["A", "B", "C"]))
    assert list(agg_complete) == [False, False, False]


def test_aggregate_rejects_bad_input():
    with pytest.raises(ValueError):
        aggregate_cycles_by_order(np.array([]), np.array([]), np.array([]))
    with pytest.raises(ValueError):
        aggregate_cycles_by_order(np.array(["A"]), np.array([-1.0]), np.array([True]))
    with pytest.raises(ValueError):
        aggregate_cycles_by_order(np.array(["A", "B"]), np.array([-0.05]), np.array([True, True]))


def test_aggregate_after_cycle_erosion_on_tranche_order():
    # Prices +2% in segment 1, then +1% in segment 2, with a mid-order nominal raise
    nominal = np.array([500.0, 500.0, 550.0, 550.0])
    cpi = np.array([100.0, 102.0, 102.0, 102.0 * 1.01])
    real_wage = compute_real_wage(nominal, cpi)
    ids = np.array(["WO-1"] * 4)

    seg_orders, seg_erosion, seg_complete = compute_cycle_erosion(real_wage, nominal, ids)
    assert len(seg_erosion) == 2

    agg_orders, agg_erosion, _ = aggregate_cycles_by_order(seg_orders, seg_erosion, seg_complete)
    assert np.array_equal(agg_orders, np.array(["WO-1"]))
    expected = (1.0 / 1.02) * (1.0 / 1.01) - 1.0
    assert np.allclose(agg_erosion, np.array([expected]))


def test_block_bootstrap_recovers_known_growth_and_repeats():
    t = np.arange(36)
    rates = np.array([1.01, 0.99, 1.00, 1.005])
    real_wage = 100.0 * (rates[:, None] ** t[None, :])

    res1 = block_bootstrap_growth(real_wage, block=12, n_boot=500, seed=42)
    res2 = block_bootstrap_growth(real_wage, block=12, n_boot=500, seed=42)

    expected_growth = np.log(rates) * 12.0
    assert np.allclose(res1["growth"], expected_growth)
    assert np.all(res1["ci_low"] <= res1["growth"])
    assert np.all(res1["growth"] <= res1["ci_high"])
    for key in res1:
        assert np.array_equal(res1[key], res2[key])


def test_block_bootstrap_flags_clear_gaps_not_identical_regions():
    t = np.arange(36)
    rates = np.array([1.01, 0.99, 1.00, 1.005])
    real_wage = 100.0 * (rates[:, None] ** t[None, :])

    res = block_bootstrap_growth(real_wage, block=12, n_boot=500, seed=42)
    # +1% region is strictly above median (gap_low > 0), -1% is strictly below (gap_high < 0)
    assert res["gap_low"][0] > 0.0
    assert res["gap_high"][1] < 0.0

    # Three identical regions give zero-width gaps at 0
    same = np.tile(100.0 * (1.005 ** t), (3, 1))
    res_same = block_bootstrap_growth(same, block=12, n_boot=500, seed=42)
    assert np.allclose(res_same["gap_low"], 0.0)
    assert np.allclose(res_same["gap_high"], 0.0)


def test_block_bootstrap_rejects_bad_input():
    valid = np.full((2, 24), 500.0)
    with pytest.raises(ValueError):
        block_bootstrap_growth(np.full((1, 24), 500.0))
    with pytest.raises(ValueError):
        bad_nan = valid.copy()
        bad_nan[0, 3] = np.nan
        block_bootstrap_growth(bad_nan)
    with pytest.raises(ValueError):
        bad_neg = valid.copy()
        bad_neg[0, 3] = -10.0
        block_bootstrap_growth(bad_neg)
    with pytest.raises(ValueError):
        block_bootstrap_growth(np.full((2, 6), 500.0), block=12)
    with pytest.raises(ValueError):
        block_bootstrap_growth(valid, block=0)