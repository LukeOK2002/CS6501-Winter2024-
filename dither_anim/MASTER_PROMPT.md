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
     dither_anim/shots/<id>_<slug>/scene.py. Use no imported assets unless I
     supply them.
  3. Design every material in GREYSCALE ONLY, with deliberate value grouping
     (Part B §3). Light with one hard key light plus a low ambient fill.
  4. Render Cycles at native 360x480 (portrait 3:4): Combined, Depth,
     Normal and Object Index, as multilayer EXR, plus meta.json (camera pixel
     shift and hero screen position per frame). Keep the top ~22% of the
     frame free of key action: the title lives there.
  5. Post-process with dither_anim/pipeline/ditherpost.py: tone curve, then
     world- and hero-anchored Bayer dither, then contrast-inverting outlines,
     then the two-ink palette, then a 3x nearest-neighbour upscale to
     1080x1440, then the typography overlay. The overlay is Space Grotesk,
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
| Frame rate | 24 fps (motion is smooth; the dither, not the timing, carries the style) |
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
  steering from curvature), never linear keyframes.

### 7. Typography overlay (series standard)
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
Duration:     <s> @ 24 fps  (<frames> frames)
Camera:       <type, height/lens, framing, motion; what is snapped>
Key light:    <direction/elevation, softness>  Fill: <world strength>
Value plan:   Hero=<band>  Ground=<band>  Shadows=<band>  Accents=<band>
Set dressing: <list of procedural elements with pass-index groups>
Hero:         <construction, parts, pass indices 100+>
Motion:       <path function, timing beats, secondary motion>
Inks:         <default or alternate>
Overlay:      Kicker "<SHOT nnn · ...>"  Title "<...>"  Subtitle "<... or none>"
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
- [ ] Output is 1080 × 1440, and the title block doesn't cover the hero at any frame.
- [ ] The type is crisp Space Grotesk; only the type has anti-aliased pixels.

---

## Part E — Repo layout and commands

```
dither_anim/
  MASTER_PROMPT.md              this file
  pipeline/ditherpost.py        EXR passes -> 1-bit frames -> overlay -> MP4/GIF
  assets/fonts/                 Space Grotesk variable TTF + OFL licence
  shots/s001_lane_change/
    scene.py                    bpy scene build + render (spec in header)
  out/s001_lane_change/         deliverables (mp4, gif, stills)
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
