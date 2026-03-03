# DASH — Drone Animation System for HASH

**DASH** is a pipeline that creates drone-style flythrough animations from scenes rendered by **HASH.X**, a ray tracer for the Sharp X68000 personal computer (Oh!X magazine, January 1991, by Toru Ichien).

It compiles the original 1991 K&R C ray tracer as a native x86-64 binary, then drives it with interpolated camera paths to produce smooth MP4 animations — bringing 35-year-old rendering code back to life.

<p align="center">
  <img src="docs/images/tower.gif" width="250" alt="Tower">
  <img src="docs/images/solar.gif" width="250" alt="Solar">
  <img src="docs/images/mirror.gif" width="250" alt="Mirror">
</p>

## How It Works

```
Camera Path JSON ──→ Generate .Hsh frames ──→ Render (native hash.exe)
                                                        │
         MP4 (H.264) ←── ffmpeg ←── PNG ←── Convert ←──┘
```

1. **Generate** — Catmull-Rom spline interpolation produces per-frame `.Hsh` scene files with smoothly varying camera positions
2. **Render** — Native-compiled HASH.X ray traces each frame (~1 sec/frame at 512x512 on modern hardware)
3. **Convert** — 16-bit X68000 VRAM dumps → PNG with CRT aspect ratio correction
4. **Encode** — ffmpeg assembles PNGs into H.264 MP4

## Web Previewer

An interactive browser-based tool for designing camera paths:

- 3D scene view with sphere/ground/light visualization
- Real-time camera path spline preview
- Timeline with playback and scrubbing
- Split-screen HASH-perspective camera preview
- Keyframe editing (add, move, delete)
- Export to JSON for the rendering pipeline

## Prerequisites

- **Python 3.10+** with pip
- **MSYS2** (MinGW64) with GCC — for compiling the native renderer
- **ffmpeg** — for MP4 encoding
- **Original HASH.X source code** — not included (see [NOTICE](NOTICE))

The original HASH.X source files (`hash.c`, `hash_sub.c`, `vector.c`, `hash.h`, `vector.h`, `frame.h`, `differ.h`) must be placed in the `hash-src/` directory. These files were published in Oh!X magazine (January 1991) by Toru Ichien.

## Setup

### 1. Build the native renderer

```bash
# In MSYS2 MinGW64 terminal:
cd /path/to/dash
cd native
make
```

This produces `hash.exe` — an x86-64 build of the HASH.X ray tracer.

### 2. Install Python dependencies

```bash
pip install -e ".[web]"
```

### 3. Install ffmpeg

```bash
# MSYS2:
pacman -S mingw-w64-x86_64-ffmpeg
```

## Usage

### Full Pipeline

```bash
# Generate + Render + Convert (Python with Pillow):
python -m src.pipeline.pipeline samples/tower_orbit.json \
    -o output_tower --hash-exe native/hash.exe --skip-encode

# Encode (ffmpeg):
ffmpeg -y -framerate 15 \
    -i output_tower/png/frame%04d.png \
    -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" \
    -c:v libx264 -crf 18 -pix_fmt yuv420p \
    output_tower/output.mp4
```

### Web Previewer

```bash
python -m src.web_previewer
# Open http://localhost:5000
```

### Individual Tools

```bash
# Generate .Hsh frames from a camera path:
dash-generate samples/tower_orbit.json -o frames/

# Convert rendered VRAM dumps to PNG:
dash-convert output_tower/hsh/ -o output_tower/png/
```

## Sample Scenes

| Scene | Description |
|-------|-------------|
| `tower.Hsh` | Stacked spheres forming a tower on a checkerboard |
| `solar.Hsh` | Central glowing sphere with orbiting planets |
| `mirror.Hsh` | Reflective spheres on a checkerboard ground |

Each scene has a corresponding camera path JSON (e.g., `tower_orbit.json`).

## Camera Path Format

Camera paths are JSON files defining keyframed camera motion:

```json
{
  "version": 1,
  "scene_file": "samples/tower.Hsh",
  "fps": 15,
  "duration": 10.0,
  "camera_path": {
    "interpolation": "catmull_rom",
    "tension": 0.5,
    "keyframes": [
      {
        "time": 0.0,
        "eye": [-120, -180, 100],
        "look_at": [0, 0, 60],
        "du": 100,
        "up": [0, 0, 1],
        "easing": "ease_in_out"
      }
    ]
  },
  "render_settings": {
    "width": 512, "height": 512,
    "bit": 16, "mesh": 30, "dx": 1, "dy": 1
  }
}
```

## Project Structure

```
dash/
├── native/              # Native x86-64 build of HASH.X
├── run68-shim/          # Alternative: run68 (m68k emulator) build
├── src/
│   ├── hash_parser/     # .Hsh file parser and writer
│   ├── hash_generator/  # Camera path interpolation + frame generation
│   ├── image_converter/ # X68000 VRAM dump → PNG converter
│   ├── pipeline/        # End-to-end orchestration
│   └── web_previewer/   # Three.js camera path editor
├── samples/             # Sample scenes and camera paths
├── NOTICE               # Third-party acknowledgments
└── README.md
```

## Performance

| Target | PYRAMID.Hsh 512x512 | Speedup |
|--------|---------------------|---------|
| X68000 10MHz (real hardware) | ~10 hours | 1x |
| XM6 emulator (no-wait) | ~60 min | ~10x |
| run68 (m68k interpreter) | ~45 min | ~13x |
| **Native x86-64 (this project)** | **~1 sec** | **~38,000x** |

## Acknowledgments

HASH.X ray tracer by Toru Ichien (一圓 亨), published in Oh!X magazine, January 1991, Softbank. See [NOTICE](NOTICE) for details.
