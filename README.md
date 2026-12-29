# Flatlock

I couldn't find the mod I saw on Reels, so I made this in like 20 minutes. It probably has bugs. If you run into one, open an issue with a screenshot and what you were doing.

![Bright green heroes on both teams in the grey practice room](screenshots/heroes.png)

![Grey city streets with a blue zipline and a walker still in color](screenshots/street.png)

## What it does

A Windows palette editor for Deadlock. Preview the world and hero finishes side by side, then build a local add-on from your installed game files.

- **Heroes** share one color across both teams and your own character. The default is bright green.
- **World** uses one tint while preserving the lightness of the individual grey shades for roads, walls, props and other surfaces.
- **Finishes** include Flat, Matte and Eggshell, selected separately for heroes and the world.

## Setup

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

Keep the local `editor/history` folder with your installation. It identifies custom packs and stores previous settings. Use **Remove** in the original editor before switching to a fresh copy. Save any palettes you want to keep through the Palette menu.

## Tests

After preparation, run both checks. They use temporary pack locations. The second check requires a Windows desktop.

```powershell
.\.venv\Scripts\python.exe editor\test_editor.py
.\.venv\Scripts\python.exe editor\test_window.py
```

This independent project ships source and material mappings. Game archives and CompLock are excluded.
