# Orthograph

Design review with Marcelo happens in Orthograph by default. He orbits a
placed model on his tablet, drags joints, and draws on the surface. Those
sketches are design input, not decoration: the crocodile-clip tooth flare,
the plan-view nose, and the front-face ramp were all taken from strokes on
a live space. Still previews (assembly, section, print layout, swing
sequence) remain useful and should still be shown, but they do not replace
a jointed model in Orthograph.

Orthograph itself is a separate product. Do not modify the daemon, its
store, or its code. This repo has no wrapper scripts around it. If a
capability is missing, open a change request with `orthograph_request`
rather than inventing a local substitute that pretends the feature exists.

## How to reach it

The MCP connector is `user-orthograph-tailnet`. It talks to the Orthograph
daemon on Colossus (typically at `http://127.0.0.1:13720/mcp`). Use the
MCP tools; do not drive that URL by hand, and do not depend on any public
tunnel URL the daemon may also expose for the tablet.

`orthograph_status` reports health, the open document, and recent pad
events. `orthograph_list_docs` lists stored documents. The open document
is whatever was last opened, which is often not the one you want.

The crocodile-clip (and most of this repo's 3D review) lives in:

- Document id: `01M73G6MAMAZ5X5VMMK5XBF655`
- Title: `orthograph · 2026-11-11`

Always `orthograph_open` that id before you finalize a placement into it.
`orthograph_place_model` with `finalize` writes into the **active**
document. Finalizing while another document is open (for example the
a removed project housing doc) puts the model in the wrong place.

Meshes are staged under `~/.orthograph/files/` on Colossus. The `path`
argument to `orthograph_place_model` is relative to that directory, or an
absolute path inside it. Copy the visualization 3MF or STL there first
(a Studio slicer 3MF is the wrong file: use a "printed" or exploded model
in the world frame, with separately named bodies).

## Pushing a model

`orthograph_place_model` puts an STL, 3MF, or glTF/GLB into a 3D space
and shows it through a view (a rectangle on the page with a camera).
Spaces are in millimetres, Z up. STEP is not read: convert it first.

Prefer a draft, then finalize, so a bad rig is never written to the
document:

1. `orthograph_place_model` with `draft=true`, the `path`, a
   `space_name`, `parameters`, `bindings`, `values`, and a page box
   (`x`, `y`, `w`, `h`) if you already know where it should sit.
2. Inspect the returned bodies (names come from the file) and the rig.
3. Adjust with `orthograph_parameters` (`draft=<id>`, optionally
   `samples` to render several poses, or `image=true`) and
   `orthograph_view` (`draft=<id>`, `direction` or a camera).
4. `orthograph_place_model` with `finalize=<id>` (and `x`, `y`, `w`, `h`
   if the view should land at a particular page box) once the rig is
   right. Or `discard=<id>`.

Drafts live only in daemon memory. They expire after 30 minutes unused
and do not survive a restart. The whole finalized placement is one undo
step.

To add bodies to an existing space, pass `space`. To park a part beside
others in the same space, pass `offset` in millimetres.

`orthograph_view` can also create another view of an existing space, or
set the camera (`direction`: `iso`, `front`, `back`, `left`, `right`,
`top`, `bottom`; or an explicit camera). `orthograph_render` takes a
picture of a view.

### Parameters and bindings

Parameters are what Marcelo sees in the selected view's panel and what he
drives by dragging a jointed part:

- `number` — `min`, `max`, optional `step`, `feel` (`linear` or `log`),
  `unit`, `default`.
- `bool`
- `choice` — `options`
- `rotation`, `point` — for ball joints and free moves (see the tool
  schema).
- A parameter with a `formula` (over earlier parameters) is computed and
  has no control.

Bindings attach those values to bodies (by body name or id):

- `hinge` — rotation in degrees about `axis.point` / `axis.direction`
  (right-hand).
- `slide` — translation in millimetres along a direction.
- `visibility` — show or hide. This needs a bool parameter (or a `when`
  condition). A number parameter is rejected.
- `variant` — choose which of several pre-built body sets is shown, keyed
  by a `choice` parameter.
- `repeat` — instance bodies (`count`, optional `angle` / `sweep` /
  `travel` / `mirror`). `count` may be a formula such as `"teeth"`.
- `ball`, `move` — driven by `rotation` and `point` parameters.

An optional `map` remaps a numeric range onto the joint. Bindings compose
parent first: a joint listed earlier carries the joints listed after it.

### Slider conventions

Define sliders from the user's perspective, not from the implementation:

- Ranges are real and physical. A jaw angle is 0–180° if that is the
  motion, not 0–1. A length is in millimetres.
- Defaults are meaningful. The crocodile clip defaults to jaw 180
  (latched / closed), because that is the pose you judge first.
- Units are declared (`°`, `mm`).
- Steps match how the part is used (1° for a hinge you will drag).
- `feel` is `linear` unless a log slider genuinely helps.

Do not expose an internal splice count as the primary control if the user
thinks in "closed length" or "opening angle". If a parameter cannot yet
drive real geometry (see [Limits](#limits)), say so in the label and
prefer a `choice` of pre-built variants over a slider that lies.

## Page coordinates and ellipse arcs

The page is a 2D document: `x` grows to the right and `y` grows
**downwards**. Positions are in document units.

An ellipse with `props.arc = {start, sweep}` is an arc, not a full
ellipse. Angles are in degrees in the ellipse's own frame, before the
object's rotation. 0 is the positive x axis (3 o'clock). Angles grow
**clockwise**, because page y points down: 90 is straight down (6
o'clock), 180 is left (9 o'clock), 270 is straight up (12 o'clock).
`sweep` is always positive (`0 < sweep ≤ 360`) and runs clockwise from
`start`. `{start: 0, sweep: 90}` is the bottom-right quarter; the
top-right quarter is `{start: 270, sweep: 90}`. The point at angle `a`
is `centre + (rx · cos a, ry · sin a)`.

Use this convention when you read Marcelo's ellipses (the v3.6 nose
radius was taken from an orange arc on the canvas) and when you draw
your own.

## Sketches as design input

When Marcelo draws on a placed model, `orthograph_scene` reports
`stroke3d` objects. Each point carries a body id, a model-space point
`p`, and a normal `n`. Those strokes are measurements and design intent.
Fit them, quote the stroke id in the source, and show the overlay back
in Orthograph and in still previews.

Examples from the crocodile clip (all on document
`01M73G6MAMAZ5X5VMMK5XBF655`):

- Edge-on red strokes on the v2 printed space defined the tooth's Z
  taper, later a cubic Hermite (v3.1) and a concave flare from the jaw
  faces (v3.2, scaled in v3.3).
- An orange arc on the tip underside was measured as `NOSE_RADIUS =
  3.72 mm` (v3.6).
- Stroke `01M8DAN58K983XP2Z80S9P9K0H` on jaw B's distal end was fitted
  as the v3.7 / v3.8 front-face ramp (a cubic Hermite in `(theta, r)`,
  applied as a negative part so the official jaw mesh stays
  byte-identical).

Do not "clean up" a stroke into a prettier shape and silently drop the
fit. If you have to smooth it, record the stroke id and the smoothing.

## Worked example: crocodile clip

These placements are in document `01M73G6MAMAZ5X5VMMK5XBF655`. They used
MCP tool calls, not a repo script. The models were copied into
`~/.orthograph/files/` first
(`crocodile-clip-v3.8-printed.3mf`,
`crocodile-clip-long-N29-printed.3mf`, and the N=26 / leaf-A companions).

The v3.8 space sits in a view whose page box is approximately
`(5983.96, 3197.61)`–`(6943.96, 3917.61)`. The long-clip space was
placed immediately to its right so the two can be compared.

**Long-clip space** (N=29, later with an N=26 variant and an A-tip leaf):

- Space: `01M8E8FKF5CX4W1JF78KP84HCG`
- View: `01M8E8GZKQJBV5RZ8TSWMFXV32` at
  `(6983.96, 3197.61)`–`(7943.96, 3917.61)` (width 960, height 720)

The rig that was finalized:

- Parameter `jaw`: number, 0–180, step 1, unit `°`, default 180.
  0 is the flat print pose (jaws collinear); 180 is closed and latched.
  Opening angle is `180 − jaw` (so a 15° opening is jaw 165).
- Binding: `hinge` on jaw B, the tooth, and the B leaf only (not jaw A,
  and not leaf A), about
  `axis.point = [125.29273, 130.52351, 6]`,
  `axis.direction = [0, 0, 1]`.
- Parameter `Length`: a `choice` of pre-built meshes, default N=29
  (about 293 mm closed, including leaf A, body id
  `01M8EA63C19C4CE6T503XPBB91`) versus N=26 (about 273 mm, no A-tip
  leaf). This is a `variant` binding, not a live regeneration of the
  splice.

A sketch of the draft-then-finalize sequence, with the actual tools:

```
# 1. Stage the visualization 3MF (world / print-pose frame, named bodies).
cp projects/crocodile-clip/export/crocodile-clip-long-N29-printed.3mf \
   ~/.orthograph/files/

# 2. Open the clip document (required: finalize writes to the active doc).
orthograph_open  id=01M73G6MAMAZ5X5VMMK5XBF655

# 3. Draft the placement and the rig.
orthograph_place_model
  path=crocodile-clip-long-N29-printed.3mf
  draft=true
  space_name="crocodile clip long"
  parameters=[{name: "jaw", type: "number", unit: "°",
               min: 0, max: 180, step: 1, default: 180}]
  bindings=[{param: "jaw", kind: "hinge",
             bodies: ["jaw B", "tooth", "leaf"],
             axis: {point: [125.29273, 130.52351, 6],
                    direction: [0, 0, 1]}}]
  values={jaw: 180}

# 4. Sample poses and cameras on the draft.
orthograph_parameters  draft=<id>  samples=[0, 165, 180]  image=true
orthograph_view        draft=<id>  direction=top

# 5. Write it beside the v3.8 view.
orthograph_place_model
  finalize=<id>
  x=6983.96  y=3197.61  w=960  h=720
```

Body names in the snippet must match the names `place_model` reports
from the file. Adjust them if the 3MF uses different labels.

v3.7 used the same document and the same style of printed-space
placement, including the front-ramp stroke cited above.

The current N=26 variant still lacks the A-tip leaf that N=29 has. Do
not silently "fix" that in Orthograph; mention it if you add a leaf and
re-place the variant.

## Limits

What Orthograph can do today (as the MCP tools describe it):

- Jointed motion (hinge, slide, ball, move) of already-built bodies.
- Visibility (bool) and variant (choice of pre-built body sets).
- Repeat of existing bodies, with a numeric or formula `count`.
- Formula parameters derived from earlier parameters (no control of
  their own).
- Surface sketches (`stroke3d`) and ordinary 2D ink on the page.

What it cannot do, and what that meant for this repo:

- It cannot regenerate CAD. Changing a number does not re-run
  `crocodile_clip_long.py`, remap a hinge-centred tooth, or splice a
  different `N`. A `repeat` instances a mesh you already have; it does
  not rebuild a stretched jaw. That is why Length is a `choice` of
  exported meshes, each about 1.3 MB, rather than a live `N` slider.
- Visibility does not accept a number parameter. Do not try to hide a
  body with `N >= 29`.
- Parameter `min` / `max` are constants. They cannot depend on another
  parameter.
- A formula can expose a simple derived number (for example a length
  written as an expression of `N`), but it cannot report a quantity
  measured off the mesh (mass, a tight bounding box, bed margin).
- Drafts are memory-only and expire.
- `finalize` writes to the active document, not to the document you
  mentioned in an earlier turn.

A clean `N` slider for the long clip would need the generator to rebuild
meshes (a regen callback), or a much more capable binding, plus derived
outputs for length, mass, and bed fit. Request that with
`orthograph_request`. Do not change Orthograph from this repo.
