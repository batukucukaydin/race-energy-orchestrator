from __future__ import annotations

import pandas as pd

from .config import EnergyConfig
from .physics import physics_time_delta_s


def compute_metrics(trace: pd.DataFrame, config: EnergyConfig) -> dict[str, float | str]:
    base_lap_time = float(trace["time_s"].iloc[-1] - trace["time_s"].iloc[0])
    deploy_gain_s = float(
        (
            trace["deploy_kw"]
            * trace["dt_s"]
            / 1000.0
            * trace.apply(lambda row: _gain_factor(row, config), axis=1)
        ).sum()
    )
    regen_loss_s = float((trace["regen_kw"] * trace["dt_s"] / 1000.0 * config.regen_time_loss_s_per_mj).sum())
    clipping_duration_s = float(trace.loc[trace["clipping"], "dt_s"].sum())
    thermal_limited_duration_s = float(trace.loc[trace["thermal_limited"], "dt_s"].sum())
    speed_limited_duration_s = _limited_duration(trace, "speed_limited")
    regen_limited_duration_s = _limited_duration(trace, "regen_limited")
    clipping_loss_s = float(
        (
            trace["speed_loss_kmh"]
            / trace["speed_kmh"].clip(lower=1.0)
            * trace["dt_s"]
        ).sum()
    )
    thermal_loss_s = thermal_limited_duration_s * config.thermal_time_loss_s_per_s
    total_deploy_mj = float((trace["deploy_kw"] * trace["dt_s"] / 1000.0).sum())
    total_regen_mj = float((trace["regen_kw"] * trace["dt_s"] / 1000.0).sum())
    total_time_s = max(float(trace["dt_s"].sum()), 1e-6)
    deploy_intensity_pct = min(
        100.0,
        total_deploy_mj / (config.mgu_k_deploy_limit_kw * total_time_s / 1000.0) * 100.0,
    )
    clipping_control_score = max(0.0, 100.0 - clipping_duration_s * 2.5 - thermal_limited_duration_s * 1.2)

    lap_time_proxy_s = base_lap_time - deploy_gain_s + regen_loss_s + clipping_loss_s + thermal_loss_s
    physics_delta_s = physics_time_delta_s(trace, config)
    physics_gain_s = -float(physics_delta_s.sum())
    if "requested_deploy_kw" in trace.columns:
        requested_physics_delta_s = physics_time_delta_s(
            trace,
            config,
            deploy_column="requested_deploy_kw",
        )
        physics_requested_gain_s = -float(requested_physics_delta_s.sum())
    else:
        physics_requested_gain_s = physics_gain_s
    physics_lap_time_s = base_lap_time - physics_gain_s
    return {
        "strategy": str(trace["strategy"].iloc[0]),
        "base_lap_time_s": base_lap_time,
        "lap_time_proxy_s": lap_time_proxy_s,
        "lap_time_physics_s": physics_lap_time_s,
        "physics_gain_s": physics_gain_s,
        "physics_requested_gain_s": physics_requested_gain_s,
        "physics_constraint_loss_s": max(0.0, physics_requested_gain_s - physics_gain_s),
        "deploy_gain_s": deploy_gain_s,
        "regen_loss_s": regen_loss_s,
        "clipping_duration_s": clipping_duration_s,
        "clipping_loss_proxy_s": clipping_loss_s,
        "thermal_limited_duration_s": thermal_limited_duration_s,
        "speed_limited_duration_s": speed_limited_duration_s,
        "regen_limited_duration_s": regen_limited_duration_s,
        "max_speed_loss_kmh": float(trace["speed_loss_kmh"].max()),
        "end_soc_mj": float(trace["soc_mj"].iloc[-1]),
        "unused_energy_mj": max(0.0, float(trace["soc_mj"].iloc[-1]) - config.minimum_soc_mj),
        "max_battery_temp_c": float(trace["battery_temp_c"].max()),
        "mean_clipping_risk": float(trace["clipping_risk"].mean()),
        "max_clipping_risk": float(trace["clipping_risk"].max()),
        "total_deploy_mj": total_deploy_mj,
        "total_regen_mj": total_regen_mj,
        "deploy_intensity_pct": deploy_intensity_pct,
        "energy_turnover_mj": total_deploy_mj + total_regen_mj,
        "clipping_control_score": clipping_control_score,
    }


def metrics_frame(traces: list[pd.DataFrame], config: EnergyConfig) -> pd.DataFrame:
    return pd.DataFrame([compute_metrics(trace, config) for trace in traces])


def _limited_duration(trace: pd.DataFrame, column: str) -> float:
    if column not in trace.columns:
        return 0.0
    return float(trace.loc[trace[column].astype(bool), "dt_s"].sum())


def _gain_factor(row: pd.Series, config: EnergyConfig) -> float:
    if row["aero_mode"] == "X_MODE":
        return config.deploy_time_gain_s_per_mj_straight * float(row["energy_value"])
    if row["segment_type"] == "acceleration":
        return config.deploy_time_gain_s_per_mj_accel
    if row["segment_type"] in {"slow_corner", "fast_corner"}:
        return config.deploy_time_gain_s_per_mj_corner
    return 0.0
