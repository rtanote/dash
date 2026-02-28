"""Tests for the image converter (Phase 4)."""

import struct
import pytest
from pathlib import Path

from src.image_converter.converter import _5to8, decode_16bit_rgb

SAMPLES_DIR = Path(__file__).parent.parent / "samples"


class TestColorConversion:
    def test_5to8_zero(self):
        assert _5to8(0) == 0

    def test_5to8_max(self):
        assert _5to8(31) == 255

    def test_5to8_mid(self):
        # 16 -> (16<<3)|(16>>2) = 128+4 = 132
        assert _5to8(16) == 132

    def test_roundtrip_identity(self):
        """5-bit values should map to distinct 8-bit values."""
        values = [_5to8(i) for i in range(32)]
        assert len(set(values)) == 32  # all unique


class TestDecode16bit:
    def test_single_red_pixel(self):
        # X68000 GVRAM format: GGGGG RRRRR BBBBB 0
        # Pure red: R=31 at bits 10-6 -> 0x07C0
        word = 0b00000_11111_00000_0  # = 0x07C0
        data = struct.pack(">H", word)
        pixels = decode_16bit_rgb(data, 1, 1)
        assert pixels[0] == (255, 0, 0)

    def test_single_green_pixel(self):
        # Pure green: G=31 at bits 15-11 -> 0xF800
        word = 0b11111_00000_00000_0  # = 0xF800
        data = struct.pack(">H", word)
        pixels = decode_16bit_rgb(data, 1, 1)
        assert pixels[0] == (0, 255, 0)

    def test_single_blue_pixel(self):
        word = 0b00000_00000_11111_0  # = 0x003E
        data = struct.pack(">H", word)
        pixels = decode_16bit_rgb(data, 1, 1)
        assert pixels[0] == (0, 0, 255)

    def test_white_pixel(self):
        word = 0b11111_11111_11111_0  # = 0xFFFE
        data = struct.pack(">H", word)
        pixels = decode_16bit_rgb(data, 1, 1)
        assert pixels[0] == (255, 255, 255)

    def test_black_pixel(self):
        word = 0x0000
        data = struct.pack(">H", word)
        pixels = decode_16bit_rgb(data, 1, 1)
        assert pixels[0] == (0, 0, 0)


class TestConvertGLFile:
    def test_baslls_gl0_exists(self):
        """Verify the sample GL0 file is available for testing."""
        gl0 = SAMPLES_DIR / "BASLLS.GL0"
        assert gl0.exists()
        assert gl0.stat().st_size == 131072  # 256*256*2 = 128KB
