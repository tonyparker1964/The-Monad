# The Monad

An interactive visualization of the Monad: a zero point, a circle drawn around it, 360 points on the circle and 360 lines to the center — then the same structure carried up through the dimensions, from 2D to 1,212D. Each dimension adds one more ring of 360 points (n × 360).

By Ether.

**▶ Open the app: https://tonyparker1964.github.io/The-Monad/** · [About](ABOUT.md)

## Run it

Open `index.html` in a modern browser (Chrome, Safari, Edge, Firefox). It is a single self-contained file and needs WebGL 2. No build step.

## What it does

- **Dimensions 2 → 1,212.** 2D is one circle, 3D is three rings, and from there each dimension adds a ring. Higher dimensions are rotated in n-D and projected down to a sphere you can turn.
- **Build from 0.** Replays the whole sequence: zero point → circle → points → lines to center → 3D → each dimension in turn.
- **Rotate, zoom, unfold.** Drag to rotate, pinch or scroll to zoom. *Unfold flat* lays every ring out as concentric circles.
- **Tap a ring** to see its dimension, plane, point count and tone; repaint it or give it its own frequency.
- **Colors.** Rainbow, gradient, one color, alternate, or *Chakra in threes* (red, orange, yellow, green, light blue, indigo, violet, white, black — automatic when the center dot is black). Paint single rings, or use the **Brush** to paint rings as they move.
- **Points per circle.** 12 to 720.
- **Sound.** Each ring plays a tone. Tunings: folded harmonics, harmonic series, Solfeggio, Source Codes, or your own list. 13 wave types (sine, triangle, sawtooth, reverse saw, square, pulse, odd harmonics, half sine, warm, organ, golden ratio, Fibonacci, Monad 1-2-3-4). Frequency lists: Source Codes, Solfeggio, sacred numbers, tuning standards, Cousto planetary octaves, Schumann octaves.
- **✦ Source Zone** (when Sound is on). Builds automatically to ring 1212 in silence; at each Source Code ring — 222, 333, 369, 396, 444, 555, 633, 639, 666, 936, 939, 963, 999, 1010, 1111, 1212 — that frequency rings out and the ring flashes.
- **Pulse.** Breath and waves from the center.
- **Camera moves.** Orbit, rise, spiral, zoom out from zero, dive in, tumble.
- **Record and save.** Record video (MP4/WebM, with sound), record a build or a camera move, save PNG stills up to 4K.
- **Scenes.** Save, load, export and import complete setups.
- **Ring counter** with a strip that fills ring by ring in each ring's color.

Keyboard: ← → change dimension · H hide controls · U unfold · B brush · Esc close · Cmd/Ctrl+Z undo paint.

## Video renderer

`video/render.py` renders the original 2D → 19D Monad film (1920×1080, 30 fps) with pycairo, numpy and ffmpeg:

```sh
pip install pycairo numpy
python3 video/render.py seg 0 115 monad.mp4
```
