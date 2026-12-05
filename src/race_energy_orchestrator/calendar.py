from __future__ import annotations

import json
import os
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from functools import lru_cache
from pathlib import Path

from .config import SUPPORTED_YEAR


class CalendarError(RuntimeError):
    """Base error for season calendar and event resolution problems."""


class UnknownEvent(CalendarError):
    """Raised when a requested event is not part of the supported season."""


class AmbiguousEvent(CalendarError):
    """Raised when a query matches more than one event."""


class UnknownSession(CalendarError):
    """Raised when an event does not contain the requested session."""


@dataclass(frozen=True)
class EventSession:
    code: str
    name: str
    start_utc: datetime

    def available(self, as_of: datetime | date | None = None) -> bool:
        return self.start_utc <= _coerce_as_of(as_of)


@dataclass(frozen=True)
class EventInfo:
    key: str
    round_number: int
    country: str
    location: str
    event_name: str
    official_event_name: str
    event_date: date
    event_format: str
    label: str
    sessions: tuple[EventSession, ...]
    legacy_aliases: tuple[str, ...] = ()

    @property
    def race_end_date(self) -> date:
        return self.event_date

    def session(self, code: str) -> EventSession:
        normalized = _normalize(code)
        for session in self.sessions:
            if _normalize(session.code) == normalized:
                return session
        available = ", ".join(session.code for session in self.sessions)
        raise UnknownSession(
            f"{self.label} does not have session {code!r}. Available sessions: {available}."
        )

    def data_available(self, as_of: datetime | date | None = None) -> bool:
        return any(session.available(as_of) for session in self.sessions)

    def to_option(self, as_of: datetime | date | None = None) -> dict[str, object]:
        return {
            "event": self.key,
            "label": self.label,
            "round": self.round_number,
            "event_name": self.event_name,
            "location": self.location,
            "country": self.country,
            "race_end_date": self.event_date.isoformat(),
            "data_available": self.data_available(as_of),
            "aliases": list(self.legacy_aliases),
            "sessions": [
                {
                    "code": session.code,
                    "name": session.name,
                    "start_utc": session.start_utc.isoformat(),
                    "available": session.available(as_of),
                }
                for session in self.sessions
            ],
        }


SESSION_ALIASES: dict[str, str] = {
    "fp1": "FP1",
    "practice1": "FP1",
    "p1": "FP1",
    "fp2": "FP2",
    "practice2": "FP2",
    "p2": "FP2",
    "fp3": "FP3",
    "practice3": "FP3",
    "p3": "FP3",
    "q": "Q",
    "qualifying": "Q",
    "qualy": "Q",
    "r": "R",
    "race": "R",
    "s": "S",
    "sprint": "S",
    "sq": "SQ",
    "ss": "SQ",
    "sprintqualifying": "SQ",
    "sprintshootout": "SQ",
}

SESSION_LABELS: dict[str, str] = {
    "FP1": "Practice 1",
    "FP2": "Practice 2",
    "FP3": "Practice 3",
    "Q": "Qualifying",
    "R": "Race",
    "S": "Sprint",
    "SQ": "Sprint Qualifying",
}

SESSION_ORDER: tuple[str, ...] = ("FP1", "FP2", "FP3", "Q", "R", "S", "SQ")

_EVENT_KEY_OVERRIDES = {
    "Miami Gardens": "Miami",
    "Montréal": "Montreal",
    "Monte Carlo": "Monaco",
    "Barcelona": "Barcelona-Catalunya",
    "Kuala Lumpur": "Sepang",
    "Marina Bay": "Singapore",
}

_EVENT_LABEL_OVERRIDES = {
    "Miami": "United States · Miami",
    "Montreal": "Canada · Montreal",
    "Monaco": "Monaco",
    "Barcelona-Catalunya": "Spain · Barcelona-Catalunya",
    "Sepang": "Malaysia · Sepang (Bahrain GP)",
    "Singapore": "Singapore",
    "Yas Marina": "United Arab Emirates · Abu Dhabi",
}

_LEGACY_ALIASES = {
    # The 2026 Bahrain Grand Prix was relocated to Sepang. Keep the old
    # Sakhir query working while returning the correct canonical event.
    "Sepang": ("Sakhir",),
}


def now_utc() -> datetime:
    """Return the current time in UTC. Tests can monkeypatch this function."""

    return datetime.now(timezone.utc)


def _coerce_as_of(value: datetime | date | None) -> datetime:
    if value is None:
        return now_utc()
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    return datetime.combine(value, time.min, tzinfo=timezone.utc)


def _normalize(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(character for character in text if not unicodedata.combining(character))
    return "".join(character for character in text.casefold() if character.isalnum())


def _session_code(name: str) -> str | None:
    normalized = _normalize(name)
    for alias, code in SESSION_ALIASES.items():
        if _normalize(alias) == normalized:
            return code
    return None


def _parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _from_payload(payload: dict[str, object]) -> tuple[EventInfo, ...]:
    raw_year = payload.get("year", 0)
    year = int(raw_year) if isinstance(raw_year, (int, str)) else 0
    if year != SUPPORTED_YEAR:
        raise CalendarError(
            f"Calendar snapshot is for {year or 'an unknown year'}, expected {SUPPORTED_YEAR}."
        )

    raw_events = payload.get("events", [])
    if not isinstance(raw_events, list):
        raise CalendarError("Calendar events must be a list.")

    events: list[EventInfo] = []
    seen_keys: set[str] = set()
    seen_rounds: set[int] = set()
    for raw in raw_events:
        if not isinstance(raw, dict):
            continue
        key = str(raw["key"])
        round_number = int(raw["round"])
        if key in seen_keys or round_number in seen_rounds:
            raise CalendarError(f"Duplicate event key or round in calendar: {key!r}, {round_number}.")
        seen_keys.add(key)
        seen_rounds.add(round_number)

        sessions = tuple(
            EventSession(
                code=str(session["code"]).upper(),
                name=str(session["name"]),
                start_utc=_parse_utc(str(session["start_utc"])),
            )
            for session in raw.get("sessions", [])
        )
        events.append(
            EventInfo(
                key=key,
                round_number=round_number,
                country=str(raw["country"]),
                location=str(raw["location"]),
                event_name=str(raw["event_name"]),
                official_event_name=str(raw.get("official_event_name") or raw["event_name"]),
                event_date=date.fromisoformat(str(raw["event_date"])),
                event_format=str(raw.get("format") or "conventional"),
                label=str(raw["label"]),
                sessions=sessions,
                legacy_aliases=tuple(str(alias) for alias in raw.get("legacy_aliases", [])),
            )
        )
    if not events:
        raise CalendarError("Calendar contains no events.")
    return tuple(sorted(events, key=lambda event: event.round_number))


def _load_snapshot() -> tuple[EventInfo, ...]:
    path = Path(__file__).resolve().parent / "data" / "2026_calendar.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    return _from_payload(payload)


def _load_from_fastf1() -> tuple[EventInfo, ...]:
    import fastf1

    schedule = fastf1.get_event_schedule(SUPPORTED_YEAR, include_testing=False)
    raw_events: list[dict[str, object]] = []
    for _, row in schedule.iterrows():
        location = str(row["Location"])
        key = _EVENT_KEY_OVERRIDES.get(location, location)
        country = str(row["Country"])
        event_name = str(row["EventName"])
        label = _EVENT_LABEL_OVERRIDES.get(key, f"{country} · {location}")
        sessions: list[dict[str, str]] = []
        for index in range(1, 6):
            name = row.get(f"Session{index}")
            start = row.get(f"Session{index}DateUtc")
            if name is None or start is None or str(name) == "nan" or str(start) == "NaT":
                continue
            code = _session_code(str(name))
            if code is None:
                continue
            if hasattr(start, "to_pydatetime"):
                start = start.to_pydatetime()
            if start.tzinfo is None:
                start = start.replace(tzinfo=timezone.utc)
            else:
                start = start.astimezone(timezone.utc)
            sessions.append(
                {"code": code, "name": str(name), "start_utc": start.isoformat()}
            )

        event_date = row["EventDate"]
        if hasattr(event_date, "date"):
            event_date = event_date.date()
        raw_events.append(
            {
                "key": key,
                "round": int(row["RoundNumber"]),
                "country": country,
                "location": location,
                "event_name": event_name,
                "official_event_name": str(row["OfficialEventName"]),
                "event_date": event_date.isoformat(),
                "format": str(row["EventFormat"]),
                "label": label,
                "legacy_aliases": list(_LEGACY_ALIASES.get(key, ())),
                "sessions": sessions,
            }
        )
    return _from_payload({"year": SUPPORTED_YEAR, "events": raw_events})


@lru_cache(maxsize=2)
def _load_events(prefer_fastf1: bool) -> tuple[EventInfo, ...]:
    if prefer_fastf1:
        try:
            return _load_from_fastf1()
        except Exception:
            # A network or FastF1 failure must not take the whole API down.
            # The checked-in snapshot is generated from the same schedule.
            pass
    return _load_snapshot()


def load_events(prefer_fastf1: bool | None = None) -> tuple[EventInfo, ...]:
    if prefer_fastf1 is None:
        prefer_fastf1 = os.environ.get("REO_CALENDAR_SOURCE", "snapshot").casefold() == "fastf1"
    return _load_events(bool(prefer_fastf1))


def clear_cache() -> None:
    _load_events.cache_clear()
    _alias_index.cache_clear()


def _event_by_key(key: str) -> EventInfo:
    for event in load_events():
        if event.key == key:
            return event
    raise UnknownEvent(f"Unknown event key {key!r}.")


@lru_cache(maxsize=1)
def _alias_index() -> dict[str, tuple[str, ...]]:
    index: dict[str, list[str]] = {}
    for event in load_events():
        raw_aliases = [
            event.key,
            event.location,
            event.event_name,
            event.official_event_name,
            event.country,
            *event.legacy_aliases,
        ]
        for alias in raw_aliases:
            normalized = _normalize(alias)
            if not normalized:
                continue
            keys = index.setdefault(normalized, [])
            if event.key not in keys:
                keys.append(event.key)
    return {alias: tuple(keys) for alias, keys in index.items()}


def resolve_event(query: str | int | EventInfo) -> EventInfo:
    if isinstance(query, EventInfo):
        return query
    if isinstance(query, int):
        for event in load_events():
            if event.round_number == query:
                return event
        raise UnknownEvent(f"Round {query} is not part of the {SUPPORTED_YEAR} calendar.")

    normalized = _normalize(query)
    if not normalized:
        raise UnknownEvent("Event name cannot be empty.")
    keys = _alias_index().get(normalized, ())
    if not keys:
        available = ", ".join(event.key for event in load_events())
        raise UnknownEvent(
            f"Unknown {SUPPORTED_YEAR} event {query!r}. Available events: {available}."
        )
    if len(keys) > 1:
        raise AmbiguousEvent(
            f"Event query {query!r} is ambiguous. Use one of: {', '.join(keys)}."
        )
    return _event_by_key(keys[0])


def resolve_session(event: EventInfo, query: str) -> str:
    normalized = _normalize(query)
    if not normalized:
        raise UnknownSession("Session name cannot be empty.")

    code = SESSION_ALIASES.get(normalized)
    if code is None:
        for session in event.sessions:
            if normalized in {_normalize(session.code), _normalize(session.name)}:
                code = session.code
                break
    if code is None or code not in {session.code for session in event.sessions}:
        available = ", ".join(session.code for session in event.sessions)
        raise UnknownSession(
            f"{event.label} does not have session {query!r}. Available sessions: {available}."
        )
    return code


def session_start(event: EventInfo, code: str) -> datetime:
    return event.session(code).start_utc


def session_available(
    event: EventInfo | str | int,
    code: str,
    as_of: datetime | date | None = None,
) -> bool:
    resolved_event = resolve_event(event)
    return resolved_event.session(code).available(as_of)


def event_data_available(
    event: EventInfo | str | int,
    as_of: datetime | date | None = None,
) -> bool:
    return resolve_event(event).data_available(as_of)


def event_options(as_of: datetime | date | None = None) -> list[dict[str, object]]:
    return [event.to_option(as_of) for event in load_events()]


def available_session_codes(as_of: datetime | date | None = None) -> list[str]:
    present = {
        session.code
        for event in load_events()
        for session in event.sessions
        if session.available(as_of)
    }
    return [code for code in SESSION_ORDER if code in present]


def all_session_codes() -> list[str]:
    present = {session.code for event in load_events() for session in event.sessions}
    return [code for code in SESSION_ORDER if code in present]


def _event_payload(event: EventInfo) -> dict[str, object]:
    return {
        "key": event.key,
        "round": event.round_number,
        "country": event.country,
        "location": event.location,
        "event_name": event.event_name,
        "official_event_name": event.official_event_name,
        "event_date": event.event_date.isoformat(),
        "format": event.event_format,
        "label": event.label,
        "legacy_aliases": list(event.legacy_aliases),
        "sessions": [
            {
                "code": session.code,
                "name": session.name,
                "start_utc": session.start_utc.isoformat(),
            }
            for session in event.sessions
        ],
    }


def write_snapshot(
    path: str | Path,
    *,
    source: str = "FastF1 get_event_schedule(2026)",
) -> Path:
    """Regenerate the checked-in calendar snapshot from FastF1."""

    events = _load_from_fastf1()
    payload = {
        "year": SUPPORTED_YEAR,
        "generated_at": now_utc().isoformat(),
        "source": source,
        "events": [_event_payload(event) for event in events],
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    clear_cache()
    return target
