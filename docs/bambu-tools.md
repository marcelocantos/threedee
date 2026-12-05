# Bambu LAN tools

Scripts under `tools/bambu/` talk to the X1 Carbon on the local network.
They do not go through Bambu's cloud. The printer must be in LAN Only
mode with Developer Mode on.

How a print is approved, which profile to use, and the printer's physical
facts are in [printing.md](printing.md). This file is the tools, the
APIs they call, and the slice recipe.

## Credentials and addressing

`tools/bambu/creds.py` reads, at runtime, from

```
~/Library/Application Support/BambuStudio/BambuStudio.conf
```

User is `bblp`. The access code and serial number also live there. Never
print, echo, hard-code, or commit them. Do not pass them on a command
line that might land in shell history with a visible value.

The LAN IP is **not** in that config in LAN Only mode. Set `BAMBU_IP`,
or write a gitignored `tools/bambu/ip.local` (see
`tools/bambu/ip.local.example`, which records `192.168.1.138`).

`.gitignore` already ignores `tools/bambu/ip.local` and
`tools/bambu/*.json` (flattened presets belong there, not in git).

## Which Python

`send.py`, `status.py`, `monitor.py`, and `light.py` need `paho-mqtt`,
which is listed in `tools/bambu/requirements.txt` (`paho-mqtt>=2.0`) and
is installed in `~/.py`, not in the worktree `.venv`. Run them as:

```sh
~/.py/bin/python tools/bambu/send.py --check --ams-tray 0 path.gcode.3mf
```

`flatten.py` and `ftp.py` do not need MQTT and can run under
`uv run --frozen --offline`. See [libraries.md](libraries.md).

## The scripts

All of these are run from the repo root. `--help` is accurate; this
section is a map, not a substitute for it.

- **`flatten.py`** — Flatten Studio system presets, resolving both
  `inherits` and `include`, with Studio's merge order: inherited parent
  (fully flattened), then include templates in list order, then the
  preset's own keys. Templates are looked up by name in the same
  subtree first, then across machine / process / filament. Defaults:
  X1C 0.4 nozzle, `0.20mm Standard @BBL X1C`, `Bambu PLA Basic @BBL X1C`.
  Useful flags: `--process`, `--filament`, `--filament-map` (0-based
  AMS tray for sliced filament 0), `--filament-colour` (for example
  `#00AE42`), `--bed-type`, `--printer-model-id` (the CLI often leaves
  this blank), `--out-dir`, `--presets`.
- **`ftp.py`** — Upload or list files on the SD card over FTPS implicit
  TLS, port 990.
- **`send.py`** — Start a print over local MQTT from a `.gcode.3mf`
  already on the card. Required: `--ams-tray` (0-based; slot 1 is 0).
  Optional: `--remote-name`, `--job-name`, `--wait`. `--check` inspects
  a local file for a real uncommented `M620 S0A` in
  `Metadata/plate_1.gcode` and exits without sending. `--force` skips
  that check; do not use it unless asked. By default a send is refused
  if the check fails. A comment in the header is not enough. It also
  enforces the material's protocol (`protocols.py`, described in
  [printing.md](printing.md#material-protocols)): `--check` covers the
  slice, and a send also checks the AMS tray's material, needs each
  `--confirm KEY` the protocol lists, warms the chamber first when the
  protocol sets a minimum, and for PLA also warms the plate (`warm_bed`,
  `warm_minutes`) before the start. That plate wait is not part of
  `--check`. The file must be local: a name that is only on the card is
  refused.
- **`protocols.py`** — The material protocols themselves, and the
  checks `flatten.py` and `send.py` call. Standard library only.
- **`status.py`** — One-shot MQTT status.
- **`monitor.py`** — Live MQTT monitor.
- **`snap.py`** — Grab a camera frame from
  `rtsps://bblp:{access_code}@{IP}:322/streaming/live/1` via ffmpeg
  (TLS verify off).
- **`light.py`** — Chamber light, MQTT `ledctrl`.

`tools/bambu/README.md` is the original short guide and is still
correct; keep it in step if you change a flag.

## Ports and MQTT

| Use | Port | Notes |
| --- | --- | --- |
| MQTT over TLS | 8883 | Topics `device/{SERIAL}/report` and `device/{SERIAL}/request` |
| FTPS implicit TLS | 990 | SD card upload and listing |
| RTSP camera | 322 | Path `/streaming/live/1` |

MQTT commands used by the tools include `project_file` (start a print
from a file already on the card), `pushall`, and `ledctrl`. Cloud mode
rejects local `project_file`.

## Slice recipe (Studio CLI)

Presets live under `~/Library/Application Support/BambuStudio/system/BBL`.
Flatten them first — skipping `include` is what produced the mixer-stand
empty-toolhead slice. After flattening, `machine_start_gcode` must
contain `M620 S[initial_no_support_extruder]A` (and usually the matching
`M621` and a purge `G1 E50`). Slicing turns that template into a real
`M620 S0A`.

The CLI binary is

```
/Applications/BambuStudio.app/Contents/MacOS/BambuStudio
```

A working pattern (the long clip's N=29 slice followed this, after the
profile overrides and the hinge modifier were applied):

1. Flatten machine, process, and filament JSON into a gitignored
   directory, passing `--process`, colour, AMS map, and bed type as
   needed. For the clip, start from `0.16mm High Quality @BBL X1C` and
   then patch the designer overrides listed in
   [printing.md](printing.md) (walls, widths, infill, ironing, temps,
   fans, brim, prime tower). Stock High Quality is not that profile.
2. If the part uses the official hinge-infill modifier, assemble first,
   reconstruct the Generic-Cylinder (radius about 8.378 mm, z 0–12) in
   the layout frame, and mark it `modifier_part` at 100% infill.
3. Run Studio:

   ```sh
   /Applications/BambuStudio.app/Contents/MacOS/BambuStudio \
     --arrange 0 --orient 0 \
     --load-settings machine.json;process.json \
     --load-filaments filament.json \
     --assemble \
     --slice 0 \
     --export-3mf out.gcode.3mf \
     input.3mf
   ```

   Give `--export-3mf` an absolute path. The CLI changes into
   `/Applications/BambuStudio.app/Contents/Resources/` before it writes,
   so a relative output name lands inside the app bundle, along with the
   `result.json` it always writes to its working directory. Input files
   and `--load-settings` paths resolve before that change, so relative
   inputs still work.

   `--assemble --export-3mf` without `--slice` is valid when you need
   to edit the assembled 3MF (for the modifier) and slice in a second
   invocation. A following `--slice 0 --export-3mf` on that assembled
   file writes a complete gcode 3MF.
4. Confirm `Metadata/plate_1.gcode` contains a real `M620 S0A`, then:

   ```sh
   ~/.py/bin/python tools/bambu/send.py --check --ams-tray 0 out.gcode.3mf
   ```

5. Upload with `ftp.py`, and only then, with an explicit yes, send.

Input 3MFs for this path come from Bambu Studio (or from the official
MakerWorld file plus Studio-side assembly). A Python visualization 3MF
written for Orthograph is the wrong input.

## Tests

`tools/bambu/` has unit tests for flattening and for the M620 check.
Run them the same way the Makefile or the tools README specifies; do
not hit the printer from a test.
