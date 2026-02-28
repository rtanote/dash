"""Catmull-Rom spline interpolation with easing curves.

Implements the drone-like inertial camera motion described in the design doc.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Sequence

from src.hash_parser.models import Vector3


class Easing(Enum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"


def apply_easing(t: float, easing: Easing) -> float:
    """Apply easing curve to normalised parameter t in [0, 1]."""
    if easing == Easing.LINEAR:
        return t
    elif easing == Easing.EASE_IN:
        return t * t
    elif easing == Easing.EASE_OUT:
        return 1.0 - (1.0 - t) ** 2
    elif easing == Easing.EASE_IN_OUT:
        if t < 0.5:
            return 2.0 * t * t
        return 1.0 - (-2.0 * t + 2.0) ** 2 / 2.0
    return t


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _vec_lerp(a: Vector3, b: Vector3, t: float) -> Vector3:
    return Vector3(_lerp(a.x, b.x, t), _lerp(a.y, b.y, t), _lerp(a.z, b.z, t))


def catmull_rom(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3,
                t: float, tension: float = 0.5) -> Vector3:
    """Evaluate a Catmull-Rom spline segment at parameter t in [0, 1].

    tension=0.5 gives a standard Catmull-Rom; tension=0 gives a
    straight line; tension=1 gives maximum curvature.
    """
    t2 = t * t
    t3 = t2 * t

    # Catmull-Rom basis with tension
    s = tension
    m1x = s * (p2.x - p0.x)
    m1y = s * (p2.y - p0.y)
    m1z = s * (p2.z - p0.z)
    m2x = s * (p3.x - p1.x)
    m2y = s * (p3.y - p1.y)
    m2z = s * (p3.z - p1.z)

    a0 = 2 * t3 - 3 * t2 + 1
    a1 = t3 - 2 * t2 + t
    a2 = -2 * t3 + 3 * t2
    a3 = t3 - t2

    return Vector3(
        a0 * p1.x + a1 * m1x + a2 * p2.x + a3 * m2x,
        a0 * p1.y + a1 * m1y + a2 * p2.y + a3 * m2y,
        a0 * p1.z + a1 * m1z + a2 * p2.z + a3 * m2z,
    )


@dataclass
class CatmullRomSpline:
    """Multi-segment Catmull-Rom spline through a sequence of 3D points."""

    points: list[Vector3]
    tension: float = 0.5

    def evaluate(self, t: float) -> Vector3:
        """Evaluate spline at global parameter t in [0, 1]."""
        n = len(self.points) - 1
        if n <= 0:
            return self.points[0] if self.points else Vector3()
        if n == 1:
            return _vec_lerp(self.points[0], self.points[1], t)

        # Map t to segment index and local parameter
        t = max(0.0, min(1.0, t))
        seg = t * n
        i = int(seg)
        if i >= n:
            i = n - 1
        local_t = seg - i

        # Phantom points at boundaries (reflect)
        def pt(idx: int) -> Vector3:
            if idx < 0:
                # Reflect: p[-1] = 2*p[0] - p[1]
                p = self.points
                return Vector3(2 * p[0].x - p[1].x,
                               2 * p[0].y - p[1].y,
                               2 * p[0].z - p[1].z)
            if idx >= len(self.points):
                p = self.points
                last = len(p) - 1
                return Vector3(2 * p[last].x - p[last - 1].x,
                               2 * p[last].y - p[last - 1].y,
                               2 * p[last].z - p[last - 1].z)
            return self.points[idx]

        return catmull_rom(pt(i - 1), pt(i), pt(i + 1), pt(i + 2),
                           local_t, self.tension)
