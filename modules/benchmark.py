"""Benchmark vectorised real-wage computation against a plain Python loop.

How to run:
    python -m modules.benchmark

Outputs:
    outputs/benchmark.csv
"""
import platform
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

OUT_PATH = Path("outputs/benchmark.csv")


def compute_real_wage_vectorized(nominal: np.ndarray, cpi: np.ndarray) -> np.ndarray:
    nominal_arr = np.asarray(nominal, dtype=np.float64)
    cpi_arr = np.asarray(cpi, dtype=np.float64)
    if nominal_arr.shape != cpi_arr.shape:
        raise ValueError(f"Shape mismatch: {nominal_arr.shape} vs {cpi_arr.shape}")
    if nominal_arr.size == 0:
        raise ValueError("Input arrays must not be empty.")
    if np.any(cpi_arr <= 0):
        raise ValueError("CPI values must be strictly positive.")
    return nominal_arr / (cpi_arr / 100.0)


def compute_real_wage_loop(nominal: np.ndarray, cpi: np.ndarray) -> np.ndarray:
    nominal_arr = np.asarray(nominal, dtype=np.float64)
    cpi_arr = np.asarray(cpi, dtype=np.float64)
    if nominal_arr.shape != cpi_arr.shape:
        raise ValueError(f"Shape mismatch: {nominal_arr.shape} vs {cpi_arr.shape}")
    if nominal_arr.size == 0:
        raise ValueError("Input arrays must not be empty.")
    if np.any(cpi_arr <= 0):
        raise ValueError("CPI values must be strictly positive.")

    rows, cols = nominal_arr.shape
    nom_list = nominal_arr.tolist()
    cpi_list = cpi_arr.tolist()
    out = []
    for r in range(rows):
        row_out = []
        for c in range(cols):
            row_out.append(nom_list[r][c] / (cpi_list[r][c] / 100.0))
        out.append(row_out)
    return np.asarray(out, dtype=np.float64)


def _time_function(fn, nominal: np.ndarray, cpi: np.ndarray, repeats: int) -> float:
    elapsed_ms = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn(nominal, cpi)
        elapsed_ms.append((time.perf_counter() - start) * 1000.0)
    return statistics.median(elapsed_ms)


def run_benchmark(
    cases: tuple[tuple[str, int, int], ...] = (
        ("real_shape (17x104)", 17, 104),
        ("synthetic_scaled (1000x1000)", 1000, 1000),
    ),
    repeats: int = 7,
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    machine = f"{platform.system()} {platform.release()} ({platform.machine()})"
    py_version = sys.version.split()[0]
    records = []

    for label, n_regions, n_months in cases:
        nominal = rng.uniform(350.0, 650.0, size=(n_regions, n_months))
        cpi = rng.uniform(100.0, 130.0, size=(n_regions, n_months))

        vec_out = compute_real_wage_vectorized(nominal, cpi)
        loop_out = compute_real_wage_loop(nominal, cpi)
        if not np.allclose(vec_out, loop_out, rtol=1e-12, atol=1e-12):
            raise AssertionError(f"Output mismatch on case {label}")

        loop_ms = _time_function(compute_real_wage_loop, nominal, cpi, repeats)
        vec_ms = _time_function(compute_real_wage_vectorized, nominal, cpi, repeats)
        speedup = loop_ms / vec_ms if vec_ms > 0 else float("inf")

        records.append(
            {
                "case": label,
                "regions": n_regions,
                "months": n_months,
                "total_cells": n_regions * n_months,
                "repeats": repeats,
                "loop_median_ms": round(loop_ms, 4),
                "vectorized_median_ms": round(vec_ms, 4),
                "speedup_x": round(speedup, 2),
                "outputs_match": True,
                "python_version": py_version,
                "machine": machine,
            }
        )

    return pd.DataFrame(records)


def main() -> None:
    df = run_benchmark()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False)
    print(df.to_string(index=False))
    print(f"\nSaved benchmark table to {OUT_PATH}")


if __name__ == "__main__":
    main()
