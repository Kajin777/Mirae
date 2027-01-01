"""Head resources Jasonifier does not cover: distant shapes and eyebrow strands."""

import json
import zlib

import game_inject
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

from .encoding import compress_to_slot

ARCHIVE = "packs.rpf"
STRAND_POINTS = 4
STRAND_THICKNESS = 0.78

# Strand points are stored Z-up; Jasonifier works Y-up.
AXES, SIGNS = [0, 2, 1], np.array([1, 1, -1])


def _canonical_order(jasonifier):
    packed = (jasonifier / "templates/fr1_order.bin").read_bytes()
    order = np.frombuffer(zlib.decompress(packed), "<u2").copy()
    for row, _, corrected in game_inject.FR1_CANONICAL_LOWER_EAR_ROWS:
        order[row] = corrected
    return order


def _brow_coordinates(roots):
    """Position along the brow and height across it, on comparable scales."""
    x = np.abs(roots[:, 0])
    across = roots[:, 1] - np.polyval(np.polyfit(x, roots[:, 1], 3), x)
    return np.stack([(x - x.min()) / np.ptp(x) * 4, across / np.std(across) * 0.25], axis=1)


def _replace_strands(strands, brows):
    """Give each game strand the closest matching strand of the new eyebrows."""
    out = strands.copy()
    for side in (-1, 1):
        target = np.where(strands[:, 0, 0] * side > 0)[0]
        source = np.where(brows[:, 0, 0] * side > 0)[0]
        source = source[np.argsort(brows[source, 0, 0] * side)]
        source = source[np.linspace(0, len(source) - 1, len(target)).round().astype(int)]
        old, new = _brow_coordinates(strands[target, 0]), _brow_coordinates(brows[source, 0])
        rows, columns = linear_sum_assignment(np.linalg.norm(old[:, None] - new[None], axis=2))
        out[target[rows]] = brows[source[columns]]
    return out


def _patch_eyebrows(raw, project, brows):
    header = np.frombuffer(bytes(raw[:84]), "<u4")
    start, end = int(header[17]), int(header[18])
    packed = np.frombuffer(bytes(raw[start:end]), "<u2").reshape(-1, 4).copy()
    points = np.ascontiguousarray(packed[:, :3]).view(np.float16).astype(float)[:, AXES] * SIGNS

    stock = project.base.p.astype(float)
    distance, nearest = cKDTree(stock).query(points, k=4)
    weight = 1 / np.maximum(distance, 1e-4)
    weight /= weight.sum(axis=1, keepdims=True)
    moved = points + ((project.fit - stock)[nearest] * weight[..., None]).sum(axis=1)

    strands = _replace_strands(moved.reshape(-1, STRAND_POINTS, 3), brows).reshape(-1, 3)
    packed[:, :3] = np.ascontiguousarray((strands * SIGNS)[:, AXES].astype(np.float16)).view(np.uint16)
    radius = packed[:, 3].copy().view(np.float16).astype(float) * STRAND_THICKNESS
    packed[:, 3] = radius.astype(np.float16).view(np.uint16)
    raw[start:end] = packed.tobytes()
    return raw


def build_patches(game, jasonifier, project, recipe, shape, brows):
    """Return (file, offset, bytes) patches, after backing up the originals."""
    identities = [(name, *place) for name, place in recipe["identity_lods"].items()]
    eyebrows = [(f"eyebrow{i}", *place) for i, place in enumerate(recipe["eyebrow_lods"])]
    game_inject._ensure_backup(
        game, [(ARCHIVE, offset, size, f"mirae_{name}") for name, offset, size in identities + eyebrows]
    )
    manifest = json.loads((game_inject.backup_dir(game) / "manifest.json").read_text("utf-8"))

    def stock_stream(offset, size):
        return zlib.decompress(game_inject._read_stock_slice(game, manifest, ARCHIVE, offset, size))

    patches = []
    moved = (project.fit.astype(float) - project.base.p.astype(float))[_canonical_order(jasonifier)]
    for name, offset, size in identities:
        raw = stock_stream(offset, size)
        deltas = game_inject.decode_head_delta_gltf(raw, (len(raw) - 32) // 8)
        data, _ = game_inject.pack_head_delta_stream(raw, deltas + moved[shape[name]], size)
        patches.append((ARCHIVE, offset, data + bytes(size - len(data))))
    for name, offset, size in eyebrows:
        raw = _patch_eyebrows(bytearray(stock_stream(offset, size)), project, brows)
        patches.append((ARCHIVE, offset, compress_to_slot(raw, size, name)))
    return patches
