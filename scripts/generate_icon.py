"""Pure-Python multi-resolution Windows .ico generator for the Folio brand logo.

Generates static/app_icon.ico (16x16, 32x32, 48x48, 128x128, 256x256 PNG-in-ICO)
using only the Python standard library (zero Pillow/ImageMagick dependency).
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

Color = tuple[int, int, int, int]


def _blend(dst: Color, src: Color) -> Color:
    """Alpha-blend src RGBA over dst RGBA."""
    sa = src[3] / 255.0
    if sa <= 0.0:
        return dst
    if sa >= 1.0:
        return src
    da = dst[3] / 255.0
    out_a = sa + da * (1.0 - sa)
    if out_a <= 0.0:
        return (0, 0, 0, 0)
    r = int((src[0] * sa + dst[0] * da * (1.0 - sa)) / out_a)
    g = int((src[1] * sa + dst[1] * da * (1.0 - sa)) / out_a)
    b = int((src[2] * sa + dst[2] * da * (1.0 - sa)) / out_a)
    return (r, g, b, int(out_a * 255))


def _rounded_rect_alpha(x: float, y: float, w: float, h: float, r: float) -> float:
    """Signed distance antialiasing for a rounded rectangle in [0..1] coordinates."""
    qx = abs(x - 0.5) - (w * 0.5 - r)
    qy = abs(y - 0.5) - (h * 0.5 - r)
    outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
    inside = min(max(qx, qy), 0.0)
    dist = outside + inside - r
    return max(0.0, min(1.0, 0.5 - dist * 90.0))


def _sample_logo_pixel(u: float, v: float) -> Color:
    """Evaluate the Folio open-book + AI sparkle logo at normalized coordinates (u, v)."""
    # Background squircle plate (#fdf1ee -> #f5dbd3 subtle diagonal gradient)
    plate_a = _rounded_rect_alpha(u, v, 0.94, 0.94, 0.24)
    if plate_a <= 0.0:
        return (0, 0, 0, 0)

    t = (u + v) * 0.5
    bg_r = int(253 - 8 * t)
    bg_g = int(241 - 22 * t)
    bg_b = int(238 - 27 * t)
    pixel: Color = (bg_r, bg_g, bg_b, int(plate_a * 255))

    # Open book pages: two slightly tilted curved leaves meeting at the spine (u = 0.5)
    # Left page (Terracota #e34b22 -> #f0653e)
    if 0.19 <= u <= 0.485:
        slope = (u - 0.19) / (0.485 - 0.19)
        top_y = 0.355 + 0.055 * (slope ** 1.6)
        bot_y = 0.665 + 0.055 * (slope ** 1.6)
        if top_y <= v <= bot_y:
            edge = min(u - 0.19, 0.485 - u, v - top_y, bot_y - v)
            alpha = min(1.0, max(0.0, edge * 140.0))
            pr = int(227 + 16 * slope)
            pg = int(75 + 24 * slope)
            pb = int(34 + 26 * slope)
            pixel = _blend(pixel, (pr, pg, pb, int(alpha * 255)))

            # Subtle cream page lines on left leaf
            rel_y = (v - top_y) / max(0.001, bot_y - top_y)
            if 0.25 <= slope <= 0.80 and (0.28 <= rel_y <= 0.35 or 0.52 <= rel_y <= 0.59):
                pixel = _blend(pixel, (253, 241, 238, 175))

    # Right page (Deep Espresso #230b04)
    if 0.515 <= u <= 0.81:
        slope = (0.81 - u) / (0.81 - 0.515)
        top_y = 0.355 + 0.055 * (slope ** 1.6)
        bot_y = 0.665 + 0.055 * (slope ** 1.6)
        if top_y <= v <= bot_y:
            edge = min(u - 0.515, 0.81 - u, v - top_y, bot_y - v)
            alpha = min(1.0, max(0.0, edge * 140.0))
            pixel = _blend(pixel, (35, 11, 4, int(alpha * 255)))

            # Lime accent line + subtle cream line on right leaf
            rel_y = (v - top_y) / max(0.001, bot_y - top_y)
            if 0.25 <= slope <= 0.80 and 0.28 <= rel_y <= 0.35:
                pixel = _blend(pixel, (205, 239, 127, 230))
            elif 0.25 <= slope <= 0.80 and 0.52 <= rel_y <= 0.59:
                pixel = _blend(pixel, (253, 241, 238, 130))

    # 4-point AI sparkle centered above the book spine (0.50, 0.255)
    sx = abs(u - 0.50) / 0.115
    sy = abs(v - 0.255) / 0.115
    if sx < 1.3 and sy < 1.3:
        # Superellipse astroid (p = 0.55) produces a crisp 4-point star
        star_val = (sx ** 0.55) + (sy ** 0.55)
        if star_val <= 1.12:
            if star_val <= 0.94:
                # Bright lime-to-green gradient inside sparkle
                gt = min(1.0, (u - 0.40) / 0.20)
                sr = int(205 - 90 * max(0.0, gt))
                sg = int(239 - 7 * max(0.0, gt))
                sb = int(127 - 51 * max(0.0, gt))
                pixel = _blend(pixel, (sr, sg, sb, 255))
            else:
                # Crisp dark outline around sparkle
                out_a = min(1.0, max(0.0, (1.12 - star_val) * 14.0))
                pixel = _blend(pixel, (35, 11, 4, int(out_a * 255)))

    return pixel


def _encode_png(size: int) -> bytes:
    """Render a size x size RGBA PNG image using 2x2 supersampling."""
    rows = bytearray()
    for py in range(size):
        rows.append(0)  # PNG filter type 0 (None)
        for px in range(size):
            r_sum = g_sum = b_sum = a_sum = 0
            # 2x2 supersampling for crisp edges at small Windows icon sizes
            for oy in (0.25, 0.75):
                for ox in (0.25, 0.75):
                    u = (px + ox) / size
                    v = (py + oy) / size
                    r, g, b, a = _sample_logo_pixel(u, v)
                    r_sum += r * a
                    g_sum += g * a
                    b_sum += b * a
                    a_sum += a
            avg_a = a_sum // 4
            if a_sum > 0:
                rows.extend((r_sum // a_sum, g_sum // a_sum, b_sum // a_sum, avg_a))
            else:
                rows.extend((0, 0, 0, 0))

    def _chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def generate_ico_file(output_path: Path, sizes: tuple[int, ...] = (16, 32, 48, 128, 256)) -> Path:
    """Write a valid multi-size Windows .ico file containing embedded PNG frames."""
    png_frames = [(size, _encode_png(size)) for size in sizes]
    header = struct.pack("<HHH", 0, 1, len(png_frames))

    directory_entries = bytearray()
    offset = 6 + 16 * len(png_frames)
    image_blobs = bytearray()

    for size, png_data in png_frames:
        dim_byte = 0 if size >= 256 else size
        directory_entries.extend(
            struct.pack(
                "<BBBBHHII",
                dim_byte,
                dim_byte,
                0,
                0,
                1,
                32,
                len(png_data),
                offset,
            )
        )
        offset += len(png_data)
        image_blobs.extend(png_data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(header + bytes(directory_entries) + bytes(image_blobs))
    return output_path


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    ico_target = project_root / "static" / "app_icon.ico"
    generate_ico_file(ico_target)
    print(f"Generated Folio icon: {ico_target}")
