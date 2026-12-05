from __future__ import annotations

import numpy as np
import pandas as pd

from .config import EnergyConfig
from .metrics import _gain_factor
from .model import _deploy_speed_cap
from .strategy import _regen_request


def solve_oracle(
    frame: pd.DataFrame,
    config: EnergyConfig,
) -> tuple[np.ndarray, np.ndarray]:
    """Perfect-foresight resource-allocation benchmark.

    The benchmark knows the whole lap, recovers aggressively, and allocates
    deployment energy to the highest-value samples while preserving every
    prefix energy bound. It ignores thermal derating, so it is an optimistic
    upper bound rather than a deployable controller.
    """

    trace = frame.reset_index(drop=True)
    count = len(trace)
    if count == 0:
        raise ValueError("Oracle requires a non-empty lap.")

    dt = np.maximum(trace["dt_s"].to_numpy(dtype=float), 0.02)
    deploy_cap_kw = np.array(
        [
            min(
                config.mgu_k_deploy_limit_kw,
                _deploy_speed_cap(float(speed), config),
            )
            for speed in trace["speed_kmh"]
        ],
        dtype=float,
    )
    regen_request = np.array(
        [
            min(
                config.mgu_k_regen_limit_kw,
                _regen_request(row, config, aggressive=True),
            )
            for _, row in trace.iterrows()
        ],
        dtype=float,
    )
    gain = np.array([_gain_factor(row, config) for _, row in trace.iterrows()], dtype=float)

    initial_soc = min(config.initial_soc_mj, config.usable_energy_mj)
    soc = initial_soc
    regen_kw = np.zeros(count, dtype=float)
    regen_gain_mj = np.zeros(count, dtype=float)
    regen_used_mj = 0.0
    for index in range(count):
        capacity_kw = max(
            0.0,
            (config.usable_energy_mj - soc)
            / max(config.regen_efficiency, 1e-9)
            / dt[index]
            * 1000.0,
        )
        remaining_cap_kw = max(
            0.0,
            (config.max_regen_energy_mj_per_lap - regen_used_mj)
            / dt[index]
            * 1000.0,
        )
        regen = min(regen_request[index], capacity_kw, remaining_cap_kw)
        gain_mj = regen * dt[index] / 1000.0 * config.regen_efficiency
        soc = min(config.usable_energy_mj, soc + gain_mj)
        regen_kw[index] = regen
        regen_gain_mj[index] = gain_mj
        regen_used_mj += regen * dt[index] / 1000.0

    cumulative_regen_mj = np.cumsum(regen_gain_mj)
    finish_reserve_mj = max(config.minimum_soc_mj, config.target_finish_soc_mj)
    budget = (initial_soc + cumulative_regen_mj - config.minimum_soc_mj) * config.deploy_efficiency
    budget[-1] = (
        initial_soc
        + cumulative_regen_mj[-1]
        - finish_reserve_mj
    ) * config.deploy_efficiency
    budget = np.maximum(budget, 0.0)

    deploy_capacity_mj = deploy_cap_kw * dt / 1000.0
    deploy_energy_mj = np.zeros(count, dtype=float)
    remaining_budget = budget.copy()

    # Allocate electrical deployment energy to the highest-value samples.
    # A deployment at sample i consumes budget from every prefix k >= i.
    for index in np.argsort(-gain, kind="stable"):
        if gain[index] <= 0.0:
            break
        available = min(deploy_capacity_mj[index], float(np.min(remaining_budget[index:])))
        if available <= 1e-12:
            continue
        deploy_energy_mj[index] = available
        remaining_budget[index:] -= available

    deploy_kw = np.divide(
        deploy_energy_mj * 1000.0,
        dt,
        out=np.zeros_like(deploy_energy_mj),
        where=dt > 0.0,
    )
    return deploy_kw, regen_kw
