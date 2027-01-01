"""Texture and stream encoding helpers."""

import deflate
import numpy as np


def _solid_color_table(levels):
    """For each 8-bit value, the endpoint pair whose 2/3 + 1/3 blend is closest."""
    i = np.arange(levels)
    expanded = (i << 3) | (i >> 2) if levels == 32 else (i << 2) | (i >> 4)
    a, b = np.meshgrid(expanded, expanded, indexing="ij")
    blend = (2 * a + b) / 3
    table = np.zeros((256, 2), int)
    for value in range(256):
        cost = np.abs(blend - value) + np.abs(a - b) * 0.012
        table[value] = np.unravel_index(cost.argmin(), cost.shape)
    return table


_TABLE_5BIT = _solid_color_table(32)
_TABLE_6BIT = _solid_color_table(64)


def smooth_bc1_encoder(encode):
    """Wrap a BC1 encoder so that nearly flat blocks keep their exact tone.

    Plain 5:6:5 endpoints tint smooth skin and leave blotches.
    """

    def encode_bc(image, fmt, flat_thr=0):
        encoded = encode(image, fmt, flat_thr=flat_thr)
        height, width = image.shape[:2]
        if fmt != "bc1" or height < 8:
            return encoded

        blocks = np.frombuffer(encoded, np.uint8).reshape(-1, 8).copy()
        pixels = np.asarray(image)[..., :3].astype(float)
        pixels = pixels.reshape(height // 4, 4, width // 4, 4, 3)
        pixels = pixels.transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3)
        flat = np.ptp(pixels, axis=1).max(axis=1) <= 10 + flat_thr * 1.2

        step = 1 + flat_thr // 5
        color = np.clip(np.rint(pixels.mean(axis=1) / step) * step, 0, 255).astype(int)
        red, green, blue = _TABLE_5BIT[color[:, 0]], _TABLE_6BIT[color[:, 1]], _TABLE_5BIT[color[:, 2]]
        first = (red[:, 0] << 11) | (green[:, 0] << 5) | blue[:, 0]
        second = (red[:, 1] << 11) | (green[:, 1] << 5) | blue[:, 1]

        # BC1 uses its four-color mode only when the first endpoint is larger.
        swap = first < second
        high, low = np.where(swap, second, first), np.where(swap, first, second)
        index = np.where(first == second, 0x00, np.where(swap, 0xFF, 0xAA))
        solid = np.stack([high & 255, high >> 8, low & 255, low >> 8, index, index, index, index], axis=1)
        blocks[flat] = solid.astype(np.uint8)[flat]
        return blocks.tobytes()

    return encode_bc


def compress_to_slot(raw, slot, name):
    """zlib-compress a stream and pad it to the size of its original slot."""
    data = deflate.zlib_compress(bytes(raw), 12)
    if len(data) > slot:
        import zopfli.zlib

        data = zopfli.zlib.compress(bytes(raw), numiterations=10)
    if len(data) > slot:
        raise RuntimeError(f"{name} does not fit its slot: {len(data)} > {slot} bytes")
    return data + bytes(slot - len(data))
