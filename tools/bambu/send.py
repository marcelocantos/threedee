#!/usr/bin/env python3
# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

"""Start a print on the X1C over local MQTT from a file already on the SD card.

`ams_mapping` is a 0-based AMS tray id: slot 1 is 0, slot 2 is 1. By default
this refuses to send a .gcode.3mf whose plate gcode has no real `M620 S0A`
(a comment in the header is not enough). Use --check to inspect a file
without sending, or --force to skip that one check.

It also enforces the material's protocol (protocols.py), which --force does
not skip: the slice must carry the protocol's settings, the AMS tray must hold
the slice's material, every --confirm the protocol lists must be given, and
the chamber must be as warm as the protocol requires. When it is not, this
heats the bed and waits for it before starting the print. PLA also warms the
plate (warm_bed, warm_minutes) before the start: the bed is commanded to
55 C, send proceeds once a reading is at least 53 C, and during the following
five minutes a reading under 53 C turns the bed off and the warm-up fails.
That wait is not part of --check.
"""

from __future__ import annotations

import argparse
import json
import ssl
import sys
import time
import zipfile
from pathlib import Path

# Explicit, so the sibling module is found in isolated mode too (-I drops the script's directory).
sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocols  # noqa: E402

AMS_LOAD = "M620 S0A"
# The print command below tells the printer to run this member. --check has to
# read that member and no other: a suffix such as not_plate_1.gcode is a
# different file, and plate_2.gcode is a different plate.
PLATE_GCODE = "Metadata/plate_1.gcode"


def project_file_ack(pr: dict) -> bool:
    """True only for a project_file reply that carries a result.

    The warm-up's gcode_line replies also carry result=SUCCESS. Those are
    not the print starting.
    """
    return pr.get("command") == "project_file" and bool(pr.get("result"))


def plate_gcode_text(path: Path) -> str:
    if path.suffix == ".gcode":
        return path.read_text(errors="replace")
    with zipfile.ZipFile(path) as zf:
        try:
            data = zf.read(PLATE_GCODE)
        except KeyError:
            raise SystemExit(f"no {PLATE_GCODE} in {path}") from None
        return data.decode("utf-8", errors="replace")


def has_ams_load(text: str) -> bool:
    command = AMS_LOAD.split()
    for line in text.splitlines():
        code = line.split(";", 1)[0]
        if code.split(maxsplit=2)[:2] == command:
            return True
    return False


def check_file(path: Path) -> tuple[bool, list[str], dict]:
    """(has the AMS load, protocol problems in the slice, the slice's settings)."""
    text = plate_gcode_text(path)
    ok = has_ams_load(text)
    print(f"{path}: {'found' if ok else 'MISSING'} {AMS_LOAD} in plate gcode")
    settings = protocols.slice_settings(text)
    problems = protocols.slice_problems(settings)
    material = protocols.material_of(settings)
    if not problems:
        state = "proven" if protocols.PROTOCOLS[material].proven else "PROVISIONAL, not yet proven by a finished print"
        print(f"{path}: slice meets the {material} protocol ({state})")
    for problem in problems:
        print(f"{path}: PROTOCOL {problem}")
    return ok, problems, settings


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path, help="local .gcode.3mf to inspect and/or the name already on the SD card")
    p.add_argument(
        "--ams-tray",
        type=int,
        required=True,
        help="0-based AMS tray id (slot 1 = 0, slot 2 = 1)",
    )
    p.add_argument("--remote-name", default=None, help="filename on the SD card (defaults to the local name)")
    p.add_argument("--job-name", default=None, help="subtask_name shown on the printer")
    p.add_argument("--check", action="store_true", help="inspect the file (M620 S0A, material protocol) and exit")
    p.add_argument("--force", action="store_true", help="send even if M620 S0A is missing (the protocol still applies)")
    p.add_argument(
        "--confirm",
        action="append",
        default=[],
        metavar="KEY",
        help="something the material's protocol needs a person to confirm; repeat for each. "
        "Pass a key only after Marcelo has said it is so",
    )
    p.add_argument("--wait", type=int, default=60, help="seconds to wait for a project_file ACK")
    args = p.parse_args(argv)

    if not args.file.is_file():
        print(f"not a file: {args.file} (the material protocol is checked against the local slice)", file=sys.stderr)
        return 1
    ok, problems, settings = check_file(args.file)
    if args.check:
        return 0 if ok and not problems else 1
    if not ok and not args.force:
        print(
            "refusing to send: plate gcode has no M620 S0A "
            "(flatten the full X1C profile, or pass --force)",
            file=sys.stderr,
        )
        return 1
    if problems:
        print("refusing to send: the slice does not meet its material's protocol", file=sys.stderr)
        return 1
    protocol = protocols.PROTOCOLS[protocols.material_of(settings)]
    missing = protocols.missing_confirmations(protocol, args.confirm)
    if missing:
        print(f"refusing to send: the {protocol.material} protocol needs these confirmed first", file=sys.stderr)
        for key, text in missing:
            print(f"  --confirm {key}: {text}", file=sys.stderr)
        return 1

    from creds import AC, IP, SERIAL

    remote = args.remote_name or args.file.name
    job = args.job_name or Path(remote).stem.replace(".gcode", "")
    ack = {}
    last = {}
    report = {}

    def request(client, body):
        return client.publish(f"device/{SERIAL}/request", json.dumps(body))

    def on_connect(client, userdata, flags, rc, properties=None):
        client.subscribe(f"device/{SERIAL}/report")
        request(client, {"pushing": {"sequence_id": "1", "command": "pushall"}})

    def start_print(client):
        cmd = {
            "print": {
                "sequence_id": str(int(time.time())),
                "command": "project_file",
                "param": PLATE_GCODE,
                "url": f"ftp:///{remote}",
                "file": remote,
                "subtask_name": job,
                "project_id": "0",
                "profile_id": "0",
                "task_id": "0",
                "subtask_id": "0",
                "md5": "",
                "use_ams": True,
                "ams_mapping": [args.ams_tray],
                "timelapse": False,
                "bed_leveling": True,
                "flow_cali": False,
                "vibration_cali": False,
                "layer_inspect": True,
                "bed_type": "auto",
            }
        }
        result = request(client, cmd)
        print("published rc", result.rc, "ams_mapping", [args.ams_tray], "file", remote, flush=True)

    def on_message(client, userdata, message):
        payload = json.loads(message.payload)
        pr = payload.get("print", {})
        report.update(pr)
        reading = protocols.chamber_temperature(pr)
        if reading is not None:  # a partial report may leave it out
            chamber["now"] = reading
        if not started:
            return
        if pr.get("command") == "project_file" or "result" in pr or "reason" in pr:
            info = {
                k: pr.get(k)
                for k in ("command", "result", "reason", "sequence_id", "err_code", "error_code")
                if k in pr
            }
            if project_file_ack(pr):
                # Only the reply to project_file says whether the print started. The
                # warm-up's gcode_line replies also carry result=SUCCESS (28 Nov 2026).
                print("ACK", info, flush=True)
                ack.update(pr)
        keys = [
            "gcode_state", "subtask_name", "mc_print_stage", "stg_cur", "mc_percent",
            "layer_num", "total_layer_num", "mc_remaining_time", "print_error", "hms",
            "fail_reason", "bed_temper", "bed_target_temper", "nozzle_temper",
            "nozzle_target_temper",
        ]
        snap = {k: pr.get(k, last.get(k)) for k in keys}
        if pr:
            last.update({k: v for k, v in pr.items() if k in keys})
            if snap != last.get("_snap"):
                last["_snap"] = snap
                print(time.strftime("%H:%M:%S"), snap, flush=True)

    import paho.mqtt.client as mqtt

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set("bblp", AC)
    client.tls_set(cert_reqs=ssl.CERT_NONE)
    client.tls_insecure_set(True)
    client.on_connect = on_connect
    client.on_message = on_message
    started = []
    chamber = {"now": None}
    client.connect(IP, 8883, 30)
    client.loop_start()
    try:
        # The printer as it reports itself: is it free, and does the tray hold this material?
        deadline = time.time() + 25
        while time.time() < deadline and "ams" not in report:
            time.sleep(0.2)
        if "ams" not in report:
            print("refusing to send: no status report from the printer", file=sys.stderr)
            return 1
        found = protocols.printer_problems(protocol, report, args.ams_tray)
        if found:
            for problem in found:
                print(f"refusing to send: {problem}", file=sys.stderr)
            return 1

        def set_bed(celsius):
            request(client, {"print": {"sequence_id": "0", "command": "gcode_line", "param": f"M140 S{celsius}\n"}})

        def log(text):
            print(time.strftime("%H:%M:%S"), text, flush=True)

        for line in protocols.ams_humidity(report):
            log(line)
        log(f"chamber {chamber['now']} C, bed {report.get('bed_temper')} C before the start")
        warm = protocols.soak(protocol, lambda: chamber["now"], set_bed, time.sleep, log)
        if not warm:
            print(f"refusing to send: the chamber is not warm enough for {protocol.material}", file=sys.stderr)
            return 1
        warmed = protocols.warm_plate(protocol, lambda: report.get("bed_temper"), set_bed, time.sleep, log)
        if not warmed:
            print(f"refusing to send: the bed did not warm up for {protocol.material}", file=sys.stderr)
            return 1

        started.append(True)
        start_print(client)
        deadline = time.time() + args.wait
        while time.time() < deadline:
            if project_file_ack(ack):
                break
            time.sleep(0.2)
    finally:
        client.loop_stop()

    result = ack.get("result")
    print("done result", result, "reason", ack.get("reason"), "err", ack.get("err_code") or ack.get("error_code"))
    if result and result != "SUCCESS":
        return 1
    if not result:
        print("no project_file ACK before timeout", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
