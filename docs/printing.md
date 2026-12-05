# Printing on the X1 Carbon

This is the end-to-end print path for this repo. The LAN tools themselves
are in [bambu-tools.md](bambu-tools.md). Design review belongs in
[Orthograph](orthograph.md) before anyone slices.

## Approval

- Do not start a print, commit, or push without Marcelo's explicit yes
  for that action.
- A yes to the design is not a yes to slice, unless he said to slice.
- A yes to slice is not a yes to send. After slicing, upload the file,
  run `send.py --check`, and wait for a further yes.
- `--check` passing is not permission to print.
- Do not use `send.py --force` unless he has asked for that specific
  bypass.

## The printer

- Bambu Lab X1 Carbon, LAN Only mode, Developer Mode enabled. Cloud mode
  rejects local `project_file`.
- LAN IP: `192.168.1.138`. This is not stored in Bambu Studio's config
  when the printer is in LAN Only mode. Set `BAMBU_IP`, or keep a
  gitignored `tools/bambu/ip.local` (the checked-in example is
  `tools/bambu/ip.local.example`).
- 0.4 mm nozzle, in use since 2 November 2026.
- Bed: 256 × 256 mm, textured PEI, typical keep-out 4 mm per side.
- AMS tray 0 is slot 1. `send.py --ams-tray` is 0-based.
- The SD card must be FAT32. A 512 GB SanDisk replacement is on order;
  until it is in the printer, treat card format as a first thing to
  check if an upload or a start fails.
- Credentials (user `bblp`, access code, serial) are read at runtime
  from `~/Library/Application Support/BambuStudio/BambuStudio.conf` on
  Colossus. Never print, echo, hard-code, or commit them.

Protocols the tools actually use: MQTT over TLS on port 8883 (topics
`device/{SERIAL}/report` and `device/{SERIAL}/request`, including
`project_file`, `pushall`, and `ledctrl`); FTPS implicit TLS on port
990; camera `rtsps://bblp:{access_code}@{IP}:322/streaming/live/1`
via ffmpeg, TLS verify off.

## Profiles

The repo-wide default, and the default `tools/bambu/flatten.py` will
emit if you do not pass `--process`, is:

- Machine: `Bambu Lab X1 Carbon 0.4 nozzle`
- Process: `0.20mm Standard @BBL X1C`
- Filament: `Bambu PLA Basic @BBL X1C`

Many existing parts were sliced at 0.2 mm layers. That is the right
starting point for a new part unless there is a reason to go finer.

The crocodile clip (v3.x and the long N=29 slice) uses a different
profile, carried over from the official X2D High Quality hinge model
and reused on the X1C:

- Process: `0.16mm High Quality @BBL X1C`, **plus designer overrides**.
  Do not treat the stock High Quality preset as sufficient. Stock HQ is
  2 classic walls, 15% gyroid, ironing off, arc fitting on, 220 °C,
  prime tower on. The clip's overrides are:
  - 3 Arachne walls
  - outer / inner wall widths 0.42 / 0.45 mm
  - 20% zig-zag infill
  - ironing on the top
  - arc fitting off, precise Z on
  - bridge flow 0.9
  - nozzle 200 °C
  - auxiliary fan 100% from layer 5, exhaust 70%
  - textured PEI 55 °C
  - elephant foot 0.15 mm
  - `brim_type=no_brim` (from v3 onward; v2 used a 5 mm outer brim)
  - prime tower off
- Filament: Bambu PLA Basic, colour `#00AE42` (green), AMS tray 0.
- A 100% infill hinge-modifier cylinder (radius about 8.378 mm, z 0–12)
  is a Bambu Generic-Cylinder primitive, not a stored mesh. After
  `--assemble`, reconstruct it in the layout frame and mark it as a
  modifier part.

3MF project files used for slicing come from Bambu Studio. Python
"printed" 3MFs written for Orthograph are visualizations and are not
slicer projects.

Studio on this machine is `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio`,
version `02.09.01.70`. Flatten system presets (resolving both `inherits`
and `include`) before passing them to the CLI. The CLI often leaves
`printer_model_id` blank; that is normal.

A typical slice recipe is in [bambu-tools.md](bambu-tools.md).

## Material protocols

Bambu's stock presets set temperatures and fan speeds and stop there.
They do not say what else a material needs on this printer, and nothing
in a stock job waits for it. A stock ASA job heats the bed and begins,
in whatever air the chamber happens to hold: the X1 Carbon has no
chamber heater and its start gcode has no wait. So this repo keeps its
own standard for each material, in `tools/bambu/protocols.py`, and the
tools enforce it:

- `flatten.py` applies the protocol's slicer settings when it flattens
  that material's preset.
- `send.py --check` fails a slice that lacks them, and a slice whose
  material has no protocol.
- `send.py` then refuses to start unless the AMS tray it was given holds
  the slice's material, the printer is free, and every `--confirm` the
  protocol lists has been passed. PLA also warms the plate (`warm_bed`,
  `warm_minutes`) before the start. The bed is commanded to 55 °C. Send
  proceeds once a reading is at least 53 °C. During the following five
  minutes the bed is read each poll, and a reading under 53 °C turns the
  bed off and the warm-up fails. That wait is not part of `--check`. If
  the protocol sets a chamber minimum and the chamber is colder, it heats
  the bed, waits for the chamber to reach it, and only then starts the
  print. If the chamber does not get there in the protocol's time limit
  it turns the bed off and refuses.

A `--confirm` key stands for something no sensor reports (the plate is
clear, the spool is dry). Pass one only after Marcelo has said it is
so. Never infer it, and never carry it over from an earlier print.

A material with no protocol does not print through these tools. Write
the protocol first, with `proven=False` and the reason for each
requirement, and set `proven=True` only after a print has finished
under it. `--force` does not skip a protocol.

| Material | State | Slice | Chamber | To confirm |
| --- | --- | --- | --- | --- |
| PLA | Proven | Nothing extra | No minimum. The bed is commanded to 55 °C. Send proceeds once a reading is at least 53 °C. During the following five minutes the bed is read each poll, and a reading under 53 °C turns the bed off and the warm-up fails | `plate-clear` |
| ASA | Provisional | 5 mm outer brim on every part | 45 °C, warmed with the bed at 100 °C for up to 60 minutes | `plate-clear`, `plate-washed`, `enclosure-closed`, `spool-dry` |

The ASA numbers are starting values. They come from one failure, not
from a success: on 28 November 2026 a fit coupon was sent
with the stock preset minutes after the printer was switched on (bed at
25 °C), a part standing on a 6 mm disc came off the plate, and the job
was cancelled at layer 22 of 72. The chamber read 40 °C just after,
which is why the minimum is above that. Change the protocol from what
each ASA print shows, and record the print here.

`send.py` prints the AMS humidity and the chamber and bed temperatures
before each start. Keep those lines with the print's record: they are
the data the next change to a protocol should rest on. On 28 November
2026 the AMS read 42 % RH.

## Process, in order

1. Measure or ask, and tag sources.
2. Parametric CAD, settings at the top, real ranges and defaults.
3. Review in Orthograph (jointed model, default) and with still
   previews: assembly, cross-section, print orientation, swing / latch
   if anything moves. Fit the part on the 256 mm bed at the print
   opening, with the keep-out you are using.
4. His yes on the design.
5. Slice in Studio with the agreed profile. Confirm wall count, brim,
   AMS mapping, and that the plate gcode contains a real `M620 S0A`.
6. FTPS upload of the `.gcode.3mf`.
7. `~/.py/bin/python tools/bambu/send.py --check --ams-tray 0 path.gcode.3mf`
   (see [libraries.md](libraries.md) for why this is not `uv run`). It
   checks the AMS load and the material's protocol.
8. His yes to start the print, and his word on each thing the protocol
   needs confirmed. Then `send.py` (no `--check`) with the same
   `--ams-tray`, a `--confirm` for each, and the remote name already on
   the card. For PLA, expect it to warm the plate first (`warm_bed`,
   `warm_minutes`): the bed is commanded to 55 °C, send proceeds once a
   reading is at least 53 °C, and during the following five minutes a
   reading under 53 °C turns the bed off and the warm-up fails. That
   wait is not part of `--check`. For a material with a chamber
   minimum, expect it to warm the chamber first.
9. Photograph the result (`tools/bambu/snap.py`), and write what you
   learned into the project README and, if it is a general lesson, into
   this file.

## Lessons

These were learned on the crocodile clip and on earlier LAN prints
(including mixer-stand). Apply them, then add new ones here.

- **Anchor leaves, not brims, at thin extremities.** A snap-off leaf
  (mouse-ear) on a narrow tip gives first-layer area without a skirt of
  brim around the whole part. Proven on crocodile-clip v3.3. The clip
  leaf is an 8 mm disk, 0.36 mm thick (0.20 mm first layer plus one
  0.16 mm layer), with a 1.6 mm × 2.5 mm neck (1.5 mm into the part,
  1.0 mm past the tip).
- **Two-perimeter skin.** Do not let a hole or a cut break out of a
  face if the leftover skin would be thinner than two slicer perimeters.
  On the clip's 0.16 mm HQ overrides that floor is
  `HOLE_SKIN_MIN = 0.87 mm` (0.42 + 0.45). v3.7 grew the flanks until
  the hole broke out of jaw A; v3.8 reduced the growth so the skin
  held.
- **Clearances are measured, then named.** The clip tooth printed and
  latched at 0.30 mm root clearance (v3.6, after a 0.50 mm all-round
  trial). Do not copy a clearance from another part without saying why.
- **Underside overhangs have to print.** A hinge-centred tooth in the
  official flat pose must stay support-free on the bed side; check the
  underside angle, not just the plan view.
- **Swing-check moving parts.** For the clip: no `tooth ∩ (A − hole)`
  through the print pose to 180°, latch interference at 180°, and a
  residual gap at the chosen opening. Show the sweep in Orthograph
  (drag the hinge) and in stills.
- **Splice at a measured pitch, not at a round number.** The long clip
  inserts whole periods of a 6.7560 mm tooth pitch, cut between the
  logo and the thumb-release lobe. Union with a small overlap
  (`SEAM_OVERLAP = 0.30 mm`), then `set_tolerance` and keep the
  largest component. Do not `trimesh.clean()` a seamed mesh and assume
  it stays watertight.
- **Regenerate hinge-centred features when the radius changes.**
  Translating a tooth that is an arc about the pin is wrong; retarget
  it at `R' = R + ρ` and remap angles so lateral lengths stay the same.
- **Bed fit is at the print opening, not only when closed.** N=29 at
  30° opening overflows the 256 mm bed (~260.8 mm). At 15° it fits
  (243.5 × 243.4 mm, about 6.25 mm margin). Confirm A/B clearance at
  the exact layout angle before slicing.
- **Include templates in flattened presets.** Skipping `include` produced
  the first mixer-stand slice: a generic start sequence with no AMS
  load, so the printer ran every move with an empty toolhead. After
  flattening, `machine_start_gcode` must contain
  `M620 S[initial_no_support_extruder]A`. A comment in the gcode
  header is not a real `M620 S0A`.
- **`ams_mapping` is 0-based.** Slot 1 is 0.
- **SD card format is FAT32.** Uploads and starts fail in confusing ways
  otherwise.
