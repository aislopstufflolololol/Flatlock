import sys, traceback
from pathlib import Path
import ctypes
try:
    import tkinter as tk
    from app import App
    ctypes.windll.user32.SetProcessDPIAware()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Local.QLPalette.Editor')
    window=tk.Tk()
    window.tk.call('tk','scaling',96/72)
    if Path(__file__).with_name('flatlock.ico').is_file(): window.iconbitmap(str(Path(__file__).with_name('flatlock.ico')))
    app=App(window)
    window.mainloop()
except Exception:
    ctypes.windll.user32.MessageBoxW(0,traceback.format_exc(),'Flatlock - startup error',16)
