from __future__ import annotations

from dataclasses import dataclass


SUPPORTED_YEAR = 2026

# The 2026 calendar and session availability live in calendar.py. They are
# generated from the FastF1 event schedule and stored in
# data/2026_calendar.json so the API can run offline and resolve events
# without relying on FastF1's fuzzy name matching.


@dataclass(frozen=True)
class EnergyConfig:
    """All public assumptions for the 2026-style ERS simulation."""

    # FIA 2026 Technical Regulations Section C Issue 18 is used as the basis
    # for the MGU-K deploy cap in this public-data prototype.
    mgu_k_deploy_limit_kw: float = 350.0
    mgu_k_regen_limit_kw: float = 350.0
    operator_deploy_threshold_kw: float = 200.0

    usable_energy_mj: float = 4.0
    initial_soc_mj: float = 3.15
    minimum_soc_mj: float = 0.18
    target_finish_soc_mj: float = 0.45

    deploy_efficiency: float = 0.96
    regen_efficiency: float = 0.72

    ambient_temp_c: float = 28.0
    initial_battery_temp_c: float = 43.0
    battery_soft_limit_c: float = 58.0
    battery_hard_limit_c: float = 68.0
    # Lumped battery thermal model. Heat is a fraction of electrical power;
    # cooling is proportional to the pack-to-ambient temperature difference.
    battery_heat_capacity_kj_per_c: float = 45.0
    battery_cooling_kw_per_c: float = 0.30
    deploy_heat_fraction: float = 0.025
    regen_heat_fraction: float = 0.030

    # 2026 deployment taper and per-lap recovery cap. These are simplified
    # regulation envelopes, not a full homologation model.
    deploy_taper_start_kmh: float = 290.0
    deploy_taper_end_kmh: float = 355.0
    max_regen_energy_mj_per_lap: float = 8.5

    horizon_s: float = 30.0
    long_straight_threshold_m: float = 520.0
    high_value_straight_threshold_m: float = 850.0

    clipping_threshold_kw: float = 18.0
    risk_width_mj: float = 0.38

    deploy_time_gain_s_per_mj_straight: float = 0.080
    deploy_time_gain_s_per_mj_accel: float = 0.068
    deploy_time_gain_s_per_mj_corner: float = 0.030
    regen_time_loss_s_per_mj: float = 0.018
    thermal_time_loss_s_per_s: float = 0.002

    # Point-mass parameters for the physics-informed lap-time delta.
    vehicle_mass_kg: float = 768.0
    air_density_kg_m3: float = 1.225
    drag_area_m2: float = 1.00
    rolling_resistance: float = 0.015
    traction_coefficient: float = 1.60
    gravity_m_s2: float = 9.81

    reference_links: tuple[str, str] = (
        "https://www.fia.com/regulation/category/110",
        "https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_c_technical_-_iss_18_-_2026-05-07.pdf",
    )


REQUIRED_INPUT_COLUMNS = [
    "distance_m",
    "time_s",
    "speed_kmh",
    "throttle",
    "brake",
    "gear",
]

MODEL_COLUMNS = [
    "segment_type",
    "aero_mode",
    "deploy_kw",
    "regen_kw",
    "soc_mj",
    "battery_temp_c",
    "clipping_risk",
    "driver_command",
    "speed_limited",
    "regen_limited",
]
