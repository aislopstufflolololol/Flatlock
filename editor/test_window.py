from app import *
import tempfile, time
w=tk.Tk()
w.withdraw()
w.tk.call('tk','scaling',96/72)
if Path(__file__).with_name('flatlock.ico').is_file(): w.iconbitmap(str(HERE/'flatlock.ico'))
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'pak05_dir.vpk'
    path.write_bytes(BASE.read_bytes())
    app=App(w,Store(path,Path(tmp)/'history',lambda:False))
    from types import SimpleNamespace
    from unittest.mock import patch
    w.update_idletasks()
    assert set(app.chips)=={'hero','world'}
    assert app.colors==DEFAULT
    app.hitbox.invoke()
    assert app.colors['suppress_hit_shading']
    app.set(DEFAULT)
    assert not app.suppress.get()
    assert app.preview.place_info() and app.sphere.place_info()
    points={}
    for y in range(3,238,4):
        for x in range(3,420,4):
            event=SimpleNamespace(x=x,y=y)
            role=app.hit(event)
            if role:points.setdefault(role,event)
    assert points.keys()==set(WORLD)
    app.options['hero']['Eggshell'].invoke()
    app.hero_hex.set('#BB0033')
    app.scene_click(points['floor'])
    with patch.object(colorchooser,'askcolor',return_value=(None,'#134abc')):
        app.chips['world'].invoke()
    app.options['world']['Matte'].invoke()
    assert app.selected=='floor' and app.preview_key[1]=='Matte'
    for k in WORLD:
        app.scene_click(points[k])
        assert app.selected==k and app.preview_key==(app.colors[k],'Matte',app.light)
        rgb=bytes.fromhex(app.colors[k][1:])
        assert min(rgb)+max(rgb)==2*int(DEFAULT[k][1:3],16)
        assert rgb[2]>rgb[0]
    assert app.colors['hero']=='#BB0033' and app.colors['finishes']['hero']=='Eggshell'
    assert editable_palette(app.colors)==app.colors
    app.grey_button.invoke()
    assert all(app.colors[k]==DEFAULT[k] and app.colors['finishes'][k]=='Matte' for k in WORLD)
    app.reset('hero')
    assert app.colors['hero']==DEFAULT['hero'] and 'hero' not in app.colors['finishes']
    app.reset('world')
    assert app.colors==DEFAULT
    app.hero_hex.set('ZZ')
    assert app.invalid and str(app.applybtn['state'])=='disabled'
    app.hero_hex.set('#6499AB')
    app.hue('#CC5500')
    app.options['world']['Eggshell'].invoke()
    app.hitbox.invoke()
    print('World hue, neutral reset, scene picking and separate finishes passed')
    def click(btn):
        assert str(btn['state'])=='normal'
        btn.invoke()
        start=time.time()
        while app.job and time.time()-start<20:
            w.update();time.sleep(.02)
        assert not app.job
    click(app.applybtn)
    assert app.installed==app.colors
    assert w.title()=='Flatlock'
    assert 'Applied to Deadlock' in app.pack['text']
    custom=path.read_bytes()
    click(app.removebtn)
    assert not path.exists() and 'Not applied' in app.pack['text']
    assert app.store.current()==(None,app.colors)
    assert str(app.removebtn['state'])=='disabled'
    click(app.applybtn)
    assert path.read_bytes()==custom
    click(app.removebtn)
    path.write_bytes(b'other mod')
    app.sync()
    assert app.error and all(str(b['state'])=='disabled' for b in [app.applybtn,app.removebtn])
    path.unlink()
    app.sync()
    app.set(DEFAULT)
    click(app.applybtn)
    assert path.read_bytes()==BASE.read_bytes()
    app.undo()
    assert app.colors['hero']=='#6499AB'
    print('Remove, reapply, indicator, foreign-pack lockout, defaults and undo passed')
w.destroy()
