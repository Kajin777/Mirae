"""Skin tone shared by the head and the body, so both meet at the neck seam."""

import numpy as np

STOCK_TONE = np.array([152, 118, 96]) / 255.0
TARGET_TONE = np.array([198, 169, 154]) / 255.0
LUMA = np.array([0.299, 0.587, 0.114])


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


def _shift(colors, feature_weight):
    """Move skin towards the target tone; keep strong features such as nails."""
    offset = colors - STOCK_TONE
    luma = (offset @ LUMA)[..., None]
    chroma = offset - luma
    skin = TARGET_TONE + luma * 0.62 + chroma * 0.40
    feature = colors * TARGET_TONE / STOCK_TONE
    return np.clip((1 - feature_weight) * skin + feature_weight * feature, 0, 1)


def apply_tone(colors):
    """Tone for an array of RGB colors in the 0..1 range."""
    colors = np.asarray(colors, float)
    distance = np.linalg.norm(colors - STOCK_TONE, axis=-1)
    return _shift(colors, smoothstep(0.16, 0.40, distance)[..., None])


def apply_tone_to_endpoints(endpoints, *_):
    """Tone for BC7 endpoints, shaped (blocks, endpoints, 3).

    The weight is chosen once per block. Deciding per endpoint would stretch
    some blocks and leave visible specks.
    """
    endpoints = np.asarray(endpoints, float)
    mean = endpoints.mean(axis=1, keepdims=True)
    distance = np.linalg.norm(mean - STOCK_TONE, axis=-1)
    return _shift(endpoints, smoothstep(0.16, 0.40, distance)[..., None])
