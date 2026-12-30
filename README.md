# Flatlock

I couldnt find the mod I saw on reels, so I made this in like 20 minutes. prolly has bugs. Thanks Sam. 
Was built to not fuck w complock so i guess use them together, or not, i don't know if it matters.

![Bright green heroes on both teams in the grey practice room](screenshots/heroes.png)

![Grey city streets with a blue zipline and a walker still in color](screenshots/street.png)

## What it does

A Windows palette editor for Deadlock. Preview the world and hero finishes side by side, then build a local add-on from your installed game files.

- **Heroes** share one color across both teams and your own character. The default is bright green.
- **World** uses one tint while preserving the lightness of the individual grey shades for roads, walls, props and other surfaces.
- **Finishes** include Flat, Matte and Eggshell, selected separately for heroes and the world.

## Windows download

[Download Flatlock.exe](https://github.com/aislopstufflolololol/Flatlock/releases/latest/download/Flatlock.exe) and run it with Deadlock closed. This unsigned build includes Python. It needs an existing add-ons setup such as CompLock.

If asked, select the `Deadlock/game/citadel` folder containing `pak01_dir.vpk`. First launch builds the reference packs locally. The standalone app keeps these and your history in `%LOCALAPPDATA%\Flatlock`. Use **Apply to Deadlock** when ready.

**Upgrading from the first release** — If you enabled experimental hit-shading suppression, close Deadlock and apply your palette again. Flatlock now keeps the game's normal hit shading, even with older palettes. This may help if your hero disappeared after smoke or abilities, but the cause is unconfirmed.

## Running from source

Use Windows, Python 3.12 with Tk, and an existing Deadlock add-on setup such as CompLock. The game must already load `citadel/addons` before the base content. Flatlock leaves the game's search paths alone.

From the project folder in PowerShell, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The default Steam library under Program Files (x86) is detected automatically. For another library, save the full path of the folder containing `pak01_dir.vpk` in `citadel.txt` at the project root. For example,

```powershell
Set-Content -Path citadel.txt -Encoding utf8 -Value 'E:\SteamLibrary\steamapps\common\Deadlock\game\citadel'
```

The environment variable `FLATLOCK_CITADEL` takes precedence over this file.

Build the two reference packs locally and launch the editor.

```powershell
.\.venv\Scripts\python.exe editor\prepare.py
.\.venv\Scripts\pythonw.exe editor\start.pyw
```

Preparation reads game assets and writes only to the project folder. If verification fails after a game update, the material list or templates may need updating. Keep the hash checks enabled.

For an optional double-click launcher, run

```powershell
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /out:Flatlock.exe editor\Launcher.cs
```

## Apply and remove

Close Deadlock before applying or removing changes. Flatlock manages only `addons/pak05_dir.vpk`. It refuses to replace an unrecognized file. Overlapping assets can take priority over other packs even though their files remain unchanged.

For source builds, keep the local `editor/history` folder with your installation. It identifies custom packs and stores previous settings. Use **Remove** in the original editor before switching to a fresh copy. Save any palettes you want to keep through the Palette menu.

## Tests

After preparation, run both checks. They use temporary pack locations. The second check requires a Windows desktop.

```powershell
.\.venv\Scripts\python.exe editor\test_editor.py
.\.venv\Scripts\python.exe editor\test_window.py
```

This independent project ships source and material mappings. Game archives and CompLock are excluded.

## Building the standalone EXE

Activate the Python 3.12 virtual environment above, install `pyinstaller==6.22.3`, then run `.\build.ps1`. The result is `dist\Flatlock.exe`.
