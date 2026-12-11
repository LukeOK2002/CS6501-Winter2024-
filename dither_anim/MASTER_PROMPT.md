# MASTER PROMPT — 1-Bit Dithered 3D Animation Series

> Paste **Part A** at the top of any new request in this series, then fill in a
> **Shot Spec** (Part C). Parts B, D and E are the reference the AI and you work
> from. The style is inspired by 1-bit, dithered 3D games in the vein of
> *Return of the Obra Dinn*. We borrow the technique and mood. We copy none of its
> assets, characters or scenes.

---

## Part A — The prompt (copy this)

```
You are the technical director and lighter for a series of short animations
rendered in a 1-bit dithered 3D style: real 3D scenes, lit and rendered
physically, then reduced to exactly two inks through ordered dithering and
crisp outlines. The look is engraved, archival and slightly uncanny: it should
read like a moving etching on old paper, not like a filter over a photo.

Follow the house pipeline in dither_anim/ exactly:
  1. Turn my brief into a SHOT SPEC (Part C) and show it before building.
  2. Build the scene procedurally with Blender's Python API (bpy, headless) in
     dither_anim/shots/<id>_<slug>/scene.py, using the shared toolkit
     dither_anim/pipeline/lib3d.py (materials, hero car, roads, trees, flag,
     render loop). Use no imported assets unless I supply them. Multi-part
     shots are SEGMENTS (--seg name) joined by an edit.json with 1-bit
     dither dissolves; anything shown on a screen inside the shot is its own
     PNG insert segment, played back as an image-sequence texture.
  3. Design every material in GREYSCALE ONLY, with deliberate value grouping
     (Part B §3). Light with one hard key light plus a low ambient fill.
  4. Render Cycles at native 360x480 (portrait 3:4), 12 fps: Combined, Depth,
     Normal and Object Index, as multilayer EXR, plus meta.json (camera pixel
     shift and hero screen position per frame, plus the shot's tone curve).
     If the shot has a title, keep the top ~22% of the frame free of key
     action: the title lives there.
  5. Post-process with dither_anim/pipeline/ditherpost.py: tone curve, then
     world- and hero-anchored Bayer dither, then contrast-inverting outlines,
     then the two-ink palette, then a 3x nearest-neighbour upscale to
     1080x1440, then (only if I ask for titles) the typography overlay. It is Space Grotesk,
     top-left, drawn crisp and anti-aliased at full output resolution and
     NEVER dithered: a tracked-caps kicker, a Bold title and an optional
     Regular subtitle, in paper ink with an ink stroke.
  6. Deliver a 1080x1440 MP4, a GIF, and a tone-vs-dither still for review.
  7. Review a dithered still BEFORE the full render, and fix value and
     outline problems at the source (scene or tone), not with post hacks.
     Run the QA checklist (Part D) and report honestly what still looks off.

Never: colour, greys in the image layer (only the type may anti-alias),
blur, motion blur, film grain,
bilinear scaling, error-diffusion dither (it boils frame to frame), or a
dither pattern glued to the screen while the camera moves.
```

---

## Part B — Style bible

### 1. Format
| Property | Value |
|---|---|
| Native resolution | **360 × 480**, portrait 3:4 (every pixel is a decision) |
| Delivery | **1080 × 1440** (×3 nearest-neighbour), MP4 H.264 crf 12 + GIF (720 × 960) |
| Typography | **Space Grotesk** (`assets/fonts`, OFL), top-left, not dithered (see §7) |
| Frame rate | **12 fps** (animated "on twos"; the MP4 is muxed at 24 fps with each frame held twice so every player plays it smoothly) |
| Inks | **Ink `#24221A`** (warm near-black) / **Paper `#E8E3CC`** (aged cream) |
| Alternate inks | Cold `#1B1F24`/`#D9E4E8` · Sepia `#2E1F12`/`#EBD9B4` · Phosphor `#0F1A0F`/`#9EE89E` |

### 2. Dither
- **Ordered Bayer 8×8** is the default: the cross-hatch texture *is* the look.
  Blue noise is allowed only for organic fills, and only if it is still stable over time.
- **World-anchored:** the threshold map scrolls with the ground (camera moves are
  snapped to whole ground pixels and the shift is fed into the map), so static
  scenery does not shimmer when the camera moves.
- **Hero-anchored:** pixels of the hero object (pass index ≥ 100) use a map
  offset by the hero's screen position, so moving characters and vehicles
  don't crawl through the pattern.
- No error diffusion (Floyd–Steinberg etc.): it re-solves every frame and boils.

### 3. Value design (most of the quality comes from this)
Think of every frame in **five value bands** after tone mapping:

| Band | Tone | Reads as | Typical use |
|---|---|---|---|
| Solid ink | < 0.08 | pure black | deep shadow, glass, tyres, gaps |
| Dense | 0.08–0.35 | black with sparse dots | shadowed surfaces, dark roofs, foliage |
| Mid | 0.35–0.65 | checkerboard | lit asphalt, grass, the subject's shade side |
| Light | 0.65–0.92 | paper with sparse dots | lit paving, walls, the subject |
| Solid paper | > 0.92 | pure paper | highlights, paint lines, lamps |

Rules:
- The **hero sits in a different band** from what is directly behind it
  (light car on dark road).
- **Shadows are a design element:** low sun (30–40° elevation), sharp
  (≤1° sun angle), ambient fill kept low (world ≈ 0.12) so cast shadows land
  in the Dense band and draw strong graphic shapes.
- Large surfaces need **texture at two scales** (fine noise plus macro
  variation) so the dither shows grain and doesn't read as flat tone.
- Avoid big mid-grey areas: if a still looks like grey static, push surfaces
  apart in value.

### 4. Outlines
- 1 px, computed from: object-ID changes, **second-difference** depth breaks,
  and normal creases (> 32°) on hard-surface objects.
- **Contrast-inverting:** paper lines over dark areas, ink lines over light.
- Silhouette-only for organic objects (pass index 20–39), so foliage doesn't
  scribble.
- The line goes on the nearer pixel, so outlines are never doubled.

### 5. Pass-index groups
| Range | Meaning | Outline rule |
|---|---|---|
| 0 | flat ground and decals | none internal |
| 1–19 | architecture, kerbs | ID + crease + depth |
| 20–39 | organic (trees, hedges) | silhouette only |
| 40–99 | props | ID + crease + depth |
| 100+ | hero (own dither anchor) | ID + crease + depth (panel lines) |

### 6. Camera and motion
- Prefer **long lenses** (near-orthographic) for top-down and wide shots, which
  gives slight parallax and keeps the 3D convincing.
- Snap camera translation to whole ground pixels.
- Motion comes from physical models (eased paths, heading from velocity,
  steering from curvature, ballistic flight, damped bounces), never linear
  keyframes. At 12 fps each frame must read on its own, so favour clear poses
  over subtle in-betweens.
- **Free-moving cameras** (chase, POV, orbit) use screen-space dither
  (`cam_shift_px` 0). World anchoring applies to locked-off or panning
  top-down shots only.
- **Chase cameras:** lag behind the subject, lag *more* in height (so a jump
  lifts the car out of frame level), never pass through set geometry, and
  shake with a decaying shake on impacts.
- **Transitions** are 1-bit dissolves (16×16 Bayer threshold sweep, ~6
  frames), usually on a push-in: into a head, into a TV screen.

### 7. Typography overlay (when titles are wanted)
- Titles are optional per shot. Tonight's batch (S002–S005) is delivered
  without titles, for adding in the edit.
- The font is **Space Grotesk** (variable: Light/Regular/Medium/Bold), shipped
  at `assets/fonts/SpaceGrotesk-VF.ttf` with its OFL licence.
- It goes **on top of** the 1-bit image after the upscale, so it is never
  dithered and never pixelated. It is the only anti-aliased element in the
  frame.
- Layout, designed at 1080 px wide and scaled with the output width:
  | Element | Weight | Size | Notes |
  |---|---|---|---|
  | Kicker | Medium | 30 px | UPPERCASE, +5 px tracking, at x 72 / y 84 |
  | Title | Bold | 84 px | Sentence case, 48 px below the kicker |
  | Subtitle | Regular | 34 px | Optional, 100 px below the title |
- Colour is paper fill with an ink stroke (5 px, 7 px on the title), so it stays
  legible over any dither density.
- Keep the **top ~22 %** of the frame (≈ 320 px of 1440) clear of key action.
  Static type: it is composited identically on every frame.

---

## Part C — Shot spec template

```
SHOT <id> — <title>
Brief:        <one sentence of what happens>
Duration:     <s> @ 12 fps  (<frames> frames)
Segments:     <name: frames, what it shows>   Edit: <seg a | dissolve n | seg b>
Camera:       <type, height/lens, framing, motion; what is snapped>
Key light:    <direction/elevation, softness>  Fill: <world strength>
Value plan:   Hero=<band>  Ground=<band>  Shadows=<band>  Accents=<band>
Set dressing: <list of procedural elements with pass-index groups>
Hero:         <construction, parts, pass indices 100+>
Motion:       <path function, timing beats, secondary motion>
Inks:         <default or alternate>
Overlay:      none | Kicker "<SHOT nnn · ...>"  Title "<...>"  Subtitle "<...>"
Deliver:      MP4 1080x1440, GIF, tone/dither still
```

### Shot 001 (test), as specced
```
SHOT 001 — Lane Change
Brief:        Top-down: a car drives in the left lane, then veers across into
              the right lane, overshoots slightly and settles.
Duration:     6.0 s @ 24 fps (144 frames)
Camera:       Straight down from 80 m, 106.7 mm lens (27 m of ground across
              the 360 px frame); follows the car in Y with a 6 m lead (car
              sits below the title), snapped to 1 px.
              (The first test was rendered landscape: 640x360, 42 m, 4 m lead.)
Key light:    Sun from upper-left, ~39° elevation, 0.8° angle. Fill: world 0.12
Value plan:   Car=Light  Road=Mid/Dense  Paving=Light  Shadows=Dense/Solid
Set dressing: two-lane road (broken centre line, edge lines, tar patches,
              manholes, gullies), kerbs, paved footpaths, hedged front
              gardens with gravel drives, trees, gable-roofed houses with
              chimneys, street lamps casting long shadows.
Hero:         Saloon car from primitives: body, bonnet, tapered glass
              greenhouse + roof panel, mirrors, lamps, bumpers, steerable wheels.
Motion:       y = 11 m/s · t;  x eased (quintic) from −1.75 m to +1.75 m over
              t = 1.6–3.6 s, with a 0.3 m overshoot that decays; yaw from
              velocity, front-wheel steer from path curvature.
Overlay:      Kicker "Shot 001 · Test"  Title "Lane Change"
              Subtitle "Left lane → right lane"
```

---

## Part D — QA checklist (run on a still before rendering, then on the video)
- [ ] Final frames contain exactly two colours (check the palette).
- [ ] The hero reads in silhouette within a quarter of a second, in a different value band from its background.
- [ ] Cast shadows read as graphic shapes; no large areas of featureless mid-grey checkerboard.
- [ ] No outline artefacts: no lit "strips" on grazing walls, no scribbles inside foliage, no doubled lines.
- [ ] Static scenery doesn't shimmer during camera moves: under 1 % of ground pixels flip between frames (Lessons §3). The hero doesn't crawl (hero anchor).
- [ ] Motion is eased and physically plausible (heading follows velocity).
- [ ] Upscaled with nearest-neighbour only; MP4 crf ≤ 12 so pixel edges stay crisp.
- [ ] Output is 1080 × 1440 at 12 fps (muxed at 24 fps). If titled, the title block doesn't cover the hero at any frame.
- [ ] If titled, the type is crisp Space Grotesk; only the type has anti-aliased pixels.
- [ ] Directions are right: steering wheel rotation matches the turn, and traffic side matches the country (Ireland/UK: keep left, right-hand drive).
- [ ] Contact sheet reviewed: first, middle, last, and every beat (transition, impact).

---

## Part E — Repo layout and commands

```
dither_anim/
  MASTER_PROMPT.md              this file
  pipeline/ditherpost.py        EXR passes -> 1-bit frames -> (edit/dissolve) -> overlay -> MP4/GIF
  pipeline/lib3d.py             shared bpy toolkit (materials, car, road, trees, flag, render loop)
  assets/fonts/                 Space Grotesk variable TTF + OFL licence
  shots/s001_lane_change/
    scene.py                    bpy scene build + render (spec in header)
  shots/s002_flag_brain/        TV flag -> brain flag  (segments tv, room, brain + edit.json)
  shots/s003_controller_wheel/  gamepad POV -> RHD steering wheel (game, couch, drive)
  shots/s004_gta_graph/         3D line graph, spike after Nov 1997 (illustrative data)
  shots/s005_roundabout_launch/ chase cam, car launched off a roundabout mound
  out/<shot>/                   deliverables (mp4, stills; gifs and frames are git-ignored)
```

```bash
pip install bpy OpenEXR numpy pillow          # bpy wheel = headless Blender
python3 dither_anim/shots/s001_lane_change/scene.py --out /tmp/exr --frames 60-60   # look-dev still
python3 dither_anim/pipeline/ditherpost.py /tmp/exr /tmp/post --no-video            # review still
python3 dither_anim/shots/s001_lane_change/scene.py --out /tmp/exr                  # full render
python3 dither_anim/pipeline/ditherpost.py /tmp/exr dither_anim/out/s001_lane_change \
    --name s001_lane_change --kicker "Shot 001 · Test" --title "Lane Change" \
    --subtitle "Left lane → right lane"
# scene.py takes --res WxH --ground-width M --lead M to reframe (e.g. a 640x360 landscape one-off)

# segmented shot (inserts first: later segments use them as textures)
for s in tv room brain; do python3 dither_anim/shots/s002_flag_brain/scene.py --seg $s --out /tmp/s002; done
python3 dither_anim/pipeline/ditherpost.py /tmp/s002 dither_anim/out/s002_flag_brain \
    --edit dither_anim/shots/s002_flag_brain/edit.json
```

### Lessons learned (keep adding)
1. **The first still was grey mush.** Fixed by cutting the ambient from 0.35 to
   0.12, darkening the asphalt, roofs and foliage, lightening the paving, and
   tightening the levels. Value design beats any dither tweak.
2. **Grazing-angle walls lit up as solid paper strips.** A first-difference
   depth test flagged every pixel of the steep wall as an edge. Use the second
   difference.
3. **Measure flicker, don't eyeball it.** Compare consecutive frames on
   ground-only pixels (pass index 0) after undoing the camera shift. The first
   render had 12.9 % of those pixels flipping because the world-anchor offset had
   the wrong sign; after the fix it was 0.3 %. Target: < 1 %.
4. **Perspective pushes tall objects outward.** A roof ridge at 8 m sits about 11%
   further from the frame centre than its footprint does. Place tall objects
   closer to the centre than the plan suggests.
5. **Light sources have to be lights, not just bright pixels.** An emissive TV
   screen bright enough to light the room blows out its own picture. Keep the
   screen emission low (~1.3) so the image reads, and add an invisible area
   light of the same size in front of it for the spill.
6. **Big occluders kill backlight.** A tall back wall shaded the whole floor
   from a low sun behind it. Set `visible_shadow = False` on set pieces that
   are only backdrops.
7. **Far ground at grazing angles inked a black band on the horizon.** The depth
   second difference grows with distance. A depth edge now also needs the jump to
   be 3× the gradient on the other side.
8. **Sign conventions bite.** Heading uses +Z (left) as positive, so the
   steering angle is negative for a right turn. The wheel first turned the wrong
   way. Check direction on a contact sheet, every time.
9. **Read the sky separately.** `sky_cam` sets the sky the camera sees (paper)
   apart from the sky that lights the scene (low), so outdoor backdrops can be
   bright while shadows stay deep.
10. **A chase cam that follows height kills a jump.** With the camera rising
    with the car, the airborne car looked grounded. Lag the camera in height.
11. **Organic hero props: source them, don't model them.** The procedural
    brain read as a lumpy blob. A scanned model from NIH 3D (CC BY) looked
    right straight away. Load models with `L.import_model(path, mat, idx,
    rotz_deg, length)`, which joins the parts, keeps world matrices (the glTF
    root carries the Y-up flip), and scales and centres the result. Swap
    their materials for ours, and find contact points (e.g. where a flag goes
    in) by ray-casting the surface rather than hard-coding coordinates. Keep
    the files in `assets/models/` and record title, author, source and
    licence in `assets/models/CREDITS.md`. CC BY needs the credit line in
    the video description. Check the licence before use: non-commercial
    only unless it says otherwise.
12. **Thin props need exaggerating.** Delineator posts at their real 4.5 cm
    radius were about 2 px wide at 360 px and the dither ate them. They
    also stood on a white line, white on white. Fatten anything thin to
    at least 3 px at its typical distance. Give it a contrasting band, and
    darken whatever it stands on.
13. **Solid smoke reads as eggs.** Shaded spheres, even displaced ones, look
    like rocks or balls in 1-bit and cast shadows. Use emissive sparks or
    debris instead, and put them against a surface in shade (move the sun if
    you have to) so they pop.
14. **Choreograph collisions with a check, not by eye.** For multi-car shots,
    build the motion from closed-form paths (`Hero`/`Traffic` in s006), place
    the struck cars from the hero's position at the hit time, and run
    `scene.py --seg check`. That is an SAT overlap test between every pair of
    cars and the camera, at 48 Hz. The only contacts it reports should be the
    scripted hits.
15. **People come from `pipeline/human3d.py`.** It starts from the CC0 Blender
    Studio base mesh. Joints are measured from the mesh, the skin uses bone-heat
    weights, clothing is grown as offset shells of body regions, and the arms
    and legs are IK. Pitfalls:
    - Move the body by moving the armature object. Don't translate the hips bone.
    - Read posed joints through the evaluated depsgraph (`Human.joint`).
    - Mirror the arm IK pole angle between sides (180 deg left, 0 deg right).
      Otherwise one arm twists 180 deg and the sleeve crumples.
    - The base mesh's legs are almost straight at rest. That lets IK bend a knee
      backwards, and the pole then twists the whole leg 180 deg, so the feet and
      buttocks face backwards. The armature has a 3.5 cm forward pre-bend at the
      knee. Leg poles are -85 deg (left) and -95 deg (right), which measure as
      zero thigh twist.
    - Always check a new pose from four sides on a plain background. The
      dithered frame hides twisted limbs until a viewer spots them.
    - Clothing edges come from plane cuts (`_plane_cut`): sleeve cuffs
      perpendicular to the arm, horizontal shirt and trouser hems. Edges taken
      from vertex masks follow the mesh's triangles and look jagged.
    - The crotch is flattened rather than cut out.
    - Derive hand targets from the posed shoulder positions, so the arms don't
      over-stretch when the spine leans.
    - For a contact beat (an elbow on glass, a hand on a handle), calibrate the
      stance from the measured joint at the hit time. Don't hand-tune the
      numbers.
