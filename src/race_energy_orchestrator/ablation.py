from __future__ import annotations

import pandas as pd

from .config import EnergyConfig
from .metrics import metrics_frame
from .model import SUPPORTED_STRATEGIES, simulate_strategy
from .oracle import solve_oracle


def compare_strategies(frame: pd.DataFrame, config: EnergyConfig) -> pd.DataFrame:
    """Compare the legacy baseline, fair baselines, and predictive strategy.

    The ablation isolates two effects:
    - fixed_map_fair uses the same aggressive regen policy as predictive.
    - fixed_map_guarded adds only a finish-reserve guard; it has no look-ahead.
    """

    traces = [simulate_strategy(frame, config, strategy) for strategy in SUPPORTED_STRATEGIES]
    oracle_deploy, oracle_regen = solve_oracle(frame, config)
    traces.append(
        simulate_strategy(
            frame,
            config,
            "oracle",
            requests=(oracle_deploy, oracle_regen),
        )
    )
    metrics = metrics_frame(traces, config)

    baseline = metrics.loc[metrics["strategy"] == "fixed_map"]
    if not baseline.empty:
        fixed_lap = float(baseline["lap_time_proxy_s"].iloc[0])
        fixed_physics = float(baseline["lap_time_physics_s"].iloc[0])
        fixed_clip = float(baseline["clipping_duration_s"].iloc[0])
        fixed_regen = float(baseline["total_regen_mj"].iloc[0])
        metrics["lap_gain_vs_fixed_s"] = fixed_lap - metrics["lap_time_proxy_s"]
        metrics["physics_lap_gain_vs_fixed_s"] = fixed_physics - metrics["lap_time_physics_s"]
        metrics["clipping_reduction_vs_fixed_s"] = fixed_clip - metrics["clipping_duration_s"]
        metrics["regen_delta_vs_fixed_mj"] = metrics["total_regen_mj"] - fixed_regen

    return metrics
