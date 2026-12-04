import numpy as np
from modules.numpy_analysis import compute_real_wage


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