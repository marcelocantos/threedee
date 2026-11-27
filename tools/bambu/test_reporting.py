# Copyright 2026 Marcelo Cantos
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest


@pytest.fixture
def bambu_command(monkeypatch):
    """Load a command with fake credentials, MQTT transport and clock."""
    def load(command, *reports):
        class Client:
            def __init__(self, *_):
                self.stopped = False

            def username_pw_set(self, *args):
                pass

            def tls_set(self, **kwargs):
                pass

            def tls_insecure_set(self, *args):
                pass

            def connect(self, *args):
                pass

            def subscribe(self, *args):
                pass

            def publish(self, *args):
                return SimpleNamespace(rc=0)

            def loop_start(self):
                self.on_connect(self, None, None, 0)
                for report in reports:
                    self.on_message(self, None, SimpleNamespace(payload=json.dumps(report)))

            def loop_stop(self):
                self.stopped = True

        client = Client()
        paho = ModuleType("paho")
        paho.mqtt = ModuleType("paho.mqtt")
        mqtt = paho.mqtt.client = ModuleType("paho.mqtt.client")
        mqtt.Client = lambda _version: client
        mqtt.CallbackAPIVersion = SimpleNamespace(VERSION2=2)
        for module in (paho, paho.mqtt, mqtt):
            monkeypatch.setitem(sys.modules, module.__name__, module)
        monkeypatch.setitem(
            sys.modules, "creds", SimpleNamespace(AC="fake-access", IP="127.0.0.1", SERIAL="fake-serial")
        )

        now = 10_000.0

        def advance(seconds):
            nonlocal now
            now += seconds

        spec = importlib.util.spec_from_file_location(command, Path(__file__).with_name(f"{command}.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.time = SimpleNamespace(time=lambda: now, sleep=advance)
        return module, client

    return load


@pytest.mark.parametrize("state, expected", [("FAILED", 1), ("FINISH", 0)])
def test_monitor_returns_held_print_outcome(bambu_command, capsys, state, expected):
    monitor, client = bambu_command("monitor", {"print": {"gcode_state": state, "mc_percent": 12}})

    code = monitor.main(["--interval", "0", "--hold", "2", "--max-hours", "0.02"])

    output = capsys.readouterr().out
    assert f"terminal state {state} held; exiting" in output
    assert "monitor stopped" in output
    assert client.stopped
    assert code == expected


@pytest.mark.parametrize(
    "report, expected, state",
    [
        ({}, 1, None),
        ({"print": {"gcode_state": "IDLE"}}, 0, "IDLE"),
        ({"print": {"gcode_state": "RUNNING", "ams": {"tray_now": "0"}}}, 0, "RUNNING"),
    ],
    ids=["no-print-report", "report-without-ams", "report-with-ams"],
)
def test_status_returns_failure_without_a_print_report(bambu_command, capsys, report, expected, state):
    reports = (report,) if report else ()
    status, client = bambu_command("status", *reports)

    code = status.main([])

    output = capsys.readouterr().out
    assert f"'gcode_state': {state!r}" in output
    assert "vt_tray " in output
    assert client.stopped
    assert code == expected


@pytest.mark.parametrize("acknowledged", [False, True], ids=["missing-ack", "received-ack"])
def test_light_returns_failure_without_an_ack(bambu_command, capsys, acknowledged):
    reports = ({"system": {"command": "ledctrl", "result": "success"}},) if acknowledged else ()
    light, client = bambu_command("light", *reports)

    code = light.main(["on", "--wait", "1"])

    output = capsys.readouterr().out
    assert "published ledctrl rc 0 mode on" in output
    assert ("ACK " in output) == acknowledged
    assert output.endswith("done\n")
    assert client.stopped
    assert code == (0 if acknowledged else 1)


@pytest.mark.parametrize("result, expected", [("FAILED", 1), ("SUCCESS", 0)])
def test_light_returns_the_acknowledged_result(bambu_command, capsys, result, expected):
    reason = "light command rejected" if expected else ""
    report = {"system": {"command": "ledctrl", "result": result, "reason": reason}}
    light, client = bambu_command("light", report)

    code = light.main(["off", "--wait", "1"])

    output = capsys.readouterr().out
    assert f"ACK {{'command': 'ledctrl', 'result': {result!r}, 'reason': {reason!r}" in output
    assert output.endswith("done\n")
    assert client.stopped
    assert code == expected


@pytest.mark.parametrize(
    "state, hold, hours",
    [
        ("RUNNING", "2", "0.02"),
        ("FAILED", "100000", "0.001"),
        ("FINISH", "100000", "0.001"),
    ],
    ids=["still-running", "failure-not-held", "finish-not-held"],
)
def test_monitor_timeout_is_not_a_finished_print(bambu_command, state, hold, hours):
    monitor, client = bambu_command("monitor", {"print": {"gcode_state": state}})

    code = monitor.main(["--interval", "0", "--hold", hold, "--max-hours", hours])

    assert client.stopped
    assert code == 1


@pytest.mark.parametrize(
    "reports",
    [
        ({"system": {"command": "ledctrl"}},),
        ({"system": {"command": "get_version", "result": "success"}},),
        (
            {"system": {"command": "ledctrl", "result": "failed"}},
            {"system": {"command": "get_version", "result": "success"}},
        ),
    ],
    ids=["ledctrl-without-result", "other-command-success", "failed-ledctrl-then-other-success"],
)
def test_light_ignores_an_ack_that_is_not_a_ledctrl_result(bambu_command, reports):
    light, client = bambu_command("light", *reports)

    code = light.main(["on", "--wait", "15"])

    assert client.stopped
    assert code == 1


@pytest.mark.parametrize(
    "instant, expected",
    [
        (datetime(2026, 4, 4, 15, 59, 59, tzinfo=timezone.utc), "2026-04-05 02:59:59 AEDT"),
        (datetime(2026, 4, 4, 16, 0, 0, tzinfo=timezone.utc), "2026-04-05 02:00:00 AEST"),
    ],
    ids=["before-fall-back", "after-fall-back"],
)
def test_monitor_timestamp_uses_the_zone_at_the_instant(bambu_command, monkeypatch, instant, expected):
    monitor, _ = bambu_command("monitor")
    clock = SimpleNamespace(now=instant.astimezone)
    monkeypatch.setattr(monitor, "datetime", clock)

    assert monitor.ts() == expected


@pytest.mark.parametrize(
    "initial, interval, transitions, limit, expected",
    [
        ("FAILED", "0", [(2, "FINISH")], 4, 1),
        ("FINISH", "60", [(1, "RUNNING"), (2, "FINISH")], 4, 1),
        ("FAILED", "0", [(2, "FINISH")], 8, 0),
    ],
    ids=["failure-time-is-not-finish-time", "restart-between-status-lines", "new-finish-held"],
)
def test_monitor_holds_the_current_terminal_state(
    bambu_command, initial, interval, transitions, limit, expected
):
    monitor, client = bambu_command("monitor", {"print": {"gcode_state": initial}})
    clock = monitor.time
    start = clock.time()
    pending = list(transitions)

    def advance(seconds):
        clock.sleep(seconds)
        while pending and clock.time() - start >= pending[0][0]:
            _, state = pending.pop(0)
            client.on_message(
                client, None,
                SimpleNamespace(payload=json.dumps({"print": {"gcode_state": state}})),
            )

    monitor.time = SimpleNamespace(time=clock.time, sleep=advance)
    result = monitor.main([
        "--interval", interval, "--hold", "3", "--max-hours", str(limit / 3600),
    ])

    assert client.stopped
    assert result == expected
    if result == 0:
        assert clock.time() - start >= transitions[-1][0] + 3
