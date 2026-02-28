"""Parser for .Hsh scene files.

Replicates the fscanf-based parsing logic in hash.c read_data().
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Iterator

from .models import (
    Attribute,
    GroundConfig,
    Light,
    RGB,
    Scene,
    Sphere,
    SystemConfig,
    Vector3,
    ViewConfig,
)
from .tokenizer import tokenize


class ParseError(Exception):
    """Raised when a .Hsh file cannot be parsed."""


# Command characters that fscanf("%1s") would read as a new command
_COMMANDS = frozenset("svgalpeLe*")


class TokenStream:
    """Iterator wrapper with pushback, emulating fscanf behaviour.

    When fscanf("%lf", ...) encounters a non-numeric token it leaves that
    token in the stream and the target variable unmodified (0 from BSS).
    This class provides try_read_float / try_read_int that mirror this:
    on failure, the token is pushed back and a default value is returned.
    """

    def __init__(self, tokens: Iterator[str]):
        self._tokens = tokens
        self._pushback: deque[str] = deque()

    def next(self) -> str:
        if self._pushback:
            return self._pushback.popleft()
        try:
            return next(self._tokens)
        except StopIteration:
            raise ParseError("Unexpected end of file")

    def push(self, tok: str) -> None:
        self._pushback.appendleft(tok)

    def read_int(self) -> int:
        tok = self.next()
        try:
            return int(tok)
        except ValueError:
            try:
                return int(float(tok))
            except ValueError:
                # Like fscanf: push back and return 0
                self.push(tok)
                return 0

    def read_float(self) -> float:
        tok = self.next()
        try:
            return float(tok)
        except ValueError:
            # Like fscanf: push back and return 0.0
            self.push(tok)
            return 0.0

    def read_vec3(self) -> Vector3:
        return Vector3(self.read_float(), self.read_float(), self.read_float())

    def read_rgb(self) -> RGB:
        return RGB(self.read_float(), self.read_float(), self.read_float())

    def skip_comment(self) -> None:
        """Skip tokens until the closing '*' (matching hash.c comment logic)."""
        while True:
            try:
                tok = self.next()
            except ParseError:
                raise ParseError("Unterminated comment (missing closing '*')")
            if tok == "*":
                return

    def __iter__(self):
        return self

    def __next__(self) -> str:
        return self.next()


def parse_hsh(text: str) -> Scene:
    """Parse .Hsh text into a Scene object."""
    scene = Scene()
    stream = TokenStream(tokenize(text))

    try:
        while True:
            try:
                tok = stream.next()
            except ParseError:
                break  # End of tokens

            if tok == "e":
                break
            elif tok == "*":
                stream.skip_comment()
            elif tok == "s":
                scene.system = SystemConfig(
                    width=stream.read_int(),
                    height=stream.read_int(),
                    bit=stream.read_int(),
                    dither=stream.read_int(),
                    x1=stream.read_int(),
                    y1=stream.read_int(),
                    x2=stream.read_int(),
                    y2=stream.read_int(),
                    dx=stream.read_int(),
                    dy=stream.read_int(),
                    max_depth=stream.read_int(),
                    mesh=stream.read_int(),
                )
            elif tok == "v":
                scene.view = ViewConfig(
                    du=stream.read_float(),
                    vv=stream.read_vec3(),
                    ww=stream.read_vec3(),
                    eye=stream.read_vec3(),
                )
            elif tok == "g":
                scene.ground = GroundConfig(
                    chkr=stream.read_float(),
                    gnd1=stream.read_int(),
                    gnd2=stream.read_int(),
                    alpha=stream.read_float(),
                    dift=stream.read_float(),
                    amb=stream.read_float(),
                    sky=stream.read_rgb(),
                )
            elif tok == "a":
                attr = Attribute(
                    no=stream.read_int(),
                    color=stream.read_rgb(),
                    refl=stream.read_float(),
                    high=stream.read_float(),
                    gloss=stream.read_float(),
                )
                scene.attributes.append(attr)
            elif tok == "l":
                light = Light(
                    atn=stream.read_int(),
                    v=stream.read_vec3(),
                    r=stream.read_float(),
                    color=stream.read_rgb(),
                )
                scene.lights.append(light)
            elif tok == "p":
                sphere = Sphere(
                    atr=stream.read_int(),
                    v=stream.read_vec3(),
                    r=stream.read_float(),
                )
                scene.spheres.append(sphere)
            else:
                raise ParseError(f"Unknown command: '{tok}'")
    except ParseError:
        pass  # Allow partial files (like fscanf reaching EOF)

    return scene


def parse_hsh_file(path: str | Path) -> Scene:
    """Parse a .Hsh file from disk."""
    path = Path(path)
    text = path.read_bytes().decode("cp932", errors="replace")
    return parse_hsh(text)
