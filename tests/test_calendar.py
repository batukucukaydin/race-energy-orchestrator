from __future__ import annotations

from datetime import datetime, timezone

import pytest

from race_energy_orchestrator import calendar


SUZUKA_Q = datetime(2026, 3, 28, 6, 0, tzinfo=timezone.utc)


def test_calendar_uses_the_23_event_2026_schedule() -> None:
    events = calendar.load_events()
    keys = {event.key for event in events}

    assert len(events) == 23
    assert "Suzuka" in keys
    assert "Sepang" in keys
    assert "Sakhir" not in keys
    assert "Jeddah" not in keys
    assert [event.round_number for event in events] == list(range(1, 24))


def test_calendar_resolves_legacy_and_canonical_names() -> None:
    assert calendar.resolve_event("Suzuka").key == "Suzuka"
    assert calendar.resolve_event("Japanese Grand Prix").key == "Suzuka"
    assert calendar.resolve_event("Japan").key == "Suzuka"
    assert calendar.resolve_event("Monte Carlo").key == "Monaco"
    assert calendar.resolve_event("Montréal").key == "Montreal"
    assert calendar.resolve_event("Barcelona").key == "Barcelona-Catalunya"
    assert calendar.resolve_event("Kuala Lumpur").key == "Sepang"
    assert calendar.resolve_event("Sakhir").key == "Sepang"
    assert calendar.resolve_event(3).key == "Suzuka"


def test_calendar_rejects_unknown_and_ambiguous_events() -> None:
    with pytest.raises(calendar.UnknownEvent):
        calendar.resolve_event("Jeddah")
    with pytest.raises(calendar.UnknownEvent):
        calendar.resolve_event("Narnia")

    with pytest.raises(calendar.AmbiguousEvent):
        calendar.resolve_event("Spain")
    with pytest.raises(calendar.AmbiguousEvent):
        calendar.resolve_event("United States")


def test_calendar_session_aliases_are_event_aware() -> None:
    china = calendar.resolve_event("Shanghai")
    assert calendar.resolve_session(china, "sprint qualifying") == "SQ"
    assert calendar.resolve_session(china, "sprint") == "S"
    assert calendar.resolve_session(china, "qualifying") == "Q"

    suzuka = calendar.resolve_event("Suzuka")
    assert calendar.resolve_session(suzuka, "fp1") == "FP1"
    assert calendar.resolve_session(suzuka, "race") == "R"
    with pytest.raises(calendar.UnknownSession):
        calendar.resolve_session(suzuka, "sprint")


def test_session_availability_is_session_specific() -> None:
    suzuka = calendar.resolve_event("Suzuka")

    before_weekend = datetime(2026, 3, 27, 0, 0, tzinfo=timezone.utc)
    assert suzuka.data_available(before_weekend) is False
    assert calendar.session_available(suzuka, "FP1", before_weekend) is False

    between_fp2_and_fp3 = datetime(2026, 3, 27, 12, 0, tzinfo=timezone.utc)
    assert suzuka.data_available(between_fp2_and_fp3) is True
    assert calendar.session_available(suzuka, "FP1", between_fp2_and_fp3) is True
    assert calendar.session_available(suzuka, "FP2", between_fp2_and_fp3) is True
    assert calendar.session_available(suzuka, "FP3", between_fp2_and_fp3) is False
    assert calendar.session_available(suzuka, "Q", between_fp2_and_fp3) is False
    assert calendar.session_available(suzuka, "R", between_fp2_and_fp3) is False

    qualifying_day = datetime(2026, 3, 28, 7, 0, tzinfo=timezone.utc)
    assert calendar.session_available(suzuka, "Q", qualifying_day) is True
    assert calendar.session_available(suzuka, "R", qualifying_day) is False

    race_day = datetime(2026, 3, 29, 7, 0, tzinfo=timezone.utc)
    assert calendar.session_available(suzuka, "R", race_day) is True


def test_event_options_include_per_session_availability() -> None:
    options = calendar.event_options(SUZUKA_Q)
    assert len(options) == 23

    suzuka = next(option for option in options if option["event"] == "Suzuka")
    sessions = {session["code"]: session for session in suzuka["sessions"]}
    assert sessions["Q"]["available"] is True
    assert sessions["R"]["available"] is False
    assert suzuka["data_available"] is True

    yas = next(option for option in options if option["event"] == "Yas Marina")
    assert yas["data_available"] is False


def test_all_supported_session_codes_are_exposed() -> None:
    assert calendar.all_session_codes() == ["FP1", "FP2", "FP3", "Q", "R", "S", "SQ"]
