"""Optional per-material donor albedo image overrides.

An FBX may contain distinct material slots but no usable texture links.
Overrides live in the .jsnf/.lsnf project, not in the source FBX or game.
No normal, opacity, metallic or other shader channels are changed.
"""
from pathlib import Path

import numpy as np
from PIL import Image


def apply_project_albedos(project):
    surface = project.target
    colors = getattr(surface, 'material_colors', None)
    if colors is None or len(colors) < 2:
        project.missing_donor_albedos = []
        return
    if not hasattr(surface, '_imported_albedos'):
        # Save original references so undo/clear restores the FBX/OBJ/glTF
        # importer's image, not a previous user's override.
        surface._imported_albedos = tuple(colors)
    palette = list(surface._imported_albedos)
    missing = []
    for key, filename in project.cfg.get('donor_material_albedos', {}).items():
        try:
            index = int(key)
        except (TypeError, ValueError):
            missing.append(str(key))
            continue
        if index < 0 or index >= len(palette):
            missing.append(str(key))
            continue
        path = (project.path.parent / filename).resolve()
        try:
            with Image.open(path) as image:
                palette[index] = np.asarray(image.convert('RGB'), np.uint8)
        except (OSError, ValueError):
            missing.append(f'{index}: {path.name}')
    surface._set_material_albedos(surface.face_material, palette,
                                  surface.material_names)
    project.missing_donor_albedos = missing
