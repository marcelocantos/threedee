# State machines lens

Date: 2026-12-06. Lens: state-machines, version 1. Mode: analysis (no `--apply`).

Product kind: a CAD repo of one-shot part generators, plus LAN CLIs that
watch and start prints on a Bambu Lab X1 Carbon. The lens applies to
those CLIs. The generators are pure constructions with no lifecycle;
they are listed under "Seen, not examined" and were not measured.

Measurement override for this pass: reading only. No build, no tests,
no servers. Every number below is "by reading", with file and line.
There is no run-to-run spread. Structural checks are exact, so a
ratchet tolerance is zero mismatches against the table, not a noise
band.

## Baseline

### Lifecycles

| Entity | Where the state lives | Worth a candidate? |
|---|---|---|
| Print watcher | `got` dict and `terminal` pair in `tools/bambu/monitor.py` | Yes |
| Print start (slice gate, chamber soak, plate warm, `project_file`) | Locals and flags in `tools/bambu/send.py`, stepped by `tools/bambu/protocols.py` | Yes |
| Chamber light command | `ack` dict in `tools/bambu/light.py` | Reported only (wire protocol) |
| Status query | `got` dict in `tools/bambu/status.py` | No (one-shot wait) |
| FTPS upload | `ftplib` session in `tools/bambu/ftp.py` | Reported only (credentials, TLS) |
| As-cut publish | `backups` and `published_new` lists in `projects/ascut/ascut.py` | No (one-shot, with rollback) |

### Print watcher

State-bearing fields, by reading `tools/bambu/monitor.py`:

| Field | Line | What it holds |
|---|---|---|
| `got` | 54 | Merged printer report. The decision key is `gcode_state`, an unconstrained string, or absent |
| `terminal` | 55 | `None`, or `(state, time.time())` when that state is in `TERMINAL` (line 24: `FINISH`, `FAILED`) |
| `start` | 109 | Deadline anchor (`--max-hours`) |
| `last_periodic` | 110 | Last status-line time. Logging cadence, not the exit decision |

`TERMINAL` is the only named set. The printer strings this repo mentions
are `IDLE`, `RUNNING`, `PREPARE`, `PAUSE`, `SLICING`, `FINISH`, `FAILED`
(`tools/bambu/protocols.py:26`, `tools/bambu/test_reporting.py:75-93`).
The watcher accepts any other string as non-terminal.

Mutation sites, by reading:

| Field | Writes | Reads that decide |
|---|---|---|
| `got` | 1: `got.update` at line 94 | 89-90 (previous state), 115 (`got` truth), 118 (`hms`) |
| `terminal` | 1: assignment at line 93, inside `on_message` (84-94) | 121-126 (hold check) |
| `start` | 1: line 109 | 113, 127 |
| `last_periodic` | 2: lines 110 and 117 | 115 |

Both decision fields are written only from the MQTT callback. Nothing
else assigns them. `client.loop_start()` (line 107) starts a
`threading.Thread` running `_thread_main` (installed paho
`client.py:2336-2349` and `:4476`, read from
`~/.py/lib/python3.13/site-packages/paho/mqtt/client.py`, not executed).
The `while` loop (113-132) reads `got` and `terminal` on the caller.
No `Lock` in `tools/bambu/` (search of `tools/bambu/*.py`).

Representable vs legal, over the seven named printer strings × the
three terminal tags `{None, FINISH, FAILED}` = 21 combinations, plus
absent × `None`. The one writer keeps the tag in step with membership
of `gcode_state` in `TERMINAL`, so the reachable decision classes are
4: absent, non-terminal, finish-pending, failed-pending. Consistent
named combinations are 7 (five non-terminals × `None`, plus each
terminal with its own tag). The other 14 named combinations are
representable in the two variables and not produced by line 93.
Exit classes on top of that: held `FINISH` → 0 (line 126), held
`FAILED` → 1 (line 126), deadline → 1 (line 140). A deadline is not a
held finish (comment at 139).

Transition coverage, by reading `tools/bambu/test_reporting.py` only.
Discretize the decision state as `{absent, non_terminal,
finish_pending, failed_pending}` and the event as `{report_absent,
report_other, report_finish, report_failed, tick_under_hold,
tick_hold, tick_deadline}`: 4 × 7 = 28 cells. The fake clock in the
fixture (`test_reporting.py:60-70`) advances one second per `sleep`,
so a short `--max-hours` still takes the under-hold branch before the
deadline.

Exercised (14):

| Cell | Test, by reading |
|---|---|
| absent → `report_failed` / `report_finish` / `report_other` | 75-85 (`FAILED`, `FINISH`); 149-155 `still-running` (`RUNNING`) |
| `failed_pending` + `tick_hold` → exit 1 | 75-85, `hold` 2 |
| `finish_pending` + `tick_hold` → exit 0 | 75-85 |
| `failed_pending` / `finish_pending` + `tick_under_hold`, then `tick_deadline` → exit 1 | 144-145, hold `100000`, `max-hours` 0.001 |
| `non_terminal` + `tick_under_hold`, then `tick_deadline` → exit 1 | 143 |
| `failed_pending` → `report_finish` | 198 |
| `finish_pending` → `report_other` → `report_finish` | 199 |
| that new finish then `tick_hold` → exit 0 | 200, limit 8, hold 3 |

Assertions are the exit code, cleanup, and one log line (82). No test
asserts the intermediate `terminal` value. The other 14 cells, as a
partition: `report_absent` from all 4 states (4); a same-class repeat
from `non_terminal`, `finish_pending`, and `failed_pending` (3);
`non_terminal` → `report_failed` (1); `finish_pending` →
`report_failed` (1); `failed_pending` → `report_other` (1); `tick_hold`
from `absent` and from `non_terminal` (2); `tick_under_hold` and
`tick_deadline` from `absent` (2). `IDLE`, `PREPARE`, `PAUSE`, and
`SLICING` never appear as watcher inputs; only `RUNNING` stands in
for non-terminal.

Lifecycle bug history, `git log` by reading:

| Commit | What it changed |
|---|---|
| `a738b58` | Held `FAILED` and missing replies become exit status. Before this, the outcome was not the exit code |
| `bd2a27f` | Falling out of the loop returned 0, including a timeout while `RUNNING` and a terminal state that had not been held. Deadline is now exit 1 (line 140) |
| `7ed7be5` | Time spent in `FAILED`, or a `RUNNING` report between status lines, still counted toward a held `FINISH`. The hold is now reset on every state change (lines 90-93), separate from the log interval |

Three fixes on one lifecycle. The second and third each tightened the
same `(state, timestamp)` pair. That is the "another flag" history.

### Print start

`tools/bambu/send.py` `main` (89-273) is a step-by-step plan, not a
stored machine. By reading, the order is: file exists (113) → plate
gcode and slice protocol (116) → `--check` exit (117) → `M620 S0A`
unless `--force` (119) → slice problems (126) → confirmations (130) →
MQTT connect (222) → wait up to 25 s for `ams` (226-228) →
`printer_problems` (232) → `soak` (247) → `warm_plate` (251) →
`started.append(True)` then `project_file` (256-257) → wait `--wait`
seconds for that ack (258-262). Twelve return sites: 115, 118, 125,
128, 135, 231, 236, 250, 254, 269, 271, 273.

State-bearing fields, by reading `send.py`:

| Field | Line | Writes |
|---|---|---|
| `ack` | 141 | 1: `ack.update` at 198, and only after `started` is truthy (186-187) |
| `report` | 143 | 1: `report.update` at 182 |
| `last` | 142 | 2: `last.update` at 207, `last["_snap"]` at 209 |
| `started` | 220 | 1: `append(True)` at 256. A list used as a boolean. Never cleared |
| `chamber` | 221 | 1: `chamber["now"]` at 185 |

`project_file_ack` (44-50) is the wire-protocol predicate: a
`gcode_line` reply with `result=SUCCESS` is not the print starting.
Reported below, not proposed for change.

Soak (`protocols.py:179-208`) and plate warm (`211-242`) keep their
phase in locals (`waited`, `held`), not in a field the next run can
see. Outcomes by reading:

| Function | Outcome | Bed effect | Test |
|---|---|---|---|
| `soak` | no `min_chamber` | none | `test_protocols.py:148-149` (PLA) |
| `soak` | no chamber reading | none, False | 129-130 |
| `soak` | already warm | none, True | 112-113 |
| `soak` | reached while heating | bed left at `soak_bed` (100) | 116-119; success returns at 201-203 with no `set_bed` |
| `soak` | gave up | `set_bed(0)` at 206 | 122-126 |
| `warm_plate` | no `warm_bed` or `warm_minutes` ≤ 0 | none | 220-221 (ASA) |
| `warm_plate` | reached and held | bed left at `warm_bed` | 185-191; slept `2*15 + 5*60` |
| `warm_plate` | not reached in `reach_minutes` (10) | `set_bed(0)` at 226 | 194-197 and 200-211 |
| `warm_plate` | fell below `target - 2` during the hold | `set_bed(0)` at 238 | 214-217 |

A `None` reading in the middle of either loop is untested. Soak treats
it as "not warm yet" (201). Warm treats it as failure (223, 237).

Cleanup is different at each failure, by reading: soak timeout turns
the bed off; soak success leaves it at 100 °C; warm failure turns it
off; warm success leaves it at 55 °C; a kill of the process runs
`loop_stop` in `finally` (263-264) and does not turn the bed off; an
ack timeout after `project_file` (270-271) returns 1 and does not
cancel the job. The next invocation starts again at the file check
with empty memory, so a half-finished warm is not a phase to resume.

`printer_problems` (`protocols.py:127-145`) is a predicate, not a
stored lifecycle. `BUSY_STATES` has 4 names (line 26). The test
(`test_protocols.py:89-102`) covers `RUNNING` only, plus idle-ready,
wrong material, empty tray, and missing tray. Absent `gcode_state` is
not busy: the `if state in BUSY_STATES` test fails open (130-132).
`FINISH` and `FAILED` are also outside `BUSY_STATES`, so a printer
reporting them is treated as free. Neither is tested.

`send.main`'s MQTT phase has no test. By reading `test_send.py` and
`test_protocols.py`: `--check`, the `M620` scan, slice problems,
confirmations, and `project_file_ack` are covered (`test_send.py:75-81`,
`test_protocols.py:69-80`). No test calls `send.main` through soak,
warm, and the ack wait. Isolated `-I -S` runs exit before MQTT.

Lifecycle bug history, by reading `git log`:

| Commit | What it changed |
|---|---|
| `c1c9e1f` | Introduced the protocol gate and `soak` |
| `18e60c7` | PLA plate warm before start; `project_file` distinguished from `gcode_line` SUCCESS |
| `5900463` | The hold slept five minutes after one good reading. A later cold reading now fails the warm and turns the bed off. Same commit stopped treating a `gcode_line` success as the print ack |
| `83e522f` | Doc-only: the PLA warm description matched the hold |

Two behaviour fixes (`18e60c7`, `5900463`) on the same plan, both about
a step's success being the wrong event.

### Chamber light (reported, not a candidate)

`tools/bambu/light.py` waits on one `ack` dict (line 26), written once
at line 55, and only when `command == "ledctrl"` and `result` is
present (49). Exit 1 unless that result case-folds to `success`
(72-74). By reading `test_reporting.py:110-176`, the tests cover
missing ack, `SUCCESS`, `FAILED`, a `ledctrl` with no result, a
different command's success, and a failed `ledctrl` followed by that
other success. Bug history: `95568cd` (a `FAILED` result exited 0),
`9d6b1bb` (an empty ack, or any `system` result, counted as success).
This is the printer's `ledctrl` wire reply. No change is proposed.

### Not findings

Status (`tools/bambu/status.py:19-77`) waits until `ams` is in `got` or
25 s pass (49-51), then returns 0 if `got` is non-empty (77). One
dict, one wait. Tests at `test_reporting.py:88-107`. A report without
`ams` still counts as success after the deadline. A linear query.

FTPS (`tools/bambu/ftp.py:41-62`) connects, stores or lists, quits.
The operator reruns it. Framework-owned transfer.

As-cut publish (`projects/ascut/ascut.py:55-91`) stages a directory,
then installs or puts the previous files back. `backups` and
`published_new` describe that one attempt. It is a one-shot with
rollback, rerun from the start by the operator, not a standing
lifecycle.

The print procedure in `AGENTS.md` ("How a part gets made") is a list
the operator walks, with an explicit yes before a start. The operator
is the reconciler.

## Security-sensitive (reported, not proposed)

By reading, these talk to the printer and handle the access code:

- MQTT username `bblp`, `ssl.CERT_NONE`, `tls_insecure_set(True)`:
  `monitor.py:99-103`, `status.py:40-43`, `light.py:57-60`,
  `send.py:214-217`.
- Implicit FTPS, `CERT_NONE`, login `bblp`: `ftp.py:23-26`, `ftp.py:49`.
- Access code loaded at runtime from `creds.py`. `monitor.py` redacts
  it in log lines (31-38). `snap.py` redacts ffmpeg output (27-34).
- Command vocabulary on the wire: `pushall`, `project_file`,
  `gcode_line`, `ledctrl`. Ack matching for `project_file` and
  `ledctrl` is already pinned by tests. Not a change proposal.

## Seen, not examined

Part generators under `projects/` (build123d scripts, no session
state). Preset flattening and include-cycle refusal in
`tools/bambu/flatten.py` (a pure transform; `test_flatten.py`).
Cabinet and haberdasher motion samples (geometry parameters, not a
product lifecycle). `snap.py` grabs one frame.

## Targets to file

Filed below. The analysis pass itself did not call bullseye write
tools. The ratchet was filed first. Each later target depends on it.
Acceptance numbers are the by-reading baseline above; the direction
is fewer implicit transitions and fewer untested cells, without new
transitions unless the target says the owner decides.

### Ratchet

Name: Print-watcher and warm-up transitions are characterised in the standing test gate.

Mechanical. The repository's Makefile runs geometry export,
`geometry-check`, and `ascut-oracle` (`Makefile:60-68`). It does not
run `tools/bambu/test_reporting.py` or `tools/bambu/test_protocols.py`.

Acceptance: a table test lists every cell of the 4 × 7 watcher grid
above and asserts today's next state and exit, including the 14 cells
no test reaches. Soak and `warm_plate` each gain a row for a `None`
reading mid-loop, asserting today's bed commands (soak keeps waiting;
warm fails and turns the bed off). A `make` target the standing gate
runs executes those modules. Tolerance is zero mismatches. The table
is the characterisation of current behaviour, so a later rewrite has
to reproduce it or change it on purpose.

### Watcher transition table

Mechanical.

The exit decision is split across `on_message` (`monitor.py:89-94`)
and the loop (`121-126`, `140`), with no function of `(state, event)`.
Three watcher fixes (`a738b58`, `bd2a27f`, `7ed7be5`) landed on that
split. 14 of 28 cells are untested.

Acceptance: a pure function `(state, event) → (state, effects)`
implements the same 28 results the ratchet recorded, and `main` only
turns MQTT payloads into events and runs the effects. No new
transition. `git diff` of the ratchet output is empty apart from the
move. Owner-visible exits for held `FINISH`, held `FAILED`, and
deadline stay 0, 1, and 1.

### Print-start phase is stored and one step is idempotent

Design. Owner decision required.

`send.py` performs soak, then warm, then `project_file`, and keeps
the phase in locals and in the `started` list (`send.py:220`,
`256`). A kill leaves the bed at `soak_bed` or `warm_bed`
(`protocols.py:201-203`, `242`). An ack timeout does not record
whether `project_file` was published (`send.py:270-271`). Evidence:
`5900463` (the hold did not re-read the bed), `18e60c7` (a warm-up
reply looked like the start ack).

Acceptance: the owner chooses. If yes, desired phase is stored, one
run takes one idempotent step, and a rerun after a killed soak or
warm turns the bed off or continues from the stored phase rather
than depending on process memory. A test kills each of soak, warm,
and the ack wait and asserts that rerun. Wire-protocol bytes
(`project_file`, `gcode_line`) stay as they are. If the owner says
no, the plan stays and the ratchet still guards it.

### An unknown printer state does not count as free

Design. Owner decision required.

`printer_problems` refuses only the four `BUSY_STATES`
(`protocols.py:26`, `130-132`). Absent `gcode_state`, `FINISH`,
`FAILED`, and any other string are free. The test covers `RUNNING`
and `IDLE` only (`test_protocols.py:89-102`).

Acceptance: the owner chooses which strings may start a print. The
ratchet records today's answers first, including absent, `FINISH`,
`FAILED`, `PREPARE`, `PAUSE`, and `SLICING`. A behaviour change is a
separate edit the owner accepts, with the table updated in the same
change. No change to MQTT payloads.

### One owner for the watcher fields

Design. Owner decision required.

`loop_start` (monitor.py:107) starts paho's network thread
(`client.py:2349`, as cited above) which delivers `on_message`
(84-94), while the loop reads `terminal` and `got` (115-126). No
lock in `tools/bambu/`. No race fix shows up in `git log` for this
lifecycle. The hazard is the lost-update shape, not a recorded
incident.

Acceptance: the owner chooses a single owner (one thread applies
events) or a versioned update. The ratchet's 28 cells stay the
same. A test that delivers a report during the hold check is the
pin. Not a rewrite of the printer protocol.

## Filed

- 🎯T80 mechanical ratchet. Print-watcher and warm-up transitions are characterised in the standing test gate.
- 🎯T81 mechanical, depends on 🎯T80. The watcher transition table is a pure function of state and event. Exit outcomes already required by achieved 🎯T25 and 🎯T39; not refiled.
- 🎯T82 design, depends on 🎯T80. Print-start phase is stored and one step is idempotent. Protocol gate remains converging 🎯T47; warm re-read remains achieved 🎯T75; neither refiled.
- 🎯T83 design, depends on 🎯T80. An unknown printer state does not count as free. 🎯T47 does not name which `gcode_state` strings count as free.
- 🎯T84 design, depends on 🎯T80. The watcher fields have one owner. 🎯T25 and 🎯T39 do not assign that owner.
