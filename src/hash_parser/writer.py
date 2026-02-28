"""Writer for .Hsh scene files.

Produces output compatible with HASH.X's fscanf-based parser.
Uses CP932 encoding, CR+LF line endings, and trailing EOF (0x1A).
"""

from __future__ import annotations

import io
from pathlib import Path

from .models import RGB, Attribute, GroundConfig, Light, Scene, Sphere, Vector3, ViewConfig


def _fmt(v: float) -> str:
    """Format a float, stripping trailing zeros for cleaner output."""
    if v == int(v) and abs(v) < 1e9:
        # Integer-valued floats: show as e.g. "1." or "-3."
        return f"{int(v)}."
    s = f"{v:g}"
    if "." not in s and "e" not in s:
        s += "."
    return s


def _fmt_rgb(c: RGB) -> str:
    return f"{_fmt(c.r)} {_fmt(c.g)} {_fmt(c.b)}"


def _fmt_vec3(v: Vector3) -> str:
    return f"{_fmt(v.x)} {_fmt(v.y)} {_fmt(v.z)}"


def write_hsh(scene: Scene) -> str:
    """Serialize a Scene to .Hsh text (str with \\n line endings).

    The caller is responsible for encoding to CP932 and converting
    line endings if writing to disk (use write_hsh_file for that).
    """
    lines: list[str] = []

    # System config
    s = scene.system
    lines.append(
        f"s\t{s.width} {s.height}  {s.bit} {s.dither}"
        f"  {s.x1} {s.y1}  {s.x2} {s.y2}"
        f"  {s.dx} {s.dy}  {s.max_depth}  {s.mesh}"
    )
    lines.append("")

    # View config
    v = scene.view
    lines.append(
        f"v\t{_fmt(v.du)}"
        f"\t{_fmt_vec3(v.vv)}"
        f"\t{_fmt_vec3(v.ww)}"
        f"\t{_fmt_vec3(v.eye)}"
    )
    lines.append("")

    # Lights (before ground, matching typical .Hsh ordering)
    # Separate directional and area lights aren't required but we output
    # attributes referenced by area lights before the light itself.
    # For simplicity, output attributes first, then lights, then ground.

    # Attributes
    for a in scene.attributes:
        lines.append(
            f"a\t{a.no:2d}"
            f"\t{_fmt(a.color.r)} {_fmt(a.color.g)} {_fmt(a.color.b)}"
            f"\t{_fmt(a.refl)} {_fmt(a.high)} {_fmt(a.gloss)}"
        )
    if scene.attributes:
        lines.append("")

    # Ground config
    g = scene.ground
    lines.append(
        f"g\t{_fmt(g.chkr)}  {g.gnd1} {g.gnd2}"
        f"\t{_fmt(g.alpha)} {_fmt(g.dift)} {_fmt(g.amb)}"
        f"\t{_fmt_rgb(g.sky)}"
    )
    lines.append("")

    # Lights
    for lt in scene.lights:
        lines.append(
            f"l\t{lt.atn}"
            f"\t{_fmt_vec3(lt.v)}"
            f"\t{_fmt(lt.r)}"
            f"\t{_fmt_rgb(lt.color)}"
        )
    if scene.lights:
        lines.append("")

    # Spheres
    for sp in scene.spheres:
        lines.append(
            f"p\t{sp.atr:2d}"
            f"\t{_fmt_vec3(sp.v)}"
            f"\t{_fmt(sp.r)}"
        )
    if scene.spheres:
        lines.append("")

    lines.append("e")
    lines.append("")

    return "\n".join(lines)


def write_hsh_file(scene: Scene, path: str | Path) -> None:
    """Write a Scene to a .Hsh file with CP932 encoding, CR+LF, and EOF."""
    text = write_hsh(scene)
    # Convert to CP932 with CR+LF line endings
    encoded = text.replace("\n", "\r\n").encode("cp932")
    # Append EOF marker
    encoded += b"\x1a"
    Path(path).write_bytes(encoded)
