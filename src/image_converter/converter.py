"""Convert X68000 VRAM dump images to PNG.

Handles the headerless VRAM format output by HASH.X:
  - Big-endian 16-bit pixels: GGGGG RRRRR BBBBB 0  (LSB unused)
  - CRT aspect ratio 1.5:1 (pixels are 1.5x wide on the CRT)
  - Vertical resize to 2/3 for square-pixel correction

Supported extensions and their parameters:
  .GL0 : 256x256, 16-bit color, 128KB
  .GL3 : 512x512, 16-bit color, 512KB
  .GM3 : 512x512, 8-bit color,  256KB  (palette mode - not yet supported)
  .GS3 : 512x512, 4-bit color,  128KB  (palette mode - not yet supported)
"""

from __future__ import annotations

import struct
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None  # type: ignore[assignment,misc]


# Extension -> (width, height, bits_per_pixel)
FORMAT_MAP = {
    ".gl0": (256, 256, 16),
    ".gl3": (512, 512, 16),
    ".gm3": (512, 512, 8),
    ".gs3": (512, 512, 4),
}


def _5to8(v: int) -> int:
    """Expand 5-bit colour to 8-bit with bit replication."""
    return (v << 3) | (v >> 2)


def decode_16bit_rgb(data: bytes, width: int, height: int) -> list[tuple[int, int, int]]:
    """Decode big-endian 16-bit VRAM data to RGB888 pixel list."""
    pixels = []
    for i in range(width * height):
        word = struct.unpack_from(">H", data, i * 2)[0]
        # X68000 GVRAM format: GGGGG RRRRR BBBBB 0
        g5 = (word >> 11) & 0x1F
        r5 = (word >> 6) & 0x1F
        b5 = (word >> 1) & 0x1F
        pixels.append((_5to8(r5), _5to8(g5), _5to8(b5)))
    return pixels


def convert_gl_to_png(
    input_path: str | Path,
    output_path: str | Path | None = None,
    correct_aspect: bool = True,
) -> Path:
    """Convert a single .GL0/.GL3 file to PNG.

    Args:
        input_path: Path to the VRAM dump file.
        output_path: Output PNG path (default: same name with .png).
        correct_aspect: Apply CRT aspect ratio correction (2/3 vertical).

    Returns:
        Path to the generated PNG file.
    """
    if Image is None:
        raise RuntimeError("Pillow is required for image conversion. "
                           "Install with: pip install Pillow")

    input_path = Path(input_path)
    ext = input_path.suffix.lower()

    if ext not in FORMAT_MAP:
        raise ValueError(f"Unsupported format: {ext}")

    width, height, bpp = FORMAT_MAP[ext]

    if bpp != 16:
        raise NotImplementedError(
            f"{bpp}-bit colour mode not yet supported (only 16-bit)")

    expected_size = width * height * 2
    data = input_path.read_bytes()
    if len(data) != expected_size:
        raise ValueError(
            f"File size mismatch: expected {expected_size}, got {len(data)}")

    pixels = decode_16bit_rgb(data, width, height)
    img = Image.new("RGB", (width, height))
    img.putdata(pixels)

    if correct_aspect:
        # CRT aspect ratio 1.5:1 -> correct by resizing height to 2/3
        # Round to nearest even number (libx264 requires even dimensions)
        new_height = round(height * 2 / 3)
        new_height = new_height & ~1  # force even
        img = img.resize((width, new_height), Image.LANCZOS)

    if output_path is None:
        output_path = input_path.with_suffix(".png")
    else:
        output_path = Path(output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)
    return output_path


def convert_directory(
    input_dir: str | Path,
    output_dir: str | Path | None = None,
    correct_aspect: bool = True,
) -> list[Path]:
    """Convert all .GL0/.GL3 files in a directory to PNG.

    Returns list of generated PNG paths.
    """
    input_dir = Path(input_dir)
    if output_dir is None:
        output_dir = input_dir
    else:
        output_dir = Path(output_dir)

    converted: list[Path] = []
    seen: set[str] = set()
    for ext_pattern in ("*.GL0", "*.GL3", "*.gl0", "*.gl3"):
        for gl_file in sorted(input_dir.glob(ext_pattern)):
            # Windows is case-insensitive, so *.GL0 and *.gl0 match the
            # same files.  De-duplicate by canonical (lowered) name.
            key = gl_file.name.lower()
            if key in seen:
                continue
            seen.add(key)
            out_path = output_dir / gl_file.with_suffix(".png").name
            convert_gl_to_png(gl_file, out_path, correct_aspect)
            converted.append(out_path)

    return converted
