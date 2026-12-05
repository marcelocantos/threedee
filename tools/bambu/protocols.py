# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Material protocols: what must be true before a print of a material starts.

Bambu's stock presets set temperatures and fan speeds and stop there. A stock
ASA job on the X1 Carbon heats the bed and begins: it does not wait for the
chamber to warm (the X1C has no chamber heater and the start gcode has no
wait), and it puts no brim on a part that stands on a 6 mm disc. This module
is where this repo writes down what each material needs on this printer.
`flatten.py` applies a protocol's slicer settings and `send.py` refuses to
start a print that does not meet its protocol.

A material with no protocol does not print through these tools. Write its
protocol here first, marked `proven=False`, and set it to True only after a
print has finished under it.

Standard library only: `send.py --check` runs without site packages.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# States in which the printer is busy with a job. Starting another is refused.
BUSY_STATES = {"RUNNING", "PREPARE", "PAUSE", "SLICING"}

PLATE_CLEAR = {"plate-clear": "The plate is empty and nothing is stuck to the nozzle."}


@dataclass(frozen=True)
class Protocol:
    material: str                 # filament_type, as the slicer writes it and the AMS reports it
    proven: bool                  # a print has finished on the X1 Carbon under this protocol
    why: str
    # Process-preset settings. flatten.py applies them; send.py checks the slice has them.
    process: dict = field(default_factory=dict)
    # The chamber must read at least this (deg C) before the print starts. send.py
    # warms it with the bed at soak_bed and gives up after soak_minutes.
    min_chamber: float | None = None
    soak_bed: int | None = None
    soak_minutes: int = 0
    # Before the print starts, send.py heats the bed to warm_bed and holds it there
    # for warm_minutes, so the whole plate is at temperature, not only the middle
    # the bed's sensor reads.
    warm_bed: int | None = None
    warm_minutes: int = 0
    # What no sensor reports: each key must be passed to send.py as --confirm KEY,
    # and only after Marcelo has said it is so.
    confirm: dict = field(default_factory=dict)


PROTOCOLS = {
    "PLA": Protocol(
        material="PLA",
        proven=True,
        why="Prints in a cold chamber on a clean textured plate; the mixer stand and the crocodile clip did.",
        # The owner's request after a housing print, 28 Nov 2026: no brim on
        # small PLA parts, but give the plate time to warm through first.
        warm_bed=55,
        warm_minutes=5,
        confirm=PLATE_CLEAR,
    ),
    "ASA": Protocol(
        material="ASA",
        proven=False,
        why=(
            "ASA shrinks as it cools and sets near 100 deg C, so it has to stay warm while it prints. "
            "28 Nov 2026: a fit coupon, stock preset, started minutes after power-on with the "
            "bed at 25 deg C; a part on a 6 mm disc came off the plate and the job was cancelled at layer 22."
        ),
        # A brim on every part: small footprints are the first to let go.
        process={"brim_type": "outer_only", "brim_width": "5"},
        # The failed print's chamber never passed 40 deg C (it read 40 just after the job was
        # cancelled, 20 minutes in), so the minimum is set above that.
        min_chamber=45.0,
        soak_bed=100,
        soak_minutes=60,
        confirm={
            **PLATE_CLEAR,
            "plate-washed": "The plate has been washed with dish soap and hot water since it was last touched.",
            "enclosure-closed": "The front door and the top glass are closed.",
            "spool-dry": "The spool was dried (80 deg C, 8 hours) in the last week, or came out of its sealed bag today.",
        },
    ),
}


def slice_settings(gcode: str) -> dict:
    """The settings the slicer wrote into the plate gcode, as `; key = value` comments."""
    settings = {}
    for line in gcode.splitlines():
        if not line.startswith("; ") or " = " not in line:
            continue
        key, value = line[2:].split(" = ", 1)
        key = key.strip()
        if key and " " not in key:
            settings[key] = value.strip().strip('"')
    return settings


def material_of(settings: dict) -> str | None:
    """The one material the slice prints, or None when it names none or several."""
    kinds = {kind.strip() for kind in settings.get("filament_type", "").split(";") if kind.strip()}
    return kinds.pop() if len(kinds) == 1 else None


def slice_problems(settings: dict) -> list[str]:
    """Why this slice may not be printed; empty when it meets its material's protocol."""
    material = material_of(settings)
    if material is None:
        found = settings.get("filament_type")
        if found:
            return [f"the slice mixes materials ({found}); protocols cover one material a print"]
        return ["the plate gcode names no filament_type, so its material is unknown"]
    protocol = PROTOCOLS.get(material)
    if protocol is None:
        return [f"no protocol for {material}: write one in tools/bambu/protocols.py before printing it"]
    problems = []
    for key, wanted in protocol.process.items():
        got = settings.get(key)
        if got != str(wanted):
            problems.append(f"{material} protocol needs {key} = {wanted}; the slice has {got} (flatten.py sets it)")
    return problems


def printer_problems(protocol: Protocol, report: dict, tray_id: int) -> list[str]:
    """Why the printer, as it reports itself, may not start this print."""
    problems = []
    state = report.get("gcode_state")
    if state in BUSY_STATES:
        problems.append(f"the printer is busy ({state})")
    trays = {
        int(tray["id"]): tray
        for unit in (report.get("ams") or {}).get("ams", [])
        for tray in unit.get("tray", [])
        if str(tray.get("id", "")).isdigit()
    }
    tray = trays.get(tray_id)
    if tray is None:
        problems.append(f"the printer reports no AMS tray {tray_id}")
    elif tray.get("tray_type") != protocol.material:
        loaded = tray.get("tray_type") or "nothing"
        problems.append(f"AMS tray {tray_id} holds {loaded}, and the slice is {protocol.material}")
    return problems


def missing_confirmations(protocol: Protocol, confirmed) -> list[tuple[str, str]]:
    confirmed = set(confirmed)
    return [(key, text) for key, text in protocol.confirm.items() if key not in confirmed]


def chamber_temperature(report: dict) -> float | None:
    """Chamber temperature in deg C, wherever this firmware reports it: the older
    top-level `chamber_temper`, or `device.ctc.info.temp` (seen on the X1 Carbon,
    28 Nov 2026), whose low 16 bits are the reading when a target is packed above them."""
    value = report.get("chamber_temper")
    if value is None:
        try:
            value = report["device"]["ctc"]["info"]["temp"]
        except (KeyError, TypeError):
            return None
        if isinstance(value, int) and value > 0xFFFF:
            value &= 0xFFFF
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def ams_humidity(report: dict) -> list[str]:
    """Each AMS unit's humidity as the printer reports it, for the print's record."""
    return [
        f"AMS {unit.get('id')}: {unit.get('humidity_raw', '?')} % RH, {unit.get('temp', '?')} C"
        for unit in (report.get("ams") or {}).get("ams", [])
    ]


def soak(protocol: Protocol, read_chamber, set_bed, sleep, log, poll_seconds=30) -> bool:
    """Warm the chamber to the protocol's minimum with the bed. True once it is
    there. On giving up the bed is turned off again and the result is False."""
    if protocol.min_chamber is None:
        return True
    now = read_chamber()
    if now is None:
        log("the printer reports no chamber temperature, so the protocol cannot be checked")
        return False
    if now >= protocol.min_chamber:
        log(f"chamber {now:.0f} C, at or above the {protocol.material} minimum of {protocol.min_chamber:.0f} C")
        return True
    log(
        f"chamber {now:.0f} C, below the {protocol.material} minimum of {protocol.min_chamber:.0f} C: "
        f"heating the bed to {protocol.soak_bed} C for up to {protocol.soak_minutes} minutes"
    )
    set_bed(protocol.soak_bed)
    waited = 0
    while waited < protocol.soak_minutes * 60:
        sleep(poll_seconds)
        waited += poll_seconds
        now = read_chamber()
        if now is not None and now >= protocol.min_chamber:
            log(f"chamber {now:.0f} C after {waited // 60} min: warm enough")
            return True
        if waited % 300 == 0:
            log(f"chamber {'unknown' if now is None else f'{now:.0f} C'} after {waited // 60} min")
    set_bed(0)
    log(f"chamber did not reach {protocol.min_chamber:.0f} C in {protocol.soak_minutes} minutes: bed turned off")
    return False


def warm_plate(protocol: Protocol, read_bed, set_bed, sleep, log, poll_seconds=15, reach_minutes=10) -> bool:
    """Heat the bed to the protocol's warm_bed and hold it there for warm_minutes.
    True when that is done. If the bed does not reach temperature within
    reach_minutes, it is turned off again and the result is False."""
    if protocol.warm_bed is None or protocol.warm_minutes <= 0:
        return True
    target = protocol.warm_bed
    log(f"warming the plate: bed to {target} C, then {protocol.warm_minutes} minutes there")
    set_bed(target)
    waited = 0
    while True:
        now = read_bed()
        if now is not None and now >= target - 2:
            break
        if waited >= reach_minutes * 60:
            set_bed(0)
            log(f"bed did not reach {target} C in {reach_minutes} minutes ({now} C): bed turned off")
            return False
        sleep(poll_seconds)
        waited += poll_seconds
    log(f"bed at {now:.0f} C after {waited // 60} min; holding {protocol.warm_minutes} minutes")
    held = 0
    while held < protocol.warm_minutes * 60:
        sleep(poll_seconds)
        held += poll_seconds
        now = read_bed()
        if now is None or now < target - 2:
            set_bed(0)
            log(f"bed fell to {now} C during the hold (need at least {target - 2} C): bed turned off")
            return False
    log("plate warmed through")
    return True
