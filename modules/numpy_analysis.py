"""numpy_analysis module. See docs/data_contract.md for the shared table formats."""

import numpy as np


def compute_real_wage(wage: np.ndarray, cpi: np.ndarray) -> np.ndarray:
    """
    Compute real wage in 2018 pesos for a (regions x months) array.
    Formula: wage / (cpi / 100)
    """
    return wage / (cpi / 100.0)