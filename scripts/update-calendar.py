#!/usr/bin/env python3
"""Regenerate the checked-in 2026 calendar snapshot from FastF1."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import fastf1  # noqa: E402

from race_energy_orchestrator import calendar  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default=str(ROOT / "src" / "race_energy_orchestrator" / "data" / "2026_calendar.json"),
        help="Calendar JSON output path.",
    )
    parser.add_argument(
        "--cache-dir",
        default=str(ROOT / "work" / "fastf1-cache"),
        help="FastF1 cache directory.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    fastf1.Cache.enable_cache(args.cache_dir)
    version = getattr(fastf1, "__version__", "unknown")
    output = calendar.write_snapshot(
        args.output,
        source=f"FastF1 {version} get_event_schedule({calendar.SUPPORTED_YEAR})",
    )
    events = calendar.load_events()
    print(f"Wrote {output} ({len(events)} events, {output.stat().st_size} bytes)")
    for event in events:
        print(f"  {event.round_number:02d} {event.key:24s} {event.label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
