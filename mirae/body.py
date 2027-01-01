"""Body skin tone.

The two largest mips are recolored in place. The smaller ones are rebuilt from
the full-size mip, so no external texture decoder is needed.
"""

import zlib

import body_hsl
import game_inject
import numpy as np
from PIL import Image

from .tone import apply_tone

WIDTH, HEIGHT = 512, 1024
BC7_SRGB = 99
QUANTIZATION_STEPS = (1, 2, 3, 4, 6, 8)
FLAT_THRESHOLDS = (0, 4, 8, 14, 22, 34, 48)

# Chunks run from the smallest mips to the full-size one: (mip, offset, block log2).
SMALL_MIPS = {
    1: ((2, 0, 12),),
    0: ((3, 4096, 12), (4, 2048, 10), (5, 1536, 9), (6, 1280, 8), (7, 1024, 8)),
}


def _read_stock_chunks(game, texture):
    chunks = []
    with (game / texture["rel"]).open("rb") as file:
        for chunk in texture["chunks"]:
            file.seek(chunk["physical"])
            data = file.read(chunk["slot"])
            if body_hsl.sha(data) != chunk["sha256"]:
                raise RuntimeError(f"{texture['label']} is not the original texture")
            chunks.append(data)
    return chunks


def _recolor_large_mip(chunk, data, mip):
    """Return the compressed mip and its original pixels."""
    width, height = WIDTH >> mip, HEIGHT >> mip
    raw = zlib.decompress(data[:chunk["slot"] - chunk["pad"]])
    linear = game_inject.unswizzle_gfx10(raw, width // 4, height // 4, 16, 0, 12)
    for step in QUANTIZATION_STEPS:
        recolored = body_hsl.endpoints(linear, 0, 0, 0, step)
        raw = game_inject.swizzle_gfx10(recolored, width // 4, height // 4, 16, 0, 12)
        packed = body_hsl.compressor(raw)
        if len(packed) <= chunk["slot"]:
            return raw, packed, game_inject._decode_bc7_rgba(linear, width, height, BC7_SRGB)
    raise RuntimeError("body texture does not fit its slot")


def _rebuild_small_mips(chunk, image, mips):
    for threshold in FLAT_THRESHOLDS:
        raw = bytearray(chunk["virtual_span"])
        for mip, offset, block_log2 in mips:
            width, height = WIDTH >> mip, HEIGHT >> mip
            pixels = np.asarray(image.resize((width, height), Image.BOX)).copy()
            encoded = game_inject.encode_bc(pixels, "bc7", flat_thr=threshold)
            if mip < 6:
                encoded = game_inject.swizzle_gfx10(encoded, width // 4, height // 4, 16, 0, block_log2)
            raw[offset:offset + len(encoded)] = encoded
        packed = body_hsl.compressor(bytes(raw))
        if len(packed) <= chunk["slot"]:
            return bytes(raw), packed
    raise RuntimeError("small body mips do not fit their slot")


def prepare(game):
    """Recolor Lucia's body textures in memory. Nothing is written here."""
    prepared = []
    for texture in body_hsl.TARGETS:
        if not texture["label"].startswith("lucia"):
            continue
        chunks, stock = texture["chunks"], _read_stock_chunks(game, texture)
        results = {}
        for index, mip in ((3, 0), (2, 1)):
            raw, packed, pixels = _recolor_large_mip(chunks[index], stock[index], mip)
            results[index] = raw, packed
            if mip == 0:
                toned = pixels.astype(float)
                toned[..., :3] = apply_tone(toned[..., :3] / 255) * 255
                image = Image.fromarray(np.uint8(np.clip(toned + 0.5, 0, 255)))
        for index, mips in SMALL_MIPS.items():
            results[index] = _rebuild_small_mips(chunks[index], image, mips)
        for index, (raw, packed) in results.items():
            chunk = chunks[index]
            header, data = body_hsl.pack(raw, chunk, packed)
            prepared.append((texture, chunk, bytes.fromhex(chunk["header"]), stock[index], header, data))
    return prepared


def to_patches(prepared):
    patches = []
    for texture, chunk, _, _, header, data in prepared:
        patches.append((texture["rel"], chunk["physical"], data))
        patches.append((texture["rel"], 24 + chunk["index"] * 8, header))
    return patches
