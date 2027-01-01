"""Grey iris: dark at the top, fading into color at the bottom."""

import lucia_eyes
import numpy as np

from .tone import smoothstep

IRIS_COLOR = np.array([0.60, 0.625, 0.655])
MIN_BRIGHTNESS = 0.015


def recolor(raw, levels, _settings, codec, step=1):
    """Drop-in replacement for lucia_eyes.change()."""
    out = bytearray(raw)
    report = []
    for width, height, block_log2, offset in levels:
        columns, rows = width // 4, height // 4
        size = columns * rows * 16
        swizzled = block_log2 >= 8
        span = len(codec.swizzle_gfx10(bytes(size), columns, rows, 16, 0, block_log2)) if swizzled else size
        old = raw[offset:offset + span]
        linear = codec.unswizzle_gfx10(old, columns, rows, 16, 0, block_log2) if swizzled else old

        yy, xx = np.mgrid[:rows, :columns]
        y = (yy + 0.5) / rows - 0.5
        radius = np.hypot((xx + 0.5) / columns - 0.5, y)
        weight = 1 - smoothstep(0.190, 0.215, radius)
        brightness = smoothstep(-0.025, 0.085, y) * (1 - 0.75 * smoothstep(0.160, 0.195, radius))
        brightness = np.maximum(brightness, MIN_BRIGHTNESS)

        new = b"".join(
            lucia_eyes._endpoint_block(
                linear[i * 16:i * 16 + 16], float(weight.flat[i]), IRIS_COLOR * float(brightness.flat[i]), step
            )
            for i in range(weight.size)
        )
        if swizzled:
            packed = np.frombuffer(codec.swizzle_gfx10(new, columns, rows, 16, 0, block_log2), np.uint8)
            used = np.frombuffer(codec.swizzle_gfx10(b"\xff" * size, columns, rows, 16, 0, block_log2), np.uint8)
            new = np.where(used, packed, np.frombuffer(old, np.uint8)).tobytes()
        out[offset:offset + span] = new
        report.append({"size": width})
    return bytes(out), report
