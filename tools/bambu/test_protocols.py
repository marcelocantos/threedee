# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Material protocols: every refusal, without touching the printer."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import protocols

HERE = Path(__file__).parent
SENDER = HERE / "send.py"
FLATTENER = HERE / "flatten.py"
LOAD = "M620 S0A\n"
ASA_OK = "; filament_type = ASA\n; brim_type = outer_only\n; brim_width = 5\n"


def _send(path, *args):
    # Isolated mode: no site packages and no credentials, so nothing here can reach the printer.
    return subprocess.run(
        [sys.executable, "-I", "-S", str(SENDER), str(path), "--ams-tray", "3", *args],
        check=False,
        capture_output=True,
        text=True,
    )


def _report(tray_type="ASA", state="IDLE", chamber=None):
    report = {"gcode_state": state, "ams": {"ams": [{"id": "0", "tray": [{"id": "3", "tray_type": tray_type}]}]}}
    if chamber is not None:
        report["chamber_temper"] = chamber
    return report


def test_settings_are_read_from_the_slicer_comments():
    text = '; filament_type = ASA\n; brim_width = 5\n; filament_settings_id = "Bambu ASA"\nG1 X1 ; x = 3\n; a sentence = no\n'
    assert protocols.slice_settings(text) == {"filament_type": "ASA", "brim_width": "5", "filament_settings_id": "Bambu ASA"}


@pytest.mark.parametrize(
    "header, expected",
    [
        ("; filament_type = PLA\n", None),
        (ASA_OK, None),
        ("", "names no filament_type"),
        ("; filament_type = PAHT-CF\n", "no protocol for PAHT-CF"),
        ("; filament_type = ASA;PLA\n", "mixes materials"),
        ("; filament_type = ASA\n; brim_type = auto_brim\n; brim_width = 5\n", "brim_type = outer_only"),
        ("; filament_type = ASA\n; brim_type = outer_only\n", "brim_width = 5"),
    ],
    ids=["pla", "asa", "no-material", "no-protocol", "mixed", "asa-auto-brim", "asa-no-brim-width"],
)
def test_slice_must_meet_its_material_protocol(tmp_path, header, expected):
    problems = protocols.slice_problems(protocols.slice_settings(header))
    assert (not problems) if expected is None else any(expected in p for p in problems), problems

    path = tmp_path / "part.gcode"
    path.write_text(header + LOAD)
    completed = _send(path, "--check")
    assert completed.returncode == (0 if expected is None else 1), completed.stdout + completed.stderr
    if expected:
        assert expected in completed.stdout


def test_send_refuses_until_every_confirmation_is_given(tmp_path):
    path = tmp_path / "part.gcode"
    path.write_text(ASA_OK + LOAD)
    wanted = list(protocols.PROTOCOLS["ASA"].confirm)
    assert len(wanted) > 1

    some = [arg for key in wanted[:-1] for arg in ("--confirm", key)]
    completed = _send(path, *some)

    assert completed.returncode == 1
    assert f"--confirm {wanted[-1]}" in completed.stderr
    assert all(f"--confirm {key}:" not in completed.stderr for key in wanted[:-1])


def test_send_needs_the_local_slice(tmp_path):
    completed = _send(tmp_path / "only-on-the-card.gcode.3mf")
    assert completed.returncode == 1
    assert "not a file" in completed.stderr


@pytest.mark.parametrize(
    "report, expected",
    [
        (_report(), None),
        (_report(tray_type="PLA"), "holds PLA"),
        (_report(tray_type=""), "holds nothing"),
        (_report(state="RUNNING"), "busy"),
        ({"gcode_state": "IDLE", "ams": {"ams": []}}, "no AMS tray 3"),
    ],
    ids=["ready", "wrong-material", "empty-tray", "busy", "no-tray"],
)
def test_printer_must_be_free_and_hold_the_material(report, expected):
    problems = protocols.printer_problems(protocols.PROTOCOLS["ASA"], report, 3)
    assert (not problems) if expected is None else any(expected in p for p in problems), problems


def _soak(readings):
    readings = iter(readings)
    bed, log = [], []
    result = protocols.soak(protocols.PROTOCOLS["ASA"], lambda: next(readings), bed.append, lambda s: None, log.append)
    return result, bed, log


def test_soak_is_skipped_when_the_chamber_is_already_warm():
    assert _soak([47.0]) == (True, [], ["chamber 47 C, at or above the ASA minimum of 45 C"])


def test_soak_heats_the_bed_and_waits_for_the_chamber():
    result, bed, _ = _soak([22.0, 30.0, 38.0, 44.0, 45.0])
    assert result is True
    assert bed == [100]


def test_soak_gives_up_and_turns_the_bed_off():
    result, bed, log = _soak([22.0] + [30.0] * 1000)
    assert result is False
    assert bed == [100, 0]
    assert "did not reach 45 C in 60 minutes" in log[-1]


def test_soak_refuses_a_printer_with_no_chamber_reading():
    assert _soak([None])[:2] == (False, [])


@pytest.mark.parametrize(
    "report, expected",
    [
        ({"chamber_temper": 41}, 41.0),
        ({"device": {"ctc": {"info": {"temp": 40}}}}, 40.0),
        ({"device": {"ctc": {"info": {"temp": (60 << 16) | 43}}}}, 43.0),
        ({"device": {"bed": {}}}, None),
        ({}, None),
    ],
    ids=["old-field", "device-ctc", "packed-with-target", "partial-report", "absent"],
)
def test_chamber_temperature_is_found_wherever_the_firmware_puts_it(report, expected):
    assert protocols.chamber_temperature(report) == expected


def test_pla_needs_no_soak():
    assert protocols.soak(protocols.PROTOCOLS["PLA"], lambda: 1 / 0, None, None, None) is True


def test_flatten_applies_the_protocol_to_the_process(tmp_path):
    root = tmp_path / "presets"
    records = {
        "machine/main.json": {"name": "Printer", "machine_start_gcode": "M620 S[initial_no_support_extruder]A"},
        "process/main.json": {"name": "Process", "brim_type": "auto_brim"},
        "filament/main.json": {"name": "Filament", "filament_type": ["ASA"]},
    }
    for relative, data in records.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
    out = tmp_path / "out"

    completed = subprocess.run(
        [sys.executable, str(FLATTENER), "--presets", str(root), "--out-dir", str(out),
         "--machine", "Printer", "--process", "Process", "--filament", "Filament"],
        check=False, capture_output=True, text=True,
    )

    assert completed.returncode == 0, completed.stderr
    process = json.loads((out / "process.json").read_text())
    assert {k: process[k] for k in ("brim_type", "brim_width")} == {"brim_type": "outer_only", "brim_width": "5"}


def _warm(readings, protocol=None):
    readings = iter(readings)
    bed, log, slept = [], [], []
    result = protocols.warm_plate(
        protocol or protocols.PROTOCOLS["PLA"], lambda: next(readings), bed.append, slept.append, log.append
    )
    return result, bed, sum(slept)


def test_pla_warms_the_plate_and_holds_it():
    # The hold re-reads the bed every poll. Those samples stay at the
    # ready threshold so the locked sleep total does not change.
    result, bed, slept = _warm([25.0, 40.0, 53.0] + [53.0] * 20)
    assert result is True
    assert bed == [55]
    assert slept == 2 * 15 + 5 * 60


def test_warm_plate_gives_up_when_the_bed_does_not_heat():
    result, bed, _ = _warm([25.0] * 1000)
    assert result is False
    assert bed == [55, 0]


def test_warm_plate_does_not_accept_a_bed_twelve_degrees_low():
    # 43 is twelve below 55. Ready is target - 2, which is 53.
    result, bed, slept = _warm([25.0] + [43.0] * 1000)
    assert result is False
    assert bed == [55, 0]
    assert slept == 10 * 60


def test_warm_plate_give_up_takes_the_ten_minutes():
    result, bed, slept = _warm([25.0] * 1000)
    assert result is False and bed == [55, 0]
    assert slept == 10 * 60


def test_the_hold_drops_if_the_bed_falls():
    result, bed, _slept = _warm([55.0] + [40.0] * 30)
    assert result is False
    assert bed == [55, 0]


def test_warm_plate_is_skipped_without_a_warm_bed():
    assert _warm([], protocols.PROTOCOLS["ASA"]) == (True, [], 0)
