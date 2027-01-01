"""Install, uninstall or verify Mirae. See README.md."""

import argparse
import ctypes
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
JASONIFIER = ROOT / "vendor" / "jasonifier"
RUNNING_NAMES = ("game_scarlett", "vicex", "vodka", "larp", "victory", "kerosene")


class InstallError(Exception):
    """A problem the player can fix. Shown without a traceback."""


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall", "verify"))
    parser.add_argument("--game", required=True, help="folder that contains packs.rpf")
    return parser.parse_args()


def resolve_game(text):
    text = text.strip('" ')
    game = Path(text)
    if not text or not (game / "packs.rpf").is_file():
        raise InstallError("packs.rpf was not found there. Paste the folder that contains it.")
    return game


def require_visual_cpp():
    """Jasonifier's DLLs need VCOMP140.DLL, which Windows does not include."""
    try:
        ctypes.WinDLL("vcomp140.dll")
    except OSError:
        raise InstallError(
            "Microsoft Visual C++ Redistributable (x64) is missing. Get it from "
            "https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist and try again. Nothing was changed."
        ) from None


def require_closed_game():
    listing = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace")
    if any(name in listing.stdout.lower() for name in RUNNING_NAMES):
        raise InstallError("Close the game and its launcher first. Nothing was changed.")


def count_stock_slices(game, recipe):
    """Count how many of the slices this mod touches still hold original data."""
    matches = 0
    for name, offset, size, expected in recipe["stock_hashes"]:
        path = game / name
        if not path.is_file():
            raise InstallError(f"{name} was not found. This is not game version {recipe['game_version']}.")
        with path.open("rb") as file:
            file.seek(offset)
            matches += hashlib.sha256(file.read(size)).hexdigest() == expected
    return matches


def install(game, recipe):
    import asset_extract
    import body_hsl
    import game_inject
    import lucia_eyes
    import numpy as np

    from mirae import body, encoding, face, head, iris, textures, tone

    total = len(recipe["stock_hashes"])
    if count_stock_slices(game, recipe) < total and game_inject.has_backup(game):
        print("Restoring the original files first...")
        game_inject.restore_backup(game)
    if count_stock_slices(game, recipe) < total:
        raise InstallError(
            "Some files were changed by another mod or belong to another game version. "
            "Uninstall the other mod first. Nothing was changed."
        )

    game_inject.encode_bc = encoding.smooth_bc1_encoder(game_inject.encode_bc)
    body_hsl.hsl = tone.apply_tone_to_endpoints
    lucia_eyes.change = iris.recolor

    print("Building from your game files. This can take a minute...")
    asset_extract.extract_base_assets(game)
    shape = np.load(DATA / "shape.npz")
    brows = np.load(DATA / "eyebrows.npy").astype(float)
    project = face.load_project(JASONIFIER, shape["sculpt"], recipe["eyes"])
    color, normal = textures.build(project, DATA / "skin.png")
    prepared_body = body.prepare(game)

    try:
        game_inject.inject_project(project, game, color, normal, inject_body_skin=False)
        patches = head.build_patches(game, JASONIFIER, project, recipe, shape, brows)
        body_hsl.register_stock(game, prepared_body, game_inject.backup_dir(game))
        game_inject._commit_eye_patches(game, patches + body.to_patches(prepared_body))
    except BaseException:
        if game_inject.has_backup(game):
            game_inject.restore_backup(game)
            print("Something went wrong. The original files were put back.")
        raise
    print("Done. Run Uninstall.cmd to undo.")


def uninstall(game, recipe):
    import game_inject

    if not game_inject.has_backup(game):
        raise InstallError("No backup was found in this game folder, so there is nothing to uninstall.")
    game_inject.restore_backup(game)
    print(f"Uninstalled. Original parts: {count_stock_slices(game, recipe)} of {len(recipe['stock_hashes'])}")


def main():
    arguments = parse_arguments()
    game = resolve_game(arguments.game)
    recipe = json.loads((DATA / "recipe.json").read_text("utf-8"))

    if arguments.action == "verify":
        print(f"Original parts: {count_stock_slices(game, recipe)} of {len(recipe['stock_hashes'])}")
        return

    require_closed_game()
    require_visual_cpp()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(JASONIFIER))
    try:
        if arguments.action == "install":
            install(game, recipe)
        else:
            uninstall(game, recipe)
    finally:
        # Meshes and textures extracted from the game are only needed while building.
        shutil.rmtree(JASONIFIER / "base", ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except InstallError as error:
        sys.exit(f"STOPPED: {error}")
