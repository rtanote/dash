"""Generate per-frame .Hsh files from a template scene and camera path."""

from __future__ import annotations

import copy
from pathlib import Path

from src.hash_parser import Scene, ViewConfig, parse_hsh_file, write_hsh_file
from .camera_path import CameraPath


def generate_frames(
    camera_path: CameraPath,
    template_scene: Scene,
    output_dir: str | Path,
) -> list[Path]:
    """Generate numbered .Hsh files with interpolated camera parameters.

    Returns a list of generated file paths.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    total = camera_path.total_frames
    if total <= 0:
        return []

    kfs = sorted(camera_path.keyframes, key=lambda k: k.time)
    t_start = kfs[0].time if kfs else 0.0

    generated: list[Path] = []

    for frame_idx in range(total):
        time = t_start + frame_idx / camera_path.fps

        eye, look_at, du, up = camera_path.evaluate(time)

        # Deep copy the template and replace the view config
        scene = copy.deepcopy(template_scene)
        scene.view = ViewConfig(du=du, vv=up, ww=look_at, eye=eye)

        # Apply render setting overrides
        rs = camera_path.render_settings
        if rs.width is not None:
            scene.system.width = rs.width
        if rs.height is not None:
            scene.system.height = rs.height
        if rs.bit is not None:
            scene.system.bit = rs.bit
        if rs.mesh is not None:
            scene.system.mesh = rs.mesh
        if rs.dx is not None:
            scene.system.dx = rs.dx
        if rs.dy is not None:
            scene.system.dy = rs.dy
        # Update draw range to match resolution
        if rs.width is not None:
            scene.system.x2 = scene.system.width - 1
        if rs.height is not None:
            scene.system.y2 = scene.system.height - 1

        filename = output_dir / f"frame{frame_idx + 1:04d}.Hsh"
        write_hsh_file(scene, filename)
        generated.append(filename)

    return generated
