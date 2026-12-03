# Scutter carousel — monochrome slide animations (1080×1440)

| file | what |
|---|---|
| `what_is_scutter.mp4` | 20.6 s animation: title, *sciodar* in Bunchló GC, solid pint → liquid (MPM physics), balloon inflates and rises, gloved hand pops it |
| `fianna_fail_quote.png` | static quote slide |
| `recipe_overhaul.mp4` | 5 s recipe-card edit animation |

## Rebuild

```bash
pip install skia-python numpy scipy numba      # + ffmpeg
# Bunchló GC is free to use but may not be redistributed, so it is not in the repo:
#   download bungc.zip from https://www.gaelchlo.com/bungc.html and copy bungc.otf to fonts/
python3 sim_pint.py pint_sim.npz               # ~90 s, physics for the pint
python3 what_is_scutter.py                     # STILLS=2.5,7.0 for preview PNGs
python3 quote_slide.py
python3 recipe_overhaul.py
```

## Physics (`sim_pint.py`)
2D MLS-MPM. The pint starts as a Hencky-elastic jelly (it wobbles when the glass lifts off), then
liquefies from the base upward into a Bingham yield-stress fluid with viscosity, so it slumps and
stops as a finite puddle instead of spreading forever. The head is a lighter phase that floats on
top. Gravity is scaled to roughly 2× slow motion. The balloon has buoyancy, quadratic drag and a
stretchy tether, and its string is a position-based (PBD) rope that falls and drapes after the pop.

Fonts: Space Grotesk (SIL OFL), Bunchló GC © Gaelchló (free for non-commercial use, or for any
material in a Celtic language).
