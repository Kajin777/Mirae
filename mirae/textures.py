"""Head color and normal maps.

Only our own skin texture ships with the mod. Ear and nose detail, teeth, the
inside of the mouth and the skin relief come from the player's copy of the game.
"""

import numpy as np
from mesh import interp, raster
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, grey_closing
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .tone import LUMA, apply_tone, smoothstep

SIZE = 1024
FLAT_NORMAL = np.array([128, 128, 255.0])

# Shadows on skin lose less red than green and blue.
SHADOW_WARMTH = np.array([0.75, 1.05, 1.1])

# Areas of the head texture that hold teeth, gums and tongue: (top, bottom, left, right).
MOUTH_AREAS = (
    (792, 1024, 0, 127),
    (826, 1024, 126, 246),
    (866, 1024, 245, 327),
    (960, 1024, 326, 352),
    (790, 877, 829, 1024),
    (875, 1024, 699, 1024),
)


def _ellipse(x, y, width, height):
    yy, xx = np.mgrid[:SIZE, :SIZE] / SIZE
    return np.exp(-((((xx - x) / width) ** 2 + ((yy - y) / height) ** 2) ** 3))


def _mouth_mask(uv, tri, covered, face):
    mask = np.zeros((SIZE, SIZE), bool)
    for top, bottom, left, right in MOUTH_AREAS:
        mask[top:bottom, left:right] = True

    # The rectangles slightly overlap the neck. Tell both apart by UV island.
    edges = np.vstack((tri[:, [0, 1]], tri[:, [1, 2]]))
    graph = coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(uv), len(uv)))
    island = connected_components(graph, directed=False)[1]
    column = np.clip((uv[:, 0] * SIZE).astype(int), 0, SIZE - 1)
    row = np.clip((uv[:, 1] * SIZE).astype(int), 0, SIZE - 1)
    share = np.bincount(island, weights=mask[row, column]) / np.bincount(island)
    skin = np.zeros((SIZE, SIZE), bool)
    skin[covered] = (share[island[tri[:, 0]]] < 0.5)[face[covered]]
    return mask & ~binary_dilation(skin, iterations=3)


def _add_stock_detail(skin, stock, covered):
    """Shade the ears and nose with the relief of the player's own texture."""
    nose = _ellipse(0.5, 0.405, 0.066, 0.060)
    ears = np.maximum(_ellipse(0.205, 0.40, 0.064, 0.108), _ellipse(0.795, 0.40, 0.064, 0.108))
    lips = _ellipse(0.5, 0.50, 0.085, 0.055)
    eyes = np.maximum(_ellipse(0.42, 0.318, 0.062, 0.045), _ellipse(0.58, 0.318, 0.062, 0.045))

    # Brightness only: the color stays ours. Closing removes the moles on the nose.
    luma = stock @ LUMA
    luma = luma * (1 - nose) + grey_closing(luma, size=7) * nose
    area = np.maximum(nose, ears) * covered
    outside = (1 - np.max([nose, ears, lips, eyes], axis=0)) * covered
    surround = gaussian_filter(luma * outside, 30) / np.maximum(gaussian_filter(outside, 30), 1e-3)
    ratio = np.clip(gaussian_filter(luma, 0.7) / np.maximum(surround, 1), 0.05, 1.3)[..., None]
    return skin * (1 - area[..., None]) + skin * ratio**SHADOW_WARMTH * area[..., None]


def _to_image(array):
    return np.uint8(np.clip(array + 0.5, 0, 255))


def build(project, skin_path):
    """Return the finished color and normal maps as uint8 arrays."""
    uv, tri = project.base.uv, project.base.tri
    stock = np.asarray(project.base.color)[..., :3].astype(np.float32)
    stock_normal = np.asarray(project.base.normal_map)[..., :3].astype(np.float32)
    skin = np.asarray(Image.open(skin_path).convert("RGB")).astype(float)

    texels = np.zeros((len(uv), 3), np.float32)
    texels[:, :2] = uv * SIZE - 0.5
    face, bary, _ = raster(texels, tri, SIZE, SIZE)
    covered = face >= 0
    mouth = _mouth_mask(uv, tri, covered, face)

    # Fade into the original neck, toned like the body, towards the collar.
    distance = np.zeros((SIZE, SIZE), np.float32)
    values = project.collar_distance[:, None].astype(np.float32)
    distance[covered] = interp(values, tri, face[covered], bary[covered])[:, 0]
    blend = smoothstep(0.004, 0.085, distance)[..., None]
    color = apply_tone(stock / 255) * 255 * (1 - blend) + _add_stock_detail(skin, stock, covered) * blend

    # Extend the skin past its UV border to avoid dark seams when filtered.
    valid = covered & ~mouth
    rows, columns = distance_transform_edt(~valid, return_distances=False, return_indices=True)
    border = ~covered & ~mouth
    color[border] = color[rows[border], columns[border]]
    color[mouth] = stock[mouth]

    soften = np.maximum(
        0.78 * _ellipse(0.5, 0.42, 0.23, 0.24), 0.7 * _ellipse(0.5, 0.495, 0.066, 0.036)
    )[..., None]
    vectors = (stock_normal * (1 - soften) + FLAT_NORMAL * soften) / 127.5 - 1
    vectors /= np.linalg.norm(vectors, axis=2, keepdims=True)
    normal = (vectors + 1) * 127.5
    normal[mouth] = stock_normal[mouth]
    return _to_image(color), _to_image(normal)
