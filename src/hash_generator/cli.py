"""CLI for HASH file generator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.hash_parser import parse_hsh_file
from .camera_path import load_camera_path
from .generator import generate_frames


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate per-frame .Hsh files from a camera path JSON"
    )
    parser.add_argument("camera_json", help="Camera path JSON file")
    parser.add_argument(
        "-t", "--template",
        help="Template .Hsh file (overrides scene_file in JSON)",
    )
    parser.add_argument(
        "-o", "--output-dir",
        default="frames",
        help="Output directory for generated .Hsh files (default: frames/)",
    )

    args = parser.parse_args(argv)

    camera_path = load_camera_path(args.camera_json)

    template_path = args.template or camera_path.scene_file
    if not template_path:
        print("Error: no template .Hsh file specified", file=sys.stderr)
        return 1

    template_scene = parse_hsh_file(template_path)

    print(f"Generating {camera_path.total_frames} frames at {camera_path.fps} fps...")
    generated = generate_frames(camera_path, template_scene, args.output_dir)
    print(f"Generated {len(generated)} files in {args.output_dir}/")

    return 0


if __name__ == "__main__":
    sys.exit(main())
