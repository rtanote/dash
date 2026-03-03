"""Convert parser/generator data models to JSON-serializable dicts."""

from __future__ import annotations

from src.hash_parser.models import (
    Attribute, GroundConfig, Light, RGB, Scene, Sphere,
    SystemConfig, Vector3, ViewConfig,
)


def _vec3(v: Vector3) -> list[float]:
    return [v.x, v.y, v.z]


def _rgb(c: RGB) -> list[float]:
    return [c.r, c.g, c.b]


def scene_to_dict(scene: Scene) -> dict:
    """Convert a Scene to a JSON-serializable dict."""
    return {
        "system": {
            "width": scene.system.width,
            "height": scene.system.height,
            "bit": scene.system.bit,
            "mesh": scene.system.mesh,
        },
        "view": {
            "du": scene.view.du,
            "vv": _vec3(scene.view.vv),
            "ww": _vec3(scene.view.ww),
            "eye": _vec3(scene.view.eye),
        },
        "ground": {
            "chkr": scene.ground.chkr,
            "gnd1": scene.ground.gnd1,
            "gnd2": scene.ground.gnd2,
            "amb": scene.ground.amb,
            "sky": _rgb(scene.ground.sky),
        },
        "attributes": [
            {
                "no": a.no,
                "color": _rgb(a.color),
                "refl": a.refl,
                "high": a.high,
                "gloss": a.gloss,
            }
            for a in scene.attributes
        ],
        "lights": [
            {
                "atn": l.atn,
                "v": _vec3(l.v),
                "r": l.r,
                "color": _rgb(l.color),
            }
            for l in scene.lights
        ],
        "spheres": [
            {
                "atr": s.atr,
                "v": _vec3(s.v),
                "r": s.r,
            }
            for s in scene.spheres
        ],
    }
