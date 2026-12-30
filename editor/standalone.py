import sys, os, ctypes
import tkinter as tk
from tkinter import filedialog
from pathlib import Path

def launch():
    ctypes.windll.user32.SetProcessDPIAware()
    window = tk.Tk()
    window.withdraw()
    window.tk.call('tk', 'scaling', 96/72)
    root = Path(os.environ['LOCALAPPDATA']) / 'Flatlock'
    root.mkdir(parents=True, exist_ok=True)
    setting = root / 'citadel.txt'
    default = Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Steam/steamapps/common/Deadlock/game/citadel'
    path = Path(os.environ.get('FLATLOCK_CITADEL') or (setting.read_text(encoding='utf-8-sig').strip() if setting.exists() else default))
    while not (path/'pak01_dir.vpk').is_file():
        selected = filedialog.askdirectory(title='Choose Deadlock / game / citadel (contains pak01_dir.vpk)',parent=window)
        if not selected:
            return
        path = Path(selected)
        if (path/'pak01_dir.vpk').is_file():
            setting.write_text(str(path), encoding='utf8')
            os.environ['FLATLOCK_CITADEL'] = str(path)
    from engine import BASE, LEGACY_BASE, ORIGINAL, LEGACY_HASH, digest
    from app import App
    if any(not p.is_file() or digest(p)!=h for p,h in [(BASE,ORIGINAL),(LEGACY_BASE,LEGACY_HASH)]):
        splash = tk.Label(window,text='Building Flatlock materials from Deadlock…',padx=32,pady=28)
        splash.pack()
        window.title('Flatlock')
        window.deiconify()
        window.update()
        from prepare import build_references
        build_references()
        splash.destroy()
    app = App(window)
    window.deiconify()
    if '--self-test' in sys.argv:
        window.update()
        assert app.preview.winfo_exists() and app.sphere.winfo_exists()
        window.destroy()
        return
    window.mainloop()

if __name__=='__main__':
    try:
        launch()
    except Exception as error:
        if '--self-test' not in sys.argv:
            ctypes.windll.user32.MessageBoxW(0,str(error) or type(error).__name__,'Flatlock - startup error',16)
        sys.exit(1)
