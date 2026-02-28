"""CLI for image converter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .converter import convert_gl_to_png, convert_directory


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert X68000 VRAM dump images (.GL0/.GL3) to PNG"
    )
    parser.add_argument(
        "input",
        help="Input file or directory",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file or directory",
    )
    parser.add_argument(
        "--no-aspect-correction",
        action="store_true",
        help="Skip CRT aspect ratio correction",
    )

    args = parser.parse_args(argv)
    correct = not args.no_aspect_correction
    input_path = Path(args.input)

    if input_path.is_dir():
        converted = convert_directory(input_path, args.output, correct)
        print(f"Converted {len(converted)} files")
    elif input_path.is_file():
        out = convert_gl_to_png(input_path, args.output, correct)
        print(f"Converted: {out}")
    else:
        print(f"Error: '{args.input}' not found", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
