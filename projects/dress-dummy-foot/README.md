# Dress-dummy foot

Printable replacement for a black moulded dress-dummy foot, modelled from
a CrealityScan (Creality Pika, blue laser, markers, 0.15 mm, one top-side
pass) taken on 30 November 2026, plus Marcelo's calliper reading and two
Marcelo's confirmation that it is symmetrical top to bottom.

The foot is 267.4 x 92.2 x 9.5 mm and symmetrical top to bottom: a
4.2 mm central web with the same 2.65 mm perimeter wall and Warren truss
of ribs on each face (the underside is the scanned top mirrored through
the mid-plane). The tall end
(X = 0) has a web-level flange outside the end wall, with a post at each
end, a small walled slot, and a notch in the edge. The long straight
mounting edge (Y = 0) has a tab at each end standing 4.6 mm proud of it.
The toe tab has three small nubs. The toe is the narrow end.

## Status

- v6: total thickness corrected to 9.5 mm (the v5 one-piece print of
  2–3 Dec 2026 came out perfect in quality but too thick; Marcelo had
  mis-measured 10.4 mm). The 4.2 mm plate is kept and the ribs are
  trimmed equally on both faces to 2.65 mm (Z 0–2.65 ribs, 2.65–6.85
  plate, 6.85–9.5 ribs). The v5 coupon fit is unchanged. The v6
  one-piece slice has not been printed. See [Printing](#printing).

## Files

| File | What |
| --- | --- |
| `dress_dummy_foot.py` | build123d model. Settings at the top. |
| `register_scan.py` | Puts the scan in the model's frame (needs trimesh: `~/.py/bin/python`). |
| `preview.py` | Preview PNGs are `v4-*.png` and `v5-pin-sections.png`. `v5-pin-sections.png` is the same pin figure as `v4-08`. They load whatever STL is in `export/` (needs trimesh and matplotlib). |
| `scan/dress-dummy-foot-scan.stl` | Raw scan (git-ignored, like all STLs). |
| `export/dress-dummy-foot.stl`, `.step` | Solid 9.5 mm part, no pin holes or bosses; underside wall tips on Z = 0. |
| `export/dress-dummy-foot-plate.stl` | The same, turned diagonally and centred on a 256 mm plate. |
| `export/dress-dummy-foot-half-{top,bottom}.stl` | Halves, cut face down. |
| `export/dress-dummy-foot-pin-coupon-{top,bottom}.stl` | Pin fit coupon, cut from the halves. |
| `export/dress-dummy-foot-*-assembled.stl` | Halves and pins in assembled position (previews). |
| `export/dress-dummy-foot-half-{top,bottom}-plate.stl` | Same, turned diagonally and centred on a 256 mm plate. |
| `export/scan-registered.stl` | Scan in the part frame, bow flattened (`-raw` keeps the bow). |
| `export/fit.json`, `registration.json` | Fit, mass and registration numbers. |

## How to build

```sh
make projects/dress-dummy-foot/export/.stamp
# toe trimmed or shortened, only if a smaller bed ever needs it:
uv run --frozen --offline python projects/dress-dummy-foot/dress_dummy_foot.py --no-preview --toe-trim 10 --shorten 10

~/.py/bin/python projects/dress-dummy-foot/register_scan.py   # once per scan
~/.py/bin/python projects/dress-dummy-foot/preview.py
```

## Dimensions

| Dimension | Value | Source |
| --- | --- | --- |
| Overall length x width | 267.4 x 92.2 mm | Scan; tabs and nubs included |
| Total thickness | 9.5 mm | Marcelo, 3 Dec 2026, after the v5 print: the earlier 10.4 mm was a bad measurement |
| Wall and rib height above the web, each face | 2.65 mm | DESIGN: (9.5 − 4.2) / 2, trimmed equally both faces (was 3.1). Scan read 3.2 for walls and 2.5–3.0 for the thin, round-topped ribs |
| Web | 4.2 mm, Z 2.65–6.85 | Kept from Marcelo's earlier "the plate itself should be 4.2 mm" |
| Rib width | 1.68 mm (4 lines) | Scan: 0.9-1.6 flat on top; sides hidden |
| Mounting-edge wall | 2.94 mm (7 lines) | Scan: 3.0 |
| Top, slanted and toe walls | 2.1 mm (5 lines) | Scan: 2.0-2.2 |
| End wall | 2.94 mm (7 lines) | Scan: 3.1; leans 2.5 degrees off square |
| Top edge / slanted edge | -7.64 / -25.2 degrees to the mounting edge | Scan |
| End tabs | 4.6 mm proud; 17 mm (tall end), 24 mm (toe) long | Scan |
| Toe nubs | 3 x (2.0 wide, 1.8 proud) | Scan, low confidence |

The scan read 9.4-9.7 mm from the board to the top wall tips at the
ends. The foot sat on its underside ribs and walls and was bowed, so
that figure is not the thickness. The model uses the corrected 9.5 mm
total and the 4.2 mm plate, with the web top at Z = 6.85. 2.65 mm and
9.5 mm are not whole 0.2 mm layers; the slicer rounds them.

## Assumptions

- **Underside = top mirrored** through the mid-plane (Marcelo: "It's
  symmetrical"). Not scanned.
- The 2.65 mm rib height and 9.5 mm total are not whole 0.2 mm layers;
  the slicer rounds them. Each half is 4.75 mm, split at Z = 4.75.
- End features (posts, slot frame) run through both faces; the flange is
  web only.
- The original is bowed about 3.5-4 mm along its length; the model is
  flat.
- Four round marks at the tall end, 0.3-0.6 mm deep, look like
  ejector-pin marks and are left out.
- Wall and rib tops are flat; the original's are slightly rounded and
  drafted.

## Printing

Recommended: **(c) one piece, flat, tree supports**, after the v5
one-piece print came out well (3 Dec 2026) aside from being too thick.
The split/pin halves are still exported if a support-free print is
wanted: split at the web mid-plane (Z = 4.75). Each half is half the
web plus one face's walls and ribs, printed cut face down, ribs up, no
supports, about 4.75 mm tall. The halves are mirrors, including the
holes. Both are a 2.00 mm snug press fit. The clearances are separate
constants so one side can change later. Each half needs the bed's diagonal (a
228.9 mm square at 53 degrees, 246 mm usable), so it is one half per
plate.

### Alignment pins (v5)

Ten pins, offcuts of 1.75 mm filament cut to 7.0 mm, make the halves
self-locating. Printed pins were rejected: on the cut face they would
need supports (that face is on the bed), and loose printed pins lying
flat come out D-shaped, while filament is round to +-0.02 mm.

Both halves use the same hole: a snug press fit.

| | Bottom half | Top half |
| --- | --- | --- |
| Nominal hole | 2.00 mm (0.25 clearance) | 2.00 mm (0.25 clearance) |
| Expected as printed | ~1.80 mm: snug press fit | ~1.80 mm: snug press fit |
| Depth from the cut face | 3.8 mm | 3.8 mm |

The v4 coupon printed about 0.2 mm undersize on the X1C with a 0.4 mm
nozzle and no X-Y hole compensation (Marcelo, 1-2 Dec 2026): 1.85 mm
sockets would not take filament at all, and 2.00 mm holes took it only
with forcing, which was the feel he wanted. Both halves now use that
2.00 mm size. Every hole has a 0.4 mm 45-degree lead-in at the mouth
(it also stops elephant's foot closing the mouth on the bed), at least
0.8 mm of wall round it, and a 0.8 mm cap above it. Each pin sits on a
5 mm round boss on both faces, merged into the wall it is on (the boss
grows if a larger hole would leave less than 0.8 mm). Each half is
2.1 mm of web plus 2.65 mm of wall (4.75 mm half), so a 3.8 mm hole
under a boss leaves a 0.95 mm cap (at least 0.8 mm, and a whole number
of layers). The pin is 0.6 mm shorter than both holes so glue can't
hold the halves apart.

Positions (X, Y in the part frame): tall-end posts (2.1, 9) and
(2.8, 81); slanted wall (53.5, 64.6); top corner (91.7, 48); mounting
edge (68, 7.2), (121, 7.2), (185.5, 7.2); top wall (161.8, 38.6) and
(225.5, 30.1); toe tab (248, 2.6). The layout is asymmetric, so the
halves mate only one way.

Assembly: press the pins into the bottom half (3.2 mm stands proud),
glue the faces, press the top half onto the pins, and clamp. Both holes
are a snug press fit, so go on square and don't force one corner first.

**Fit coupon:** `export/dress-dummy-foot-pin-coupon-{top,bottom}.stl` is
X 108-134 of each half, round the (121, 7.2) pin. The v4 coupon set the
clearances above. Print the v5 coupon to confirm both 2.00 mm holes still
feel right before printing the halves. If they need a tweak, change
`socket_clearance` and `locate_clearance` (they are separate in case one
half should differ later).

- The glue face is the whole web (about 12,000 mm²), so the bond is far
  stronger than the loads a stand foot sees; the pins only locate.
- Both ribbed faces print the same way the original looks, top surfaces
  up, with no support scars. The glue face is on the bed, so it comes
  out flat.
- Layers lie in the plane of the foot, so in-plane bending runs along
  the extrusion lines.
- Two plates and a glue-up (84 g in all); roughly 1.5-2 h a plate at
  `0.20mm Standard` (unsliced estimate). 267 mm of flat PLA can lift at
  the sharp ends; a brim fits (8 mm spare each side).

The solid one-piece part is `export/dress-dummy-foot.stl` (and
`-plate.stl`, already rotated to fit). It has no pin holes or bosses.
`--one-piece` previews that part; the split/pin halves are still
exported either way.

Also available, previously rejected as the default:

- **(a) Standing on the mounting edge.** The edge is not flat: the end
  tabs stand 4.6 mm proud, so it would stand on two short tabs with the
  middle in the air (supports along the whole length), 92 mm tall on a
  9.5 mm footprint. Tippy, needs a big brim, and the slanted top edge
  and pocket floors become overhangs.
- **(c) Flat, one piece, tree supports under the web.** Strongest (no
  joint). Every underside pocket needs support under the 4.2 mm web
  spanning 30-60 mm, and the underside web comes out rough. The v5
  one-piece print (10.4 mm) came out perfect in quality (2–3 Dec 2026).
  The v6 slice is the same orientation and settings at 9.5 mm:
  `export/dress-dummy-foot-whole-x1c.gcode.3mf`. Not yet printed.
