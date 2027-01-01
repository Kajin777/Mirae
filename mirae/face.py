"""Face shape, loaded into a Jasonifier project."""

import numpy as np
from scipy.spatial import cKDTree
from wrap import Project

from .tone import smoothstep


def _collar_distance(project):
    """Distance from each vertex to the open edge where the head meets the body."""
    points = project.base.p.astype(float)
    welded = points[project.representative]
    tri = project.weld[project.base.tri]
    edges = np.vstack((tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]))
    edges, uses = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    near_bottom = welded[edges, 1].max(axis=1) < welded[:, 1].min() + 0.075
    collar = np.unique(edges[(uses == 1) & near_bottom])
    return cKDTree(welded[collar]).query(points)[0]


def load_project(jasonifier, sculpt, eyes):
    project = Project(jasonifier / "base/lucia/template.lsnf")
    project.sculpt[:] = sculpt
    project.cfg["layers"] = []
    project.cfg["eye_color"] = {"enabled": True}
    project.cfg["eye_offset"] = eyes
    project.apply_mask()

    # Keep the original shading at the collar, so the neck seam stays invisible.
    project.collar_distance = _collar_distance(project)
    blend = smoothstep(0.006, 0.030, project.collar_distance)[:, None]
    normals = project.base.n * (1 - blend) + project.fit_n * blend
    project.fit_n = (normals / np.linalg.norm(normals, axis=1, keepdims=True)).astype(np.float32)
    return project
