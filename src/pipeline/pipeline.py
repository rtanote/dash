"""End-to-end pipeline: camera path -> .Hsh -> render -> PNG -> MP4.

Orchestrates all pipeline stages. The X68000 rendering step requires
manual execution in MSYS2/emulator, so the pipeline can pause and
resume around it.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from src.hash_parser import parse_hsh_file
from src.hash_generator import load_camera_path, generate_frames
from src.image_converter import convert_directory


def stage_generate(camera_json: Path, output_dir: Path) -> list[Path]:
    """Stage 1: Generate per-frame .Hsh files."""
    camera_path = load_camera_path(camera_json)
    template_path = Path(camera_path.scene_file)
    template_scene = parse_hsh_file(template_path)

    hsh_dir = output_dir / "hsh"
    frames = generate_frames(camera_path, template_scene, hsh_dir)
    print(f"[generate] {len(frames)} .Hsh files -> {hsh_dir}")
    return frames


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
    # Find the pattern
    png_files = sorted(png_dir.glob("frame*.png"))
    if not png_files:
        raise FileNotFoundError(f"No frame*.png files in {png_dir}")

    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", str(png_dir / "frame%04d.png"),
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
