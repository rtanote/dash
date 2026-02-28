"""Tests for the HASH file generator (Phase 2)."""

import json
import pytest
from pathlib import Path

from src.hash_parser import parse_hsh_file, parse_hsh
from src.hash_generator.camera_path import CameraPath, Keyframe, load_camera_path
from src.hash_generator.spline import CatmullRomSpline, Easing, apply_easing
from src.hash_generator.generator import generate_frames
from src.hash_parser.models import Vector3

SAMPLES_DIR = Path(__file__).parent.parent / "samples"


class TestEasing:
    def test_linear(self):
        assert apply_easing(0.0, Easing.LINEAR) == 0.0
        assert apply_easing(0.5, Easing.LINEAR) == 0.5
        assert apply_easing(1.0, Easing.LINEAR) == 1.0

    def test_ease_in_out_endpoints(self):
        assert apply_easing(0.0, Easing.EASE_IN_OUT) == pytest.approx(0.0)
        assert apply_easing(1.0, Easing.EASE_IN_OUT) == pytest.approx(1.0)

    def test_ease_in_out_midpoint(self):
        assert apply_easing(0.5, Easing.EASE_IN_OUT) == pytest.approx(0.5)


class TestCatmullRomSpline:
    def test_single_point(self):
        spline = CatmullRomSpline([Vector3(1, 2, 3)])
        result = spline.evaluate(0.5)
        assert result.x == 1.0
        assert result.y == 2.0
        assert result.z == 3.0

    def test_two_points_lerp(self):
        spline = CatmullRomSpline([Vector3(0, 0, 0), Vector3(10, 10, 10)])
        result = spline.evaluate(0.5)
        assert result.x == pytest.approx(5.0)
        assert result.y == pytest.approx(5.0)

    def test_endpoints(self):
        points = [Vector3(0, 0, 0), Vector3(5, 5, 5), Vector3(10, 0, 10)]
        spline = CatmullRomSpline(points)
        start = spline.evaluate(0.0)
        end = spline.evaluate(1.0)
        assert start.x == pytest.approx(0.0)
        assert end.x == pytest.approx(10.0)


class TestCameraPath:
    def test_evaluate_single_keyframe(self):
        cp = CameraPath(keyframes=[
            Keyframe(time=0.0, eye=Vector3(1, 2, 3)),
        ])
        eye, _, _, _ = cp.evaluate(0.0)
        assert eye.x == 1.0

    def test_evaluate_two_keyframes(self):
        cp = CameraPath(keyframes=[
            Keyframe(time=0.0, eye=Vector3(0, 0, 0)),
            Keyframe(time=10.0, eye=Vector3(100, 0, 0)),
        ])
        eye, _, _, _ = cp.evaluate(5.0)
        # With ease_in_out, midpoint should still be roughly 50
        assert 20 < eye.x < 80

    def test_total_frames(self):
        cp = CameraPath(fps=15, duration=10.0)
        assert cp.total_frames == 150


class TestGenerateFrames:
    def test_generate_basic(self, tmp_path):
        template = parse_hsh_file(SAMPLES_DIR / "TEST.Hsh")
        cp = CameraPath(
            fps=5,
            duration=2.0,
            keyframes=[
                Keyframe(time=0.0, eye=Vector3(-60, 0, 20)),
                Keyframe(time=2.0, eye=Vector3(60, 0, 20)),
            ],
        )

        files = generate_frames(cp, template, tmp_path)
        assert len(files) == 10  # 5fps * 2s
        assert all(f.exists() for f in files)
        assert files[0].name == "frame0001.Hsh"
        assert files[-1].name == "frame0010.Hsh"

        # Verify generated files can be parsed
        first = parse_hsh_file(files[0])
        last = parse_hsh_file(files[-1])

        # Camera should have moved
        assert first.view.eye.x != last.view.eye.x
