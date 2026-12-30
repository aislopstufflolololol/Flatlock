$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
python -m PyInstaller --clean --noconfirm --onefile --windowed --name Flatlock --add-data 'editor/materials.json:.' --add-data 'editor/extras.json:.' editor/standalone.py
exit $LASTEXITCODE
