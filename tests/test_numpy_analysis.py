import numpy as np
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
    # Fake 2 regions x 2 months arrays
    wage = np.array([[500.0, 500.0],
                     [400.0, 440.0]])
    cpi = np.array([[100.0, 125.0],
                    [100.0, 110.0]])

    # Hand-computed: 500/1.0=500, 500/1.25=400, 400/1.0=400, 440/1.1=400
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

    # Plain loop version for verification
    loop_result = np.zeros_like(wage)
    for r in range(wage.shape[0]):
        for m in range(wage.shape[1]):
            loop_result[r, m] = wage[r, m] / (cpi[r, m] / 100.0)

    assert np.allclose(vec_result, loop_result)


def test_cycle_erosion_hand_computed():
    # Cycle WO-1 (months 0-2): starts at 500, ends at 450 -> (450/500) - 1 = -0.10
    # Cycle WO-2 (months 3-4): starts at 550, ends at 500 -> (500/550) - 1 = -0.090909...
    real_wage = np.array([500.0, 480.0, 450.0, 550.0, 500.0])
    order_ids = np.array(["WO-1", "WO-1", "WO-1", "WO-2", "WO-2"])

    orders, erosion = compute_cycle_erosion(real_wage, order_ids)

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
    # Fake 4 months x 3 commodity groups with known true weights [0.5, 0.3, 0.2]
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
    # 3 regions with identical real-wage timelines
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