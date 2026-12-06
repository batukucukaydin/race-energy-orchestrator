from __future__ import annotations

import numpy as np
import pandas as pd

from .config import EnergyConfig


def physics_time_delta_s(
    trace: pd.DataFrame,
    config: EnergyConfig,
    *,
    deploy_column: str = "deploy_kw",
) -> pd.Series:
    """Estimate local lap-time change from extra deployment force.

    This is a point-mass, same-distance delta model. It uses the measured
    speed trace as the baseline, adds the available MGU-K force, caps it by
    traction, and compares the time needed to cover the same distance.

    It is deliberately local: it does not rebuild the whole lap or guarantee
    that the resulting speed profile is feasible at the next corner.
    """

    required = {"speed_kmh", "accel_kmh_s", "dt_s", "ds_m", deploy_column}
    missing = required.difference(trace.columns)
    if missing:
        raise ValueError(f"Physics model requires columns: {sorted(missing)}")

    speed = trace["speed_kmh"].to_numpy(dtype=float) / 3.6
    speed = np.maximum(speed, 1.0)
    acceleration = trace["accel_kmh_s"].fillna(0.0).to_numpy(dtype=float) / 3.6
    dt = np.maximum(trace["dt_s"].to_numpy(dtype=float), 0.02)
    ds = np.maximum(trace["ds_m"].to_numpy(dtype=float), 0.0)
    deploy_kw = np.maximum(trace[deploy_column].to_numpy(dtype=float), 0.0)

    drag_force = 0.5 * config.air_density_kg_m3 * config.drag_area_m2 * speed**2
    rolling_force = config.rolling_resistance * config.vehicle_mass_kg * config.gravity_m_s2
    baseline_force = config.vehicle_mass_kg * acceleration + drag_force + rolling_force

    deploy_force = deploy_kw * 1000.0 * config.deploy_efficiency / speed
    traction_limit = config.traction_coefficient * config.vehicle_mass_kg * config.gravity_m_s2
    available_force = np.maximum(0.0, traction_limit - np.maximum(baseline_force, 0.0))
    deploy_force = np.minimum(deploy_force, available_force)

    new_acceleration = acceleration + deploy_force / config.vehicle_mass_kg
    new_speed = np.maximum(speed + new_acceleration * dt, 0.1)
    new_dt = np.divide(
        2.0 * ds,
        speed + new_speed,
        out=dt.copy(),
        where=(speed + new_speed) > 1e-9,
    )
    delta = np.minimum(new_dt - dt, 0.0)
    delta = np.where((deploy_kw > 0.0) & (ds > 0.0), delta, 0.0)
    return pd.Series(delta, index=trace.index, name="physics_time_delta_s")
