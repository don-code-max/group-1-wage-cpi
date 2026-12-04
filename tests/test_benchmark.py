import numpy as np
import pytest

from modules.benchmark import (
    compute_real_wage_loop,
    compute_real_wage_vectorized,
    run_benchmark,
)


def test_vectorized_and_loop_agree_on_small_input():
    nominal = np.array([[500.0, 520.0, 540.0], [350.0, 360.0, 370.0]])
    cpi = np.array([[100.0, 105.0, 110.0], [98.5, 101.2, 104.0]])

    vec_out = compute_real_wage_vectorized(nominal, cpi)
    loop_out = compute_real_wage_loop(nominal, cpi)

    assert np.allclose(vec_out, loop_out, rtol=1e-12, atol=1e-12)


def test_invalid_inputs_raise_value_error():
    with pytest.raises(ValueError):
        compute_real_wage_vectorized(np.array([[500.0]]), np.array([[0.0]]))
    with pytest.raises(ValueError):
        compute_real_wage_loop(np.array([[500.0, 510.0]]), np.array([[100.0]]))


def test_run_benchmark_returns_expected_rows():
    df = run_benchmark(cases=(("tiny", 4, 6),), repeats=2)
    assert len(df) == 1
    assert bool(df.loc[0, "outputs_match"]) is True
    assert df.loc[0, "speedup_x"] > 0