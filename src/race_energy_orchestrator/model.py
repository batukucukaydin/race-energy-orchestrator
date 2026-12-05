from __future__ import annotations

import numpy as np
import pandas as pd

from .config import EnergyConfig
from .strategy import (
    StrategyState,
    driver_command,
    fixed_map_guarded_request,
    fixed_map_request,
    predict_clipping_risk,
    predictive_mpc_request,
)

SUPPORTED_STRATEGIES = (
    "fixed_map",
    "fixed_map_fair",
    "fixed_map_guarded",
    "predictive_mpc",
)


def simulate_strategy(
    frame: pd.DataFrame,
    config: EnergyConfig,
    strategy: str,
    *,
    requests: tuple[np.ndarray, np.ndarray] | None = None,
) -> pd.DataFrame:
    if strategy == "oracle":
        if requests is None:
            raise ValueError("The oracle strategy requires precomputed requests.")
    elif strategy not in SUPPORTED_STRATEGIES:
        raise ValueError(f"Unknown strategy {strategy!r}.")

    trace = frame.copy().reset_index(drop=True)
    soc = min(config.initial_soc_mj, config.usable_energy_mj)
    temp_c = config.initial_battery_temp_c
    regen_energy_mj = 0.0

    rows: list[dict[str, float | bool]] = []
    for idx, row in trace.iterrows():
        state = StrategyState(soc_mj=soc, battery_temp_c=temp_c)
        if strategy == "oracle":
            assert requests is not None
            requested_deploy_kw = float(requests[0][idx])
            requested_regen_kw = float(requests[1][idx])
        elif strategy == "fixed_map":
            requested_deploy_kw, requested_regen_kw = fixed_map_request(
                row,
                state,
                config,
                aggressive_regen=False,
            )
        elif strategy == "fixed_map_fair":
            requested_deploy_kw, requested_regen_kw = fixed_map_request(
                row,
                state,
                config,
                aggressive_regen=True,
            )
        elif strategy == "fixed_map_guarded":
            requested_deploy_kw, requested_regen_kw = fixed_map_guarded_request(
                row,
                state,
                config,
            )
        else:
            requested_deploy_kw, requested_regen_kw = predictive_mpc_request(
                trace,
                idx,
                row,
                state,
                config,
            )

        dt = max(float(row["dt_s"]), 0.02)
        thermal_deploy_cap_kw, thermal_regen_cap_kw = _thermal_caps(temp_c, config)
        thermal_deploy_cap_kw = min(thermal_deploy_cap_kw, config.mgu_k_deploy_limit_kw)
        thermal_regen_cap_kw = min(thermal_regen_cap_kw, config.mgu_k_regen_limit_kw)
        speed_deploy_cap_kw = min(
            config.mgu_k_deploy_limit_kw,
            _deploy_speed_cap(float(row["speed_kmh"]), config),
        )

        requested_deploy_kw = min(float(requested_deploy_kw), config.mgu_k_deploy_limit_kw)
        requested_regen_kw = min(float(requested_regen_kw), config.mgu_k_regen_limit_kw)

        available_energy_kw = max(0.0, (soc - config.minimum_soc_mj) * config.deploy_efficiency / dt * 1000.0)
        actual_deploy_kw = min(requested_deploy_kw, thermal_deploy_cap_kw, speed_deploy_cap_kw, available_energy_kw)

        capacity_kw = max(0.0, (config.usable_energy_mj - soc) / max(config.regen_efficiency, 1e-6) / dt * 1000.0)
        remaining_regen_mj = max(0.0, config.max_regen_energy_mj_per_lap - regen_energy_mj)
        regen_energy_cap_kw = remaining_regen_mj / dt * 1000.0
        actual_regen_kw = min(requested_regen_kw, thermal_regen_cap_kw, capacity_kw, regen_energy_cap_kw)

        soc = soc - actual_deploy_kw * dt / 1000.0 / config.deploy_efficiency
        soc = soc + actual_regen_kw * dt / 1000.0 * config.regen_efficiency
        soc = float(np.clip(soc, config.minimum_soc_mj, config.usable_energy_mj))
        regen_energy_mj += actual_regen_kw * dt / 1000.0

        temp_c = _update_battery_temp(temp_c, actual_deploy_kw, actual_regen_kw, dt, config)
        thermal_limited = requested_deploy_kw > thermal_deploy_cap_kw + config.clipping_threshold_kw
        speed_limited = (
            requested_deploy_kw > speed_deploy_cap_kw + 1e-9
            and speed_deploy_cap_kw <= min(thermal_deploy_cap_kw, available_energy_kw) + 1e-9
        )
        clipping = (
            requested_deploy_kw - actual_deploy_kw > config.clipping_threshold_kw
            and not thermal_limited
            and not speed_limited
        )
        regen_limited = (
            regen_energy_cap_kw + 1e-9
            < min(requested_regen_kw, thermal_regen_cap_kw, capacity_kw)
        )

        rows.append(
            {
                "requested_deploy_kw": requested_deploy_kw,
                "requested_regen_kw": requested_regen_kw,
                "deploy_kw": actual_deploy_kw,
                "regen_kw": actual_regen_kw,
                "soc_mj": soc,
                "battery_temp_c": temp_c,
                "clipping": bool(clipping),
                "thermal_limited": bool(thermal_limited),
                "speed_limited": bool(speed_limited),
                "regen_limited": bool(regen_limited),
            }
        )

    sim = pd.concat([trace, pd.DataFrame(rows)], axis=1)
    sim["strategy"] = strategy
    sim["clipping_risk"] = [
        predict_clipping_risk(sim, idx, float(sim.at[idx, "soc_mj"]), config) for idx in range(len(sim))
    ]
    sim["driver_command"] = sim.apply(lambda row: driver_command(row, config), axis=1)
    sim["speed_loss_kmh"] = np.where(
        sim["clipping"],
        (sim["requested_deploy_kw"] - sim["deploy_kw"]).clip(lower=0.0) / config.mgu_k_deploy_limit_kw * 12.0,
        0.0,
    )
    return sim


def _thermal_caps(temp_c: float, config: EnergyConfig) -> tuple[float, float]:
    if temp_c <= config.battery_soft_limit_c:
        return config.mgu_k_deploy_limit_kw, config.mgu_k_regen_limit_kw
    if temp_c >= config.battery_hard_limit_c:
        return config.mgu_k_deploy_limit_kw * 0.35, config.mgu_k_regen_limit_kw * 0.45

    span = config.battery_hard_limit_c - config.battery_soft_limit_c
    fraction = (temp_c - config.battery_soft_limit_c) / span
    deploy = config.mgu_k_deploy_limit_kw * (1.0 - 0.65 * fraction)
    regen = config.mgu_k_regen_limit_kw * (1.0 - 0.55 * fraction)
    return max(0.0, deploy), max(0.0, regen)


def _deploy_speed_cap(speed_kmh: float, config: EnergyConfig) -> float:
    """Regulation-style deployment taper: full power below the start speed,
    zero at the end speed, linear in between."""

    if speed_kmh <= config.deploy_taper_start_kmh:
        return config.mgu_k_deploy_limit_kw
    if speed_kmh >= config.deploy_taper_end_kmh:
        return 0.0
    span = config.deploy_taper_end_kmh - config.deploy_taper_start_kmh
    fraction = (speed_kmh - config.deploy_taper_start_kmh) / max(span, 1e-9)
    return float(config.mgu_k_deploy_limit_kw * max(0.0, 1.0 - fraction))


def _update_battery_temp(
    temp_c: float,
    deploy_kw: float,
    regen_kw: float,
    dt_s: float,
    config: EnergyConfig,
) -> float:
    heat_kw = (
        deploy_kw * config.deploy_heat_fraction
        + regen_kw * config.regen_heat_fraction
    )
    cooling_kw = (
        max(0.0, temp_c - config.ambient_temp_c)
        * config.battery_cooling_kw_per_c
    )
    delta_c = (heat_kw - cooling_kw) * dt_s / max(config.battery_heat_capacity_kj_per_c, 1e-9)
    return float(temp_c + delta_c)
