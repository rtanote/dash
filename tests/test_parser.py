"""Tests for the HASH parser library (Phase 1)."""

import pytest
from pathlib import Path

from src.hash_parser import parse_hsh, parse_hsh_file, write_hsh, Scene

SAMPLES_DIR = Path(__file__).parent.parent / "samples"


class TestParseBasic:
    """Test basic parsing functionality."""

    def test_parse_test_hsh(self):
        scene = parse_hsh_file(SAMPLES_DIR / "TEST.Hsh")
        assert scene.system.width == 64
        assert scene.system.height == 64
        assert scene.system.bit == 4
        assert scene.view.du == 150.0
        assert len(scene.lights) == 1
        assert scene.lights[0].atn == -1  # directional
        assert len(scene.attributes) == 1
        assert len(scene.spheres) == 1
        assert scene.spheres[0].r == 100.0

    def test_parse_pyramid_hsh(self):
        scene = parse_hsh_file(SAMPLES_DIR / "PYRAMID.Hsh")
        assert scene.system.width == 512
        assert scene.system.height == 512
        assert scene.system.bit == 16
        assert scene.system.mesh == 40
        assert scene.view.du == 80.0
        assert len(scene.lights) == 3  # 2 directional + 1 area (l with atn=2)
        assert len(scene.attributes) == 4
        assert len(scene.spheres) == 29

    def test_parse_baslls_hsh(self):
        scene = parse_hsh_file(SAMPLES_DIR / "BASLLS.Hsh")
        assert scene.system.width == 256
        assert scene.system.height == 256
        assert len(scene.lights) == 2
        assert len(scene.spheres) == 3
        # Area light (atn=1) should be a light
        assert scene.lights[1].atn == 1

    def test_parse_ring_hsh(self):
        scene = parse_hsh_file(SAMPLES_DIR / "RING.Hsh")
        assert scene.system.width == 256
        assert scene.system.height == 256
        assert len(scene.attributes) == 13
        assert len(scene.spheres) == 11  # 10 ring + 1 mirror ball

    def test_comment_handling(self):
        """Comments between * markers should be skipped."""
        text = "* this is a comment * s 64 64 4 0 0 0 63 63 1 1 0 0 e"
        scene = parse_hsh(text)
        assert scene.system.width == 64

    def test_inline_comment(self):
        """Comments can appear inline after data."""
        text = """
        s 64 64 4 0 0 0 63 63 1 1 0 0
        v 100 0 0 1 0 0 0 0 0 20
        a 0 .3 .2 .8 .001 700 16 * comment about attribute *
        g 100. 1 2 1000. 0.2 0.4 0.6 0.8 1.0
        e
        """
        scene = parse_hsh(text)
        assert len(scene.attributes) == 1
        assert scene.attributes[0].gloss == 16.0

    def test_missing_sky_b(self):
        """TEST.Hsh has only 8 values in g line (sky.b missing).

        fscanf leaves sky.b at 0 when it hits a non-numeric token.
        """
        text = """
        s 64 64 4 0 0 0 63 63 1 1 0 0
        v 100 0 0 1 0 0 0 0 0 20
        g 100. 1 2 1000. 0.2 0.4 0.6 1.0
        p 0 0 0 0 100
        e
        """
        scene = parse_hsh(text)
        assert scene.ground.sky.r == 0.6
        assert scene.ground.sky.g == 1.0
        assert scene.ground.sky.b == 0.0  # missing, defaults to 0
        assert len(scene.spheres) == 1  # 'p' not consumed by 'g'


class TestRoundTrip:
    """Test parse -> write -> parse round-trip for all samples."""

    @pytest.mark.parametrize("filename", [
        "TEST.Hsh", "PYRAMID.Hsh", "BASLLS.Hsh", "RING.Hsh",
    ])
    def test_roundtrip(self, filename):
        """Parse a file, write it, re-parse, and compare."""
        original = parse_hsh_file(SAMPLES_DIR / filename)
        text = write_hsh(original)
        reparsed = parse_hsh(text)

        # Compare system config
        assert reparsed.system.width == original.system.width
        assert reparsed.system.height == original.system.height
        assert reparsed.system.bit == original.system.bit
        assert reparsed.system.mesh == original.system.mesh

        # Compare view
        assert reparsed.view.du == pytest.approx(original.view.du)
        assert reparsed.view.eye.x == pytest.approx(original.view.eye.x)
        assert reparsed.view.eye.y == pytest.approx(original.view.eye.y)
        assert reparsed.view.eye.z == pytest.approx(original.view.eye.z)

        # Compare counts
        assert len(reparsed.attributes) == len(original.attributes)
        assert len(reparsed.lights) == len(original.lights)
        assert len(reparsed.spheres) == len(original.spheres)

        # Compare attribute values
        for orig_a, new_a in zip(original.attributes, reparsed.attributes):
            assert new_a.no == orig_a.no
            assert new_a.color.r == pytest.approx(orig_a.color.r, abs=1e-4)
            assert new_a.refl == pytest.approx(orig_a.refl, abs=1e-4)

        # Compare sphere positions
        for orig_s, new_s in zip(original.spheres, reparsed.spheres):
            assert new_s.atr == orig_s.atr
            assert new_s.v.x == pytest.approx(orig_s.v.x, abs=1e-4)
            assert new_s.v.y == pytest.approx(orig_s.v.y, abs=1e-4)
            assert new_s.v.z == pytest.approx(orig_s.v.z, abs=1e-4)
            assert new_s.r == pytest.approx(orig_s.r, abs=1e-4)
