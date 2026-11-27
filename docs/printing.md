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
   (see [libraries.md](libraries.md) for why this is not `uv run`).
8. His yes to start the print, then `send.py` (no `--check`) with the
   same `--ams-tray` and the remote name already on the card.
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
