# Mirae - Lucia Face Mod for GTA VI PC

An original face for **Lucia** in **GTA VI (GTA 6)** on PC, with a matching skin tone for her whole body.

![In-game photo of Mirae](docs/preview.jpg)

<p>
  <img src="docs/preview-2.jpg" alt="Mirae at night with a cap" width="49%">
  <img src="docs/preview-3.jpg" alt="Mirae at the hair salon" width="49%">
</p>

> **Work in progress.** Mirae is still in development and may get updates. Some details can change, and you may find
> small visual problems. Suggestions and bug reports are welcome in the Issues tab.

**[Install](#install)** · **[Update](#update)** · **[Uninstall](#uninstall)** · **[Troubleshooting](#troubleshooting)** · **[FAQ](#faq)** · **[Credits](#credits)**

---

## What changes

| Part | Change |
|---|---|
| Face | New face shape, nose, lips, jaw and neck |
| Eyes | New eye shape, grey irises that fade from dark to light |
| Eyebrows | Thin and straight |
| Skin | Clean, light skin on the head, with the same tone on the body |
| Distance | The new face also shows from far away |

**What stays the same:** body shape, outfits, hairstyles, tattoos, animations, voice, saves and Jason.

## Before you start

You need:

- Windows 10 or 11, 64-bit
- Your own copy of the game, version **1.0.2.1**, already running on your PC
- [Python](https://www.python.org/downloads/) 3.10 or newer, 64-bit
- [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist), x64.
  Many PCs already have it
- An internet connection the first time you run the installer

You do **not** need any other mod, tool or script loader.

### How to install Python

Skip this if you already have it.

1. Open <https://www.python.org/downloads/> and download the latest version for Windows.
2. Run the installer.
3. On the first screen, tick **Add python.exe to PATH**.
4. Click **Install Now** and wait for it to finish.

## Install

1. Download `Mirae-1.0.0.zip` from the **Releases** page of this repository.
2. Right-click the file and choose **Extract All**. Pick any folder **outside** the game folder, such as your
   Desktop. Do not run anything from inside the zip.
3. Close the game **and its launcher**. Check the icons next to the clock too, because launchers often keep
   running there.
4. Open the extracted folder and double-click **`Install.cmd`**.
5. The first time, it prepares its own Python environment and downloads a few packages. This usually takes
   less than a minute and happens only once.
6. When it asks for the **Game folder**, paste the folder that contains the file `packs.rpf` and press Enter.
   - To copy it: open that folder in File Explorer, click the address bar, press `Ctrl + C`, then right-click in
     the black window to paste.
   - Example: `D:\Games\GTA VI`
7. Wait for this message:

   ```text
   Done. Run Uninstall.cmd to undo.
   ```

8. Start the game as usual and switch to Lucia.

If Windows shows a blue "Windows protected your PC" window, it is because the file came from the internet. You can
read `Install.cmd` and `install.py` in any text editor before you decide to run them.

## Update

When a new version comes out:

1. Close the game and its launcher.
2. Run `Uninstall.cmd` from the version you have.
3. Download the new version, extract it to a new folder and run its `Install.cmd`.

## Uninstall

1. Close the game and its launcher.
2. Double-click **`Uninstall.cmd`**.
3. Paste the same game folder and press Enter.
4. Wait for `Uninstalled. Original parts: 79 of 79`.

Lucia is back to normal. Your originals are kept in a folder named `Jasonifier_Backup`, inside the game folder.
**Do not delete it while the mod is installed.**

If you also use the Jasonifier editor on this game, installing or uninstalling Mirae puts those edits back to the
original.

## Check the installation

Double-click **`Verify.cmd`**. It only reads your files and never changes them.

| Result | Meaning |
|---|---|
| `Original parts: 79 of 79` | The game is original. The mod is not installed. |
| `Original parts: 0 of 79` | The mod is installed. |
| Anything else | Another mod changed some of the same parts. |

## Troubleshooting

| Message or problem | What to do |
|---|---|
| `Python 3.10 or newer (64-bit) was not found` | Install Python as shown above, tick **Add python.exe to PATH**, then run the file again. |
| `The packages could not be installed` | Check your internet connection, antivirus or firewall, then run the file again. |
| `Microsoft Visual C++ Redistributable (x64) is missing` | Install the x64 version from the link in the message, then run the file again. |
| `packs.rpf was not found there` | Paste the folder that contains the file, not the file itself or the launcher folder. |
| `Close the game and its launcher first` | Close both. If it still appears, end them in Task Manager. |
| `Some files were changed by another mod or belong to another game version` | Uninstall the other mod with its own uninstaller. If you have no other mod, your game is not version 1.0.2.1. |
| `No backup was found in this game folder` | The mod was not installed in that folder. |
| Lucia still looks the same | Restart the launcher. If it keeps a copy or cache of the game, install the mod in the folder it really uses. |
| The game takes long to open | Loading can take a few minutes with a dark screen. Wait before closing it. |
| Something else went wrong | Run `Uninstall.cmd`, then open an issue with the full message. Hide personal folder names first. |

## FAQ

**Is it safe for my game?**
The installer checks all 79 parts it is about to change. If one of them is not original, it stops before writing.
It also saves every original part and puts them back if something fails.

**Does it touch my save?**
No.

**Can I use other mods?**
Yes, as long as they do not change Lucia's head, eyes or skin. Other Lucia face mods, such as Ada Only or Lucia Look
Mod, must be uninstalled first.

**Her makeup looks strange.**
The game's makeup was made for the original face. Try a lighter style at the mirror or salon.

**Does it work online?**
It is made for offline single-player only.

**Does it work on consoles or on another game version?**
No.

## Known limits

- First-person arms may keep the original skin tone.
- Hats, glasses and piercings were made for the original face and may sit slightly off.
- Not every outfit, hairstyle and mission cutscene has been tested.

## No game files included

This repository has no models, textures or archives from the game. It holds shape offsets, a skin texture, eyebrow
strands and code. Everything else, such as teeth, skin relief, ear detail and body textures, is built on your PC
from your own copy, then removed from the mod folder when the installer finishes.

You must own the game. Please do not ask for game files or links here.

## For modders

| Path | Contents |
|---|---|
| `install.py` | Entry point: checks, install, uninstall and verify |
| `mirae/face.py` | Face shape and neck seam |
| `mirae/head.py` | Distant head shapes and eyebrow strands |
| `mirae/textures.py` | Head color and normal maps |
| `mirae/iris.py` | Iris recolor |
| `mirae/body.py`, `mirae/tone.py` | Body textures and the skin tone shared with the head |
| `mirae/encoding.py` | Texture and stream encoding |
| `data/` | Shape, skin texture, eyebrows and resource offsets |
| `vendor/jasonifier/` | Bundled Jasonifier files, unmodified |

You can also run it from a terminal:

```powershell
python -m pip install -r requirements.txt
python install.py install --game "D:\Games\GTA VI"
python install.py verify --game "D:\Games\GTA VI"
python install.py uninstall --game "D:\Games\GTA VI"
```

## Credits

**Mirae** by [Kajin777](https://github.com/Kajin777).

This mod exists because many people shared their work first. Special thanks to:

- **anoxxymane** and the **Jasonifier** contributors, whose tool reads and writes every head, eye and body resource here
- **Matt**, author of **Ada Only**, whose published research showed how to handle eyebrows and distant heads

The full list, with links and licenses, is in **[CREDITS.md](CREDITS.md)**.

## License

The code is under the [MIT License](LICENSE). Jasonifier keeps its own
[MIT License](vendor/jasonifier/LICENSE).

This is an unofficial fan project, free of charge, for offline single-player use. It is not affiliated with or
endorsed by Rockstar Games or Take-Two Interactive. Grand Theft Auto and all related names belong to their owners.
