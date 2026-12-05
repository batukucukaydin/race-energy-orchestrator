from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from .config import EnergyConfig
from .metrics import _gain_factor
from .model import _deploy_speed_cap
from .strategy import _regen_request


def solve_oracle(
    frame: pd.DataFrame,
    config: EnergyConfig,
) -> tuple[np.ndarray, np.ndarray]:
    """Perfect-foresight upper bound on the current proxy objective.

    This linear program optimizes deployment and regeneration jointly over the
    whole lap. It ignores thermal derating, so the result is an optimistic
    benchmark, not a deployable controller.
    """

    trace = frame.reset_index(drop=True)
    count = len(trace)
    if count == 0:
        raise ValueError("Oracle requires a non-empty lap.")

    dt = np.maximum(trace["dt_s"].to_numpy(dtype=float), 0.02)
    deploy_cap = np.array(
        [
            min(
                config.mgu_k_deploy_limit_kw,
                _deploy_speed_cap(float(speed), config),
            )
            for speed in trace["speed_kmh"]
        ],
        dtype=float,
    )
    regen_cap = np.array(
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

    deploy_coeff = dt / 1000.0 / max(config.deploy_efficiency, 1e-9)
    regen_coeff = dt / 1000.0 * config.regen_efficiency
    regen_loss_coeff = dt / 1000.0 * config.regen_time_loss_s_per_mj

    # Variables: [deploy_0..deploy_n-1, regen_0..regen_n-1]
    objective = np.concatenate(
        [
            -gain * dt / 1000.0,
            regen_loss_coeff,
        ]
    )
    constraints: list[np.ndarray] = []
    limits: list[float] = []
    initial_soc = min(config.initial_soc_mj, config.usable_energy_mj)
    finish_reserve = max(config.minimum_soc_mj, config.target_finish_soc_mj)

    for index in range(1, count + 1):
        lower = np.zeros(2 * count)
        upper = np.zeros(2 * count)
        lower[:index] = deploy_coeff[:index]
        lower[count : count + index] = -regen_coeff[:index]
        upper[:index] = -deploy_coeff[:index]
        upper[count : count + index] = regen_coeff[:index]
        constraints.append(lower)
        limits.append(initial_soc - (finish_reserve if index == count else config.minimum_soc_mj))
        constraints.append(upper)
        limits.append(config.usable_energy_mj - initial_soc)

    regen_budget = np.zeros(2 * count)
    regen_budget[count:] = dt / 1000.0
    constraints.append(regen_budget)
    limits.append(config.max_regen_energy_mj_per_lap)

    bounds = [(0.0, float(cap)) for cap in deploy_cap] + [
        (0.0, float(cap)) for cap in regen_cap
    ]
    result = linprog(
        objective,
        A_ub=np.vstack(constraints),
        b_ub=np.asarray(limits, dtype=float),
        bounds=bounds,
        method="highs",
    )
    if not result.success:
        raise ValueError(f"Oracle optimization failed: {result.message}")

    deploy = np.clip(result.x[:count], 0.0, deploy_cap)
    regen = np.clip(result.x[count:], 0.0, regen_cap)
    return deploy, regen
