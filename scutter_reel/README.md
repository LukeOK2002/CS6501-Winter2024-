# Scutter carousel — monochrome slide animations (1080×1440)

Every video opens with its title (and opening subtitle or caption) already on screen in frame 0;
only later text changes (new captions, the pre-emptive subtitles, the medieval title swap) animate.

| file | what |
|---|---|
| `what_is_scutter.mp4` | 13.7 s (20.6 s of animation played at 1.5× speed, `SPEED` in the script): title, *sciodar* in Bunchló GC, solid pint → liquid (MPM physics), balloon inflates and rises, gloved hand pops it |
| `fianna_fail_quote.png` | static quote slide, attributed to a Fianna Fáil insider |
| `hooley_homebrew_quote.png` | static quote slide: "Homebrewing leaders have spoken out in support of the so-called ‘scutter extremists’", an outlined quote box attributed to Al Poitíno (@hooleyhomebrew) with the denial underlined, and an Atkinson-dithered portrait bleeding off the bottom-right corner |
| `tshirt_slide.png` | static slide: "Support the scutter extremists with our new t-shirt, available from the link in our bio" over the SCUTTER EXTREMIST t-shirt mockup (`tshirt_mockup.png`) |
| `recipe_overhaul.mp4` | 7 s, 60 fps: a black pint is engulfed by a cartoon work cloud (hammer, saw, spanner) that billows in at 1.85 s, works, and puffs away by 4.35 s, leaving the pint slightly paler |
| `scutter_map.mp4` | 5.1 s, 60 fps animated choropleth "How scuttered is Europe?" (fill sweeps in over 0.9 s) |
| `scutter_extremists.mp4` | 8 s, 60 fps: "However, underground brewers have vowed to resist this change" — opens close on a man in a balaclava, pulls out to show him tipping a SCUTTER barrel into a home-brewing vat; subtitle with *scutter extremists* boxed |
| `preemptive_drones.mp4` | 7.6 s, 60 fps: "The government has begun to take preemptive action against homebrewing sites" on a map of the island of Ireland (one shape, no border). An RAF fighter jet (roundels on the wings) sweeps in from the north-east; targets lock and black explosions hit Muff, Castleblayney and Renvyle; then the RAF / *agricultural accidents* subtitle |
| `preemptive_arrests.mp4` | 7 s, 60 fps: same title and map; a handcuff marker drops onto Belmullet, Tubbercurry and Moville in turn, then the *contrived pretences* subtitle |
| `medieval_brew.mp4` | 9 s, 60 fps: "Scutter has been part of our culture since medieval times" as a black-and-white Insular miniature in the manner of the Book of Kells: a plaited interlace frame with triskele roundels draws itself in, then under a spiral-banded arch a haloed monk stirs a cauldron of scutter over a fire, steam rising in spiral curls; a cask lettered *sciodar* (Bunchló GC) and a barley sheaf either side, figures ringed with dots. At 3.5 s a tide of black brew floods the slide and drains away on the present day: the title becomes "We can’t let them take it from us" over the balaclava-clad scutter extremist, handcuffed and held by a Garda, beside a knocked-over home-brewing tank spilling black liquid across the floor |

### Dithered versions

Each video above also comes as `<name>_dither.mp4`: the same animation with the artwork in 1-bit
2 px dots. Grey tones become a blue-noise stipple (a fixed threshold mask, so still areas never
flicker), large black shapes become a dark stipple inside a solid rim, and thin lines stay solid;
the type is laid back on top crisp (`dither.py`, `dither_all.py`).

## Rebuild

```bash
pip install skia-python numpy scipy numba      # + ffmpeg
# Bunchló GC is free to use but may not be redistributed, so it is not in the repo:
#   download bungc.zip from https://www.gaelchlo.com/bungc.html and copy bungc.otf to fonts/
python3 sim_pint.py pint_sim.npz               # ~90 s, physics for the pint
python3 what_is_scutter.py                     # STILLS=2.5,7.0 for preview PNGs
python3 quote_slide.py
python3 tshirt_slide.py
python3 hooley_quote.py                        # portrait not in the repo: put it at photos/hooley_homebrew.png
python3 recipe_overhaul.py
python3 scutter_extremists.py
# map: download the two GISCO GeoJSONs listed in build_map.py, then
python3 -I build_map.py NUTS_RG_03M_2016_4326_LEVL_3.geojson CNTR_RG_03M_2020_4326.geojson europe_map.json
python3 scutter_map.py
# Ireland map: download the two 1:1M GISCO GeoJSONs listed in build_ireland.py, then
python3 -I build_ireland.py NUTS_RG_01M_2021_4326_LEVL_1.geojson CNTR_RG_01M_2020_4326.geojson ireland_map.json
python3 preemptive_action.py                   # both versions; or: drones / arrests
python3 preemptive_action.py drones dither       # dithered versions: -> preemptive_drones_dither.mp4 etc.
python3 preemptive_action.py arrests dither
python3 dither_all.py                          # every other video -> <name>_dither.mp4
python3 medieval_brew.py                       # needs Bunchló GC for the cask lettering
```

## Physics (`sim_pint.py`)
2D MLS-MPM. The pint starts as a Hencky-elastic jelly (it wobbles when the glass lifts off), then
liquefies from the base upward into a Bingham yield-stress fluid with viscosity, so it slumps and
stops as a finite puddle instead of spreading forever. The head is a lighter phase that floats on
top. Gravity is scaled to roughly 2× slow motion. The balloon has buoyancy, quadratic drag and a
stretchy tether, and its string is a position-based (PBD) rope that falls and drapes after the pop.

Fonts: Space Grotesk (SIL OFL), Bunchló GC © Gaelchló (free for non-commercial use, or for any
material in a Celtic language).
Map boundaries: Eurostat GISCO, © EuroGeographics for the administrative boundaries (credited on the slide). The scutter values are invented; edit `BASE` / `HOT` / `CAPITALS` in `scutter_map.py`. Every region is cut into irregular sub-regions, each filled with one flat value (Gaussian-distributed around the country level; nothing is blurred across edges). City clusters are smaller cells that are either part of the city or not, with the chance falling off as a Gaussian of distance, and each cell has its own darkness.
