#!/usr/bin/env python3
# -*- coding: UTF-8 -*-
"""Check the game data that ships in installer/tspeed.

The engine itself needs Windows, DirectX and the audio libraries, so this suite
covers what can be verified without them: the vehicle files, the localisation
tables and the track assets. Run it from the repository root:

    python3 tests/test_data.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "installer" / "tspeed"

REQUIRED_VEHICLE_KEYS = {
    "enginesound", "startsound", "hornsound", "crashsound", "brakesound",
    "acceleration", "deceleration", "topspeed", "numberofgears", "steering",
}
NUMERIC_VEHICLE_KEYS = {
    "acceleration", "deceleration", "topspeed", "idlefreq", "topfreq",
    "shiftfreq", "numberofgears", "steering", "steeringfactor",
}

failures: list[str] = []
checks = 0


def check(condition: bool, message: str) -> None:
    global checks
    checks += 1
    if not condition:
        failures.append(message)


def read_vehicle(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip().lower()] = value.strip()
    return values


def test_vehicles() -> None:
    vehicles = sorted((GAME / "Vehicles").glob("*.vhc"))
    check(bool(vehicles), "no vehicle files were found")
    for path in vehicles:
        data = read_vehicle(path)
        missing = REQUIRED_VEHICLE_KEYS - set(data)
        check(not missing, f"{path.name}: missing keys {sorted(missing)}")
        for key in NUMERIC_VEHICLE_KEYS & set(data):
            value = data[key]
            check(value.lstrip("-").isdigit(), f"{path.name}: {key} is not a number ({value!r})")
        if data.get("topspeed", "").isdigit():
            check(int(data["topspeed"]) > 0, f"{path.name}: topspeed is not positive")
        if data.get("numberofgears", "").isdigit():
            gears = int(data["numberofgears"])
            check(1 <= gears <= 10, f"{path.name}: numberofgears is {gears}")


def read_table(path: Path):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def test_locales() -> None:
    for path in sorted((GAME / "Locales").glob("*.csv")):
        header, rows = read_table(path)
        check(bool(rows), f"{path.name}: no rows")
        check("key" in header or "id" in header, f"{path.name}: no key or id column")
        key_column = "key" if "key" in header else "id"
        keys = [row[key_column] for row in rows]
        check(len(keys) == len(set(keys)), f"{path.name}: duplicate {key_column} values")
        check(all(key.strip() for key in keys), f"{path.name}: an empty {key_column}")
        skip = {key_column, "region", "city", "route", "environment"}
        languages = [column for column in header if column not in skip]
        for column in languages:
            empty = [row[key_column] for row in rows if not (row.get(column) or "").strip()]
            check(not empty, f"{path.name}: {column} is empty for {empty[:3]}")


def test_tracks() -> None:
    tracks = sorted((GAME / "Tracks").glob("*.trk"))
    check(bool(tracks), "no track files were found")
    for path in tracks:
        check(path.stat().st_size > 0, f"{path.name}: the track file is empty")
        audio = path.with_suffix(".wav")
        check(audio.is_file(), f"{path.name}: no matching {audio.name}")
    for effect in sorted((GAME / "Effects").glob("*.ffe")):
        check(effect.stat().st_size > 0, f"{effect.name}: the effect file is empty")


def main() -> int:
    test_vehicles()
    test_locales()
    test_tracks()
    for failure in failures:
        print(f"FAIL {failure}")
    print(f"\n{checks} checks, {len(failures)} failed")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
