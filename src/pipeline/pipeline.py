"""End-to-end pipeline: camera path -> .Hsh -> render -> PNG -> MP4.

Orchestrates all pipeline stages using the native HASH renderer.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from src.hash_parser import parse_hsh_file
from src.hash_generator import load_camera_path, generate_frames
from src.image_converter import convert_directory


def stage_generate(camera_json: Path, output_dir: Path) -> list[Path]:
    """Stage 1: Generate per-frame .Hsh files from camera path JSON."""
    camera_path = load_camera_path(camera_json)
    template_path = Path(camera_path.scene_file)
    template_scene = parse_hsh_file(template_path)

    hsh_dir = output_dir / "hsh"
    frames = generate_frames(camera_path, template_scene, hsh_dir)
    print(f"[generate] {len(frames)} .Hsh files -> {hsh_dir}")
    return frames


def stage_render(
    hsh_dir: Path,
    hash_exe: str | Path = "native/hash.exe",
) -> list[Path]:
    """Stage 2: Render each .Hsh file using native HASH renderer."""
    hash_exe = Path(hash_exe)
    if not hash_exe.exists():
        raise FileNotFoundError(
            f"HASH renderer not found: {hash_exe}\n"
            "Build it: cd native && make"
        )

    hsh_files = sorted(hsh_dir.glob("frame*.Hsh"))
    if not hsh_files:
        raise FileNotFoundError(f"No frame*.Hsh files in {hsh_dir}")

    rendered: list[Path] = []
    total = len(hsh_files)
    t0 = time.time()

    for i, hsh in enumerate(hsh_files, 1):
        output_base = hsh_dir / hsh.stem
        result = subprocess.run(
            [str(hash_exe), str(hsh), str(output_base)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            print(f"[render] ERROR on {hsh.name}: {result.stderr.strip()}",
                  file=sys.stderr)
            continue

        # Find the output file (.gl3, .gl0, .gs0, etc.)
        for ext in (".gl3", ".gl0", ".gm3", ".gs3", ".gm0", ".gs0"):
            out = hsh_dir / (hsh.stem + ext)
            if out.exists():
                rendered.append(out)
                break

        elapsed = time.time() - t0
        avg = elapsed / i
        eta = avg * (total - i)
        print(f"[render] {i}/{total} {hsh.name} ({elapsed:.1f}s, ETA {eta:.0f}s)")

    print(f"[render] {len(rendered)}/{total} frames rendered in {time.time()-t0:.1f}s")
    return rendered


def stage_convert(render_dir: Path, output_dir: Path) -> list[Path]:
    """Stage 3: Convert rendered images to PNG."""
    png_dir = output_dir / "png"
    png_dir.mkdir(parents=True, exist_ok=True)
    converted = convert_directory(render_dir, png_dir)
    print(f"[convert] {len(converted)} PNG files -> {png_dir}")
    return converted


def stage_encode(
    png_dir: Path,
    output_file: Path,
    fps: int = 15,
    crf: int = 18,
) -> Path:
    """Stage 4: Encode PNG sequence to MP4 using ffmpeg."""
    png_files = sorted(png_dir.glob("frame*.png"))
    if not png_files:
        raise FileNotFoundError(f"No frame*.png files in {png_dir}")

    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", str(png_dir / "frame%04d.png"),
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v", "libx264",
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        str(output_file),
    ]

    print(f"[encode] ffmpeg -> {output_file}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"ffmpeg error:\n{result.stderr}", file=sys.stderr)
        raise RuntimeError("ffmpeg encoding failed")

    return output_file


def run_pipeline(
    camera_json: str | Path,
    output_dir: str | Path = "output",
    hash_exe: str | Path = "native/hash.exe",
    skip_render: bool = False,
    skip_encode: bool = False,
) -> Path | None:
    """Run the full pipeline from camera path JSON to MP4."""
    camera_json = Path(camera_json)
    output_dir = Path(output_dir)

    camera_path = load_camera_path(camera_json)
    fps = camera_path.fps

    # Stage 1: Generate .Hsh files
    hsh_files = stage_generate(camera_json, output_dir)

    # Stage 2: Render
    hsh_dir = output_dir / "hsh"
    if not skip_render:
        stage_render(hsh_dir, hash_exe)

    # Stage 3: Convert to PNG
    png_files = stage_convert(hsh_dir, output_dir)

    # Stage 4: Encode MP4
    if skip_encode:
        return None

    mp4_path = output_dir / "output.mp4"
    stage_encode(output_dir / "png", mp4_path, fps=fps)
    return mp4_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="DASH animation pipeline")
    parser.add_argument("camera_json", help="Camera path JSON file")
    parser.add_argument("-o", "--output", default="output", help="Output directory")
    parser.add_argument("--hash-exe", default="native/hash.exe",
                        help="Path to native HASH renderer")
    parser.add_argument("--skip-render", action="store_true",
                        help="Skip rendering (use existing .gl files)")
    parser.add_argument("--skip-encode", action="store_true",
                        help="Skip MP4 encoding")
    args = parser.parse_args()

    result = run_pipeline(
        args.camera_json,
        args.output,
        args.hash_exe,
        args.skip_render,
        args.skip_encode,
    )
    if result:
        print(f"\nDone! Output: {result}")
