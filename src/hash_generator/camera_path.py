"""Camera path definition and JSON I/O.

Matches the camera path JSON schema defined in design.md section 2.2.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from src.hash_parser.models import Vector3
from .spline import CatmullRomSpline, Easing, apply_easing


@dataclass
class Keyframe:
    """A single camera keyframe."""

    time: float  # seconds
    eye: Vector3 = field(default_factory=Vector3)
    look_at: Vector3 = field(default_factory=Vector3)
    du: float = 80.0
    up: Vector3 = field(default_factory=lambda: Vector3(0, 0, 1))
    easing: Easing = Easing.EASE_IN_OUT


@dataclass
class RenderSettings:
    """Override render settings for generated .Hsh files."""

    width: int | None = None
    height: int | None = None
    bit: int | None = None
    mesh: int | None = None
    dx: int | None = None
    dy: int | None = None


@dataclass
class CameraPath:
    """Complete camera path with interpolation settings."""

    scene_file: str = ""
    fps: int = 15
    duration: float = 10.0
    interpolation: str = "catmull_rom"
    tension: float = 0.5
    keyframes: list[Keyframe] = field(default_factory=list)
    render_settings: RenderSettings = field(default_factory=RenderSettings)

    @property
    def total_frames(self) -> int:
        return int(self.duration * self.fps)

    def evaluate(self, time: float) -> tuple[Vector3, Vector3, float, Vector3]:
        """Evaluate camera at a given time, returning (eye, look_at, du, up)."""
        if not self.keyframes:
            return Vector3(), Vector3(), 80.0, Vector3(0, 0, 1)
        if len(self.keyframes) == 1:
            kf = self.keyframes[0]
            return kf.eye, kf.look_at, kf.du, kf.up

        # Find surrounding keyframes and compute normalised t
        kfs = sorted(self.keyframes, key=lambda k: k.time)
        total_dur = kfs[-1].time - kfs[0].time
        if total_dur <= 0:
            kf = kfs[0]
            return kf.eye, kf.look_at, kf.du, kf.up

        # Build splines for eye, look_at, du
        eye_spline = CatmullRomSpline(
            [kf.eye for kf in kfs], self.tension
        )
        lookat_spline = CatmullRomSpline(
            [kf.look_at for kf in kfs], self.tension
        )
        up_spline = CatmullRomSpline(
            [kf.up for kf in kfs], self.tension
        )

        # Global t in [0, 1]
        t_global = max(0.0, min(1.0, (time - kfs[0].time) / total_dur))

        # Find which segment we're in for easing
        for i in range(len(kfs) - 1):
            t_start = (kfs[i].time - kfs[0].time) / total_dur
            t_end = (kfs[i + 1].time - kfs[0].time) / total_dur
            if t_global <= t_end or i == len(kfs) - 2:
                seg_t = (t_global - t_start) / (t_end - t_start) if t_end > t_start else 0
                eased = apply_easing(seg_t, kfs[i].easing)
                t_global = t_start + eased * (t_end - t_start)
                break

        eye = eye_spline.evaluate(t_global)
        look_at = lookat_spline.evaluate(t_global)
        up = up_spline.evaluate(t_global)

        # Linearly interpolate du
        du_values = [kf.du for kf in kfs]
        idx = t_global * (len(du_values) - 1)
        i = int(idx)
        if i >= len(du_values) - 1:
            du = du_values[-1]
        else:
            frac = idx - i
            du = du_values[i] + (du_values[i + 1] - du_values[i]) * frac

        return eye, look_at, du, up


def load_camera_path(path: str | Path) -> CameraPath:
    """Load a camera path from JSON."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))

    cam_data = data.get("camera_path", {})
    kfs = []
    for kf_data in cam_data.get("keyframes", []):
        eye_vals = kf_data.get("eye", [0, 0, 0])
        la_vals = kf_data.get("look_at", [0, 0, 0])
        up_vals = kf_data.get("up", [0, 0, 1])
        kfs.append(Keyframe(
            time=kf_data["time"],
            eye=Vector3(*eye_vals),
            look_at=Vector3(*la_vals),
            du=kf_data.get("du", 80.0),
            up=Vector3(*up_vals),
            easing=Easing(kf_data.get("easing", "ease_in_out")),
        ))

    rs_data = data.get("render_settings", {})
    rs = RenderSettings(
        width=rs_data.get("width"),
        height=rs_data.get("height"),
        bit=rs_data.get("bit"),
        mesh=rs_data.get("mesh"),
        dx=rs_data.get("dx"),
        dy=rs_data.get("dy"),
    )

    return CameraPath(
        scene_file=data.get("scene_file", ""),
        fps=data.get("fps", 15),
        duration=data.get("duration", 10.0),
        interpolation=cam_data.get("interpolation", "catmull_rom"),
        tension=cam_data.get("tension", 0.5),
        keyframes=kfs,
        render_settings=rs,
    )
