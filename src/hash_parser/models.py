"""Data models for HASH scene description."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass
class RGB:
    r: float = 0.0
    g: float = 0.0
    b: float = 0.0


@dataclass
class SystemConfig:
    """'s' command - system configuration."""

    width: int = 512
    height: int = 512
    bit: int = 16
    dither: int = 0
    x1: int = 0
    y1: int = 0
    x2: int = 511
    y2: int = 511
    dx: int = 1
    dy: int = 1
    max_depth: int = 3  # 'max' in source - recursive ray depth
    mesh: int = 0  # penumbra raster size


@dataclass
class ViewConfig:
    """'v' command - camera/view configuration.

    Values stored here are the raw .Hsh file values (before HASH.X internal
    transforms). In the file:
      du   = half-screen width (controls FOV)
      vv   = up vector (before re-orthogonalisation)
      ww   = look-at point (reference point)
      eye  = camera position
    """

    du: float = 80.0
    vv: Vector3 = field(default_factory=Vector3)
    ww: Vector3 = field(default_factory=Vector3)  # look-at point
    eye: Vector3 = field(default_factory=Vector3)


@dataclass
class GroundConfig:
    """'g' command - ground / environment configuration."""

    chkr: float = 0.0  # checkerboard grid size (<=0 for no checker)
    gnd1: int = 0  # checker attribute 1
    gnd2: int = 0  # checker attribute 2
    alpha: float = 0.0  # fog half-distance (0 = no fog, stored as raw value)
    dift: float = 0.0  # diffusion coefficient
    amb: float = 0.0  # ambient light intensity
    sky: RGB = field(default_factory=RGB)


@dataclass
class Attribute:
    """'a' command - surface attribute."""

    no: int = 0
    color: RGB = field(default_factory=RGB)
    refl: float = 0.0  # specular reflectance
    high: float = 0.0  # highlight intensity
    gloss: float = 0.0  # glossiness (Blinn exponent)


@dataclass
class Light:
    """'l' command - light source.

    atn < 0: directional (infinite) light
      - v is direction vector (normalised by HASH.X)
      - r is apparent angular size in degrees
    atn >= 0: spherical (area) light
      - v is centre position
      - r is radius
      - also registered as a sphere with attribute number = atn
    """

    atn: int = -1
    v: Vector3 = field(default_factory=Vector3)
    r: float = 0.0
    color: RGB = field(default_factory=RGB)


@dataclass
class Sphere:
    """'p' command - sphere primitive."""

    atr: int = 0
    v: Vector3 = field(default_factory=Vector3)
    r: float = 0.0


@dataclass
class Scene:
    """Complete HASH scene, representing all data in a .Hsh file."""

    system: SystemConfig = field(default_factory=SystemConfig)
    view: ViewConfig = field(default_factory=ViewConfig)
    ground: GroundConfig = field(default_factory=GroundConfig)
    attributes: list[Attribute] = field(default_factory=list)
    lights: list[Light] = field(default_factory=list)
    spheres: list[Sphere] = field(default_factory=list)
