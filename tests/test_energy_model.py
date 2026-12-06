from __future__ import annotations

import time
from datetime import datetime, timezone

import pandas as pd
import pytest

from race_energy_orchestrator.ablation import compare_strategies
from race_energy_orchestrator.cli import main
from race_energy_orchestrator.config import EnergyConfig
from race_energy_orchestrator.data import generate_synthetic_lap
from race_energy_orchestrator.data import FastF1DataUnavailable, FastF1Timeout
from race_energy_orchestrator.metrics import compute_metrics, metrics_frame
from race_energy_orchestrator.live import build_live_decision_feed
from race_energy_orchestrator.model import (
    _deploy_speed_cap,
    _update_battery_temp,
    simulate_strategy,
)
from race_energy_orchestrator.physics import physics_time_delta_s
from race_energy_orchestrator.segmentation import add_track_features
from race_energy_orchestrator.scenarios import compare_scenarios
from race_energy_orchestrator.stint import build_stint_plan
from race_energy_orchestrator import api, calendar
from race_energy_orchestrator.api import app
from fastapi.testclient import TestClient


def _freeze_calendar(monkeypatch) -> None:
    monkeypatch.setattr(
        calendar,
        "now_utc",
        lambda: datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc),
    )


def _synthetic_featured(config: EnergyConfig | None = None) -> pd.DataFrame:
    cfg = config or EnergyConfig()
    return add_track_features(generate_synthetic_lap().frame, cfg)


def test_energy_bounds_and_power_limits() -> None:
    config = EnergyConfig()
    trace = simulate_strategy(_synthetic_featured(config), config, "predictive_mpc")

    assert trace["soc_mj"].between(config.minimum_soc_mj, config.usable_energy_mj).all()
    assert (trace["deploy_kw"] <= config.mgu_k_deploy_limit_kw + 1e-9).all()
    assert (trace["regen_kw"] <= config.mgu_k_regen_limit_kw + 1e-9).all()
    assert set(["segment_type", "aero_mode", "driver_command"]).issubset(trace.columns)


def test_predictive_strategy_reduces_clipping_duration() -> None:
    config = EnergyConfig()
    featured = _synthetic_featured(config)
    fixed = simulate_strategy(featured, config, "fixed_map")
    predictive = simulate_strategy(featured, config, "predictive_mpc")

    fixed_clipping = fixed.loc[fixed["clipping"], "dt_s"].sum()
    predictive_clipping = predictive.loc[predictive["clipping"], "dt_s"].sum()

    assert predictive_clipping < fixed_clipping
    assert float(predictive["soc_mj"].iloc[-1]) >= config.target_finish_soc_mj - 1e-6
    assert set(predictive["driver_command"].unique()).issubset(
        {"THERMAL PROTECT", "REGEN PRIORITY", "ENERGY HOLD", "DEPLOY NOW"}
    )


def test_2026_deploy_taper_caps_high_speed_power() -> None:
    config = EnergyConfig()

    assert _deploy_speed_cap(250.0, config) == pytest.approx(config.mgu_k_deploy_limit_kw)
    assert _deploy_speed_cap(config.deploy_taper_start_kmh, config) == pytest.approx(
        config.mgu_k_deploy_limit_kw
    )
    assert _deploy_speed_cap(322.5, config) == pytest.approx(config.mgu_k_deploy_limit_kw * 0.5)
    assert _deploy_speed_cap(config.deploy_taper_end_kmh, config) == pytest.approx(0.0)


def test_lumped_thermal_model_heats_and_cools() -> None:
    config = EnergyConfig()

    heated = _update_battery_temp(config.initial_battery_temp_c, 350.0, 0.0, 60.0, config)
    cooled = _update_battery_temp(config.initial_battery_temp_c, 0.0, 0.0, 60.0, config)

    assert heated > config.initial_battery_temp_c
    assert heated < config.battery_soft_limit_c
    assert cooled < config.initial_battery_temp_c


def test_regen_energy_cap_limits_total_recovery() -> None:
    config = EnergyConfig(max_regen_energy_mj_per_lap=1.0)
    trace = simulate_strategy(_synthetic_featured(config), config, "predictive_mpc")

    total_regen_mj = float((trace["regen_kw"] * trace["dt_s"] / 1000.0).sum())
    assert total_regen_mj <= config.max_regen_energy_mj_per_lap + 1e-6
    assert bool(trace["regen_limited"].any())


def test_speed_limited_rows_are_not_counted_as_clipping() -> None:
    config = EnergyConfig()
    trace = simulate_strategy(_synthetic_featured(config), config, "fixed_map")

    speed_limited = trace[trace["speed_limited"]]
    assert not speed_limited.empty
    assert not bool(speed_limited["clipping"].any())


def test_physics_delta_is_zero_without_deploy() -> None:
    config = EnergyConfig()
    featured = _synthetic_featured(config)
    featured["deploy_kw"] = 0.0
    featured["requested_deploy_kw"] = 0.0

    delta = physics_time_delta_s(featured, config)
    assert (delta == 0.0).all()


def test_physics_model_produces_lap_time_gain() -> None:
    config = EnergyConfig()
    trace = simulate_strategy(_synthetic_featured(config), config, "predictive_mpc")
    delta = physics_time_delta_s(trace, config)
    metrics = compute_metrics(trace, config)

    assert float(delta.sum()) < 0.0
    assert metrics["lap_time_physics_s"] < metrics["base_lap_time_s"]
    assert metrics["physics_gain_s"] > 0.0
    assert metrics["physics_requested_gain_s"] >= metrics["physics_gain_s"]


def test_thermal_stress_reaches_soft_limit() -> None:
    config = EnergyConfig(initial_battery_temp_c=64.0, ambient_temp_c=34.0)
    trace = simulate_strategy(_synthetic_featured(config), config, "predictive_mpc")

    assert bool(trace["thermal_limited"].any())
    assert float(trace["battery_temp_c"].max()) >= config.battery_soft_limit_c


def test_thermal_limit_reduces_requested_deploy() -> None:
    config = EnergyConfig(initial_battery_temp_c=66.0)
    trace = simulate_strategy(_synthetic_featured(config), config, "fixed_map")
    limited = trace[trace["thermal_limited"]]

    assert not limited.empty
    assert (limited["deploy_kw"] < limited["requested_deploy_kw"]).any()


def test_metrics_are_deterministic() -> None:
    config = EnergyConfig()
    featured = _synthetic_featured(config)
    first = metrics_frame(
        [
            simulate_strategy(featured, config, "fixed_map"),
            simulate_strategy(featured, config, "predictive_mpc"),
        ],
        config,
    )
    second = metrics_frame(
        [
            simulate_strategy(featured, config, "fixed_map"),
            simulate_strategy(featured, config, "predictive_mpc"),
        ],
        config,
    )

    pd.testing.assert_frame_equal(first, second)
    assert {
        "thermal_limited_duration_s",
        "deploy_intensity_pct",
        "clipping_loss_proxy_s",
        "clipping_control_score",
    }.issubset(first.columns)
    assert (first["deploy_intensity_pct"] < 100.0).all()


def test_cli_smoke_generates_report_and_csvs(tmp_path) -> None:
    report = tmp_path / "report.html"

    result = main(
        [
            "--synthetic-only",
            "--output",
            str(report),
        ]
    )

    assert result == 0
    assert report.exists() and report.stat().st_size > 1000
    assert "Race Energy Orchestrator" in report.read_text(encoding="utf-8")
    assert 'href="explorer.html' in report.read_text(encoding="utf-8")
    assert "Canlı karar konsolu" in report.read_text(encoding="utf-8")
    assert "5 Turluk Enerji Planı" in report.read_text(encoding="utf-8")
    assert (tmp_path / "explorer.html").exists()
    assert (tmp_path / "guide.html").exists()
    assert not (tmp_path / "metrics.csv").exists()
    assert not (tmp_path / "strategy_trace.csv").exists()


def test_cli_scenario_overrides_are_reflected_in_report(tmp_path) -> None:
    report = tmp_path / "hot_scenario.html"

    result = main(
        [
            "--synthetic-only",
            "--ambient-temp-c",
            "34",
            "--initial-soc-mj",
            "2.6",
            "--initial-battery-temp-c",
            "52",
            "--horizon-s",
            "38",
            "--output",
            str(report),
        ]
    )

    assert result == 0
    html = (tmp_path / "guide.html").read_text(encoding="utf-8")
    assert "ortam 34.0C" in html
    assert "başlangıç SoC 2.60 MJ" in html


def test_scenario_comparison_covers_expected_conditions() -> None:
    config = EnergyConfig()
    comparison = compare_scenarios(generate_synthetic_lap().frame, config)

    assert comparison["scenario"].tolist() == ["baseline", "hot", "low_soc", "thermal_stress"]
    assert comparison["lap_gain_s"].notna().all()
    assert comparison["clipping_reduction_s"].notna().all()
    assert comparison["orchestrator_end_soc_mj"].between(config.minimum_soc_mj, config.usable_energy_mj).all()


def test_live_decision_feed_exposes_actionable_operator_fields() -> None:
    config = EnergyConfig(initial_battery_temp_c=64.0)
    trace = simulate_strategy(_synthetic_featured(config), config, "predictive_mpc")
    feed = build_live_decision_feed(trace, config)

    assert len(feed) == len(trace)
    assert {"command", "severity", "reason_tr", "reason_en", "confidence_pct"}.issubset(feed.columns)
    assert (feed["confidence_pct"] >= 65.0).all()
    assert (feed["command"] == "THERMAL PROTECT").any()
    assert set(feed["command"].unique()).issubset(
        {"THERMAL PROTECT", "REGEN PRIORITY", "ENERGY HOLD", "DEPLOY NOW"}
    )


def test_stint_plan_builds_bounded_five_lap_energy_budget() -> None:
    config = EnergyConfig()
    trace = simulate_strategy(_synthetic_featured(config), config, "predictive_mpc")
    plan = build_stint_plan(trace, config, current_lap=12, horizon_laps=5, data_source="Synthetic")

    assert plan["current_lap"] == 12
    assert [lap["lap"] for lap in plan["laps"]] == [13, 14, 15, 16, 17]
    assert len(plan["laps"]) == 5
    assert {lap["mode"] for lap in plan["laps"]}.issubset({"BUILD", "NORMAL", "ATTACK", "RECOVER", "COOL"})
    assert "BUILD" in {lap["mode"] for lap in plan["laps"]}
    assert "ATTACK" in {lap["mode"] for lap in plan["laps"]}
    assert all(config.minimum_soc_mj <= lap["target_soc_mj"] <= config.usable_energy_mj for lap in plan["laps"])
    assert all(0.0 <= lap["clipping_risk"] <= 1.0 for lap in plan["laps"])
    assert plan["summary"]["data_basis"] == "synthetic_estimate"
    assert 55.0 <= plan["summary"]["confidence_pct"] <= 94.0


def test_ablation_exposes_fair_baselines() -> None:
    config = EnergyConfig()
    comparison = compare_strategies(_synthetic_featured(config), config).set_index("strategy")

    assert set(comparison.index) == {
        "fixed_map",
        "fixed_map_fair",
        "fixed_map_guarded",
        "predictive_mpc",
        "oracle",
    }
    assert comparison.loc["fixed_map_fair", "total_regen_mj"] >= comparison.loc["fixed_map", "total_regen_mj"]
    assert comparison.loc["fixed_map_guarded", "end_soc_mj"] >= config.target_finish_soc_mj - 1e-6
    assert comparison.loc["oracle", "lap_time_proxy_s"] <= comparison.drop("oracle")["lap_time_proxy_s"].min() + 1e-6
    assert "lap_gain_vs_fixed_s" in comparison.columns
    assert "clipping_reduction_vs_fixed_s" in comparison.columns


def test_stint_plan_respects_regen_cap() -> None:
    config = EnergyConfig(max_regen_energy_mj_per_lap=1.0)
    trace = simulate_strategy(_synthetic_featured(config), config, "predictive_mpc")
    plan = build_stint_plan(trace, config, current_lap=12, horizon_laps=5, data_source="Synthetic")

    assert all(
        lap["regen_budget_mj"] <= config.max_regen_energy_mj_per_lap + 1e-6
        for lap in plan["laps"]
    )


def test_fastapi_decision_contract(monkeypatch) -> None:
    def synthetic_test_loader(year, event, session_name, driver, cache_dir, synthetic_only=False, allow_synthetic_fallback=True):
        try:
            track = calendar.resolve_event(event).key
        except calendar.CalendarError:
            track = event
        return generate_synthetic_lap(track=track, year=year, session_name=session_name, driver=driver)

    monkeypatch.setattr(api, "load_lap_data", synthetic_test_loader)
    _freeze_calendar(monkeypatch)
    api._session.cache_clear()
    client = TestClient(app)

    health = client.get("/api/health")
    cache_stats = client.get("/api/cache/stats")
    session = client.get("/api/session")
    metrics = client.get("/api/metrics")
    selected = client.get(
        "/api/session",
        params={"year": 2026, "event": "Suzuka", "session_name": "R", "driver": "VER"},
    )
    options = client.get("/api/options")
    trace = client.get("/api/trace", params={"event": "Suzuka"})
    selected_trace = client.get(
        "/api/trace",
        params={"year": 2026, "event": "Suzuka", "session_name": "R", "driver": "VER"},
    )
    explorer = client.get(
        "/api/explorer",
        params={"year": 2026, "event": "Suzuka", "session_name": "R", "driver": "VER"},
    )
    monaco_session = client.get("/api/session", params={"year": 2026, "event": "Monaco"})
    monaco_trace = client.get("/api/trace", params={"year": 2026, "event": "Monaco"})
    monaco_scenarios = client.get("/api/scenarios", params={"year": 2026, "event": "Monaco"})
    ablation = client.get(
        "/api/ablation",
        params={"year": 2026, "event": "Suzuka", "session_name": "Q", "driver": "LEC"},
    )
    stint_plan = client.get(
        "/api/stint-plan",
        params={"year": 2026, "event": "Suzuka", "session_name": "R", "driver": "VER", "current_lap": 18},
    )
    decision = client.get("/api/decision", params={"index": 4})
    decisions = client.get("/api/decisions", params={"start": 2, "limit": 3})

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert cache_stats.status_code == 200
    assert {"hits", "misses", "loads", "entries"}.issubset(cache_stats.json())
    assert session.json()["data_source"] == "Synthetic"
    assert session.json()["event"] == "Suzuka"
    assert session.json()["circuit_label"] == "Suzuka-like synthetic proxy"
    assert selected.json()["event"] == "Suzuka"
    assert selected.json()["driver"] == "VER"
    assert "Suzuka" in selected.json()["source_detail"]
    assert options.status_code == 200
    assert options.json()["years"] == [2026]
    event_keys = {event["event"] for event in options.json()["events"]}
    assert len(options.json()["events"]) == 23
    assert "Suzuka" in event_keys
    assert "Sepang" in event_keys
    assert "Sakhir" not in event_keys
    assert "Jeddah" not in event_keys
    assert {"FP1", "FP2", "FP3", "Q", "R", "S", "SQ"} == set(options.json()["sessions"])
    yas_option = next(event for event in options.json()["events"] if event["event"] == "Yas Marina")
    assert yas_option["data_available"] is False
    assert client.get("/api/session", params={"year": 2026, "event": "Yas Marina"}).status_code == 409
    assert client.get("/api/session", params={"year": 2025}).status_code == 422
    # The 2026 Bahrain GP was relocated to Sepang. The old Sakhir query must
    # resolve to the real event, never to a fuzzy-matched different race.
    sakhir_alias = client.get("/api/session", params={"year": 2026, "event": "Sakhir"})
    assert sakhir_alias.status_code == 200
    assert sakhir_alias.json()["event"] == "Sepang"
    assert sakhir_alias.json()["round_number"] == 16
    assert client.get("/api/session", params={"year": 2026, "event": "Jeddah"}).status_code == 404
    assert trace.status_code == 200
    assert len(trace.json()["predictive_mpc"]) > 100
    assert selected_trace.status_code == 200
    assert selected_trace.json()["predictive_mpc"][0]["distance_m"] == trace.json()["predictive_mpc"][0]["distance_m"]
    assert selected_trace.json()["predictive_mpc"][0]["speed_kmh"] != trace.json()["predictive_mpc"][0]["speed_kmh"]
    assert "segment_type" in selected_trace.json()["predictive_mpc"][0]
    assert explorer.status_code == 200
    assert {row["strategy"] for row in explorer.json()["rows"]} == {"fixed_map", "predictive_mpc"}
    assert monaco_session.status_code == 200
    assert monaco_session.json()["event"] == "Monaco"
    assert monaco_session.json()["lap_duration_s"] != session.json()["lap_duration_s"]
    assert monaco_trace.status_code == 200
    assert monaco_trace.json()["predictive_mpc"][0]["driver_command"]
    assert monaco_scenarios.status_code == 200
    assert len(monaco_scenarios.json()) == 4
    assert ablation.status_code == 200
    assert {row["strategy"] for row in ablation.json()["rows"]} == {
        "fixed_map",
        "fixed_map_fair",
        "fixed_map_guarded",
        "predictive_mpc",
        "oracle",
    }
    assert stint_plan.status_code == 200
    assert stint_plan.json()["current_lap"] == 18
    assert len(stint_plan.json()["laps"]) == 5
    assert stint_plan.json()["summary"]["attack_lap"] is not None
    assert metrics.status_code == 200
    assert {row["strategy"] for row in metrics.json()["rows"]} == {"fixed_map", "predictive_mpc"}
    assert decision.json()["decision"]["command"]
    assert len(decisions.json()) == 3


def test_fastf1_load_timeout_is_reported(monkeypatch) -> None:
    def slow_loader(**kwargs):
        time.sleep(0.2)
        raise AssertionError("slow loader should have timed out")

    monkeypatch.setattr(api, "load_lap_data", slow_loader)
    monkeypatch.setattr(api, "_LOAD_TIMEOUT_S", 0.05)

    with pytest.raises(FastF1Timeout):
        api._load_lap_data_with_timeout()


def test_fastapi_never_returns_synthetic_fallback(monkeypatch) -> None:
    def unavailable_loader(*args, **kwargs):
        raise FastF1DataUnavailable("test: no FastF1 data")

    monkeypatch.setattr(api, "load_lap_data", unavailable_loader)
    _freeze_calendar(monkeypatch)
    api._session.cache_clear()
    response = TestClient(app).get("/api/session", params={"year": 2026, "event": "Suzuka"})

    assert response.status_code == 503
    assert "no FastF1 data" in response.json()["detail"]


def test_fastapi_serves_separated_web_client() -> None:
    client = TestClient(app)

    index = client.get("/")
    styles = client.get("/assets/styles.css")
    script = client.get("/assets/app.js")
    plotly_bundle = client.get("/assets/plotly.min.js")
    telemetry = client.get("/explorer.html")
    guide = client.get("/guide.html")

    assert index.status_code == 200
    assert len(index.content) < 50_000
    assert 'href="/assets/styles.css"' in index.text
    assert 'src="/assets/app.js"' in index.text
    assert 'id="provenance-badge"' in index.text
    assert 'data-i18n="estimatedSignals"' in index.text
    assert 'data-i18n="chartClickHint"' in index.text
    assert "plotly.js v" not in index.text.lower()
    assert styles.status_code == 200 and "--red" in styles.text
    assert script.status_code == 200 and "initDashboard" in script.text
    assert "bindChartSelection" in script.text and "nearestDecisionIndex" in script.text
    assert "bindLinkedNavigation" in script.text and "jumpToDistance" in script.text
    assert "data-decision-distance" in script.text and "markLinkedSelection" in script.text
    assert 'role="button" tabindex="0"' in script.text
    assert plotly_bundle.status_code == 200 and len(plotly_bundle.content) > 1_000_000
    assert telemetry.status_code == 200 and 'data-page="telemetry"' in telemetry.text
    assert guide.status_code == 200 and 'data-page="guide"' in guide.text
