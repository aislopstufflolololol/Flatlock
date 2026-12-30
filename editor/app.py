import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from concurrent.futures import ThreadPoolExecutor
from engine import *
import ctypes, colorsys, webbrowser

BG='#101316'; PANEL='#191E22'; FG='#F2F5F5'; SUB='#A4AFB6'; LINE='#30383D'; HI='#BBF76A'
PAGES=[
 [('hero','Heroes / both teams'),('wall','Walls'),('floor','Floors'),('prop','Props'),('street','Roads'),('edge','Steps & curbs'),('trim','Trim & metal'),('warm','Brick & wood'),('base','Base architecture')],
 [('facade','Building fronts'),('window','Window fronts'),('backdrop','Backgrounds'),('tree','Trees & leaves'),('green','Grass & moss'),('sign','Signs'),('accent','Sign accents'),('holiday','Seasonal decor'),('lights','Festive lights')]]
NAMES=dict(sum(PAGES,[]))

from sphere import render
from scene import street, StreetLighting
from PIL import ImageTk

FINISHES=('Flat','Matte','Eggshell')

WORLD=tuple(k for k in DEFAULT if k!='hero')

def world_shades(color):
    h,_,sat=colorsys.rgb_to_hls(*(n/255 for n in bytes.fromhex(color[1:])))
    result={}
    for k in WORLD:
        level=int(DEFAULT[k][1:3],16)
        # Symmetric endpoints keep HSL lightness exact after rounding.
        r=colorsys.hls_to_rgb(h,level/255,sat)
        result[k]='#'+bytes(round(v*255) for v in r).hex().upper()
    return result

def editable_palette(p):
    # Keep legacy pack recognition intact. Only convert the editable copy.
    result=validate(p)
    for key,value in result.get('finishes',{}).items():
        if value not in FINISHES:
            result['finishes'][key]='Eggshell'
    shades=world_shades(result['base'])
    if any(abs(a-b)>1 for k in WORLD for a,b in zip(bytes.fromhex(result[k][1:]),bytes.fromhex(shades[k][1:]))):
        result.update(shades)
    styles=result.get('finishes',{})
    if len({styles.get(k,'Flat') for k in WORLD})>1:
        style=styles.get('wall','Flat')
        styles.update(dict.fromkeys(WORLD,style))
    return validate(result)

class App:
    def __init__(self,w,store=None):
        self.w=w
        self.store=store or Store()
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.job=None
        self.key=None
        self.installed=DEFAULT.copy()
        self.error=''
        self.last_stamp=None
        try:
            self.last_stamp=self.store.stamp()
            self.key,self.installed=self.store.current()
        except Exception as e:self.error=str(e)
        self.colors=editable_palette(self.installed)
        self.selected='hero'
        self.light=(-.48,.67)
        self.options={};self.group_labels={}
        self.preview_key=None
        self.chips={};self.invalid=[]
        w.title('Flatlock')
        w.geometry('736x680');w.resizable(False,False);w.configure(bg=BG)
        w.protocol('WM_DELETE_WINDOW',self.close)
        def label(parent,txt,x,y,size=10,color=FG,bold=False):
            l=tk.Label(parent,text=txt,font=('Segoe UI',size,'bold' if bold else 'normal'),bg=parent.cget('bg'),fg=color,anchor='w')
            l.place(x=x,y=y)
            return l
        def button(parent,txt,x,y,width,func,primary=False):
            b=tk.Button(parent,text=txt,command=func,bg=HI if primary else LINE,fg=BG if primary else FG,activebackground='#D1FF98' if primary else '#414B50',activeforeground=BG if primary else FG,font=('Segoe UI',10,'bold'),bd=0,highlightthickness=0,cursor='hand2',disabledforeground='#6D797C')
            b.place(x=x,y=y,width=width,height=36)
            return b
        label(w,'Flatlock',24,1,21,HI,True)
        repo='github.com/aislopstufflolololol/Flatlock'
        link=label(w,repo,25,40,9,SUB)
        link.configure(cursor='hand2',takefocus=True)
        for event in ('<Button-1>','<Return>'):
            link.bind(event,lambda _:webbrowser.open('https://'+repo))
        self.pack=label(w,'',286,20,10,FG,True)
        menu=tk.Menubutton(w,text='Palette  ▾',bg=LINE,fg=FG,activebackground=HI,activeforeground=BG,
                           font=('Segoe UI',10,'bold'),cursor='hand2',bd=0)
        menu.place(x=588,y=15,width=124,height=36)
        choices=tk.Menu(menu,tearoff=0,font=('Segoe UI',10),bg=PANEL,fg=FG,activebackground=HI,activeforeground=BG)
        menu.configure(menu=choices)
        for title,action in [('Load palette…',self.open),('Save palette…',self.save),('Previous palette',self.undo),
                             ('Restore defaults',lambda:self.set(DEFAULT)),('Discard edits',lambda:self.set(self.installed))]:
            choices.add_command(label=title,command=action)
        choices.add_separator()
        choices.add_command(label='About Flatlock',command=lambda:messagebox.showinfo('Flatlock','made in 10 minutes by Sam Altman.'))
        left=tk.Frame(w,bg=PANEL);left.place(x=24,y=72,width=688,height=530)
        self.scene_key=None
        label(left,'Select a surface',13,10,11,FG,True)
        self.heading=label(left,'',444,11,10,HI,True)
        self.hex=label(left,'',601,11,10,SUB,True)
        self.preview=tk.Canvas(left,width=420,height=238,bg='#364856',highlightthickness=0)
        self.preview.place(x=14,y=46)
        street(self.preview,self.colors)
        self.lighting=StreetLighting(self.preview)
        self.overlay=self.preview.create_image(0,0,anchor='nw')
        self.preview.bind('<Button-1>',self.scene_click)
        self.preview.bind('<Double-Button-1>',lambda e:self.scene_click(e,True))
        self.preview.bind('<Motion>',self.hover)
        self.preview.bind('<Leave>',lambda event:self.hover(None))
        self.sphere=tk.Canvas(left,width=228,height=238,bg=BG,highlightthickness=0,cursor='crosshair')
        self.sphere.place(x=446,y=46)
        self.sphere.bind('<Button-1>',self.move_light)
        self.sphere.bind('<B1-Motion>',self.move_light)
        self.sphere.bind('<Double-Button-1>',lambda event:self.pick(self.selected))
        self.hint=label(left,'',13,289,10,SUB)
        self.light_hint=label(left,'',444,289,10,SUB)
        for row,(group,title) in enumerate([('hero','Heroes'),('world','World hue')]):
            y=322+row*51
            self.chips[group]=button(left,'',14,y,40,lambda g=group:self.pick(g))
            lbl=label(left,title,63,y+5,10,FG,True)
            lbl.configure(cursor='hand2')
            lbl.bind('<Button-1>',lambda e,g=group:self.select_group(g))
            self.group_labels[group]=lbl
            self.options[group]={}
            for i,name in enumerate(FINISHES):
                self.options[group][name]=button(left,name,271+104*i,y,99,lambda g=group,n=name:self.style(g,n))
            button(left,'Reset',586,y,88,lambda g=group:self.reset(g))
        self.hero_hex=tk.StringVar(w,value=self.colors['hero'])
        self.hero_entry=tk.Entry(left,textvariable=self.hero_hex,bg=BG,fg=FG,insertbackground=FG,relief='flat',justify='center',font=('Consolas',11))
        self.hero_entry.place(x=165,y=325,width=91,height=30)
        self.hero_entry.bind('<FocusIn>',lambda e:self.select('hero'))
        self.hero_hex.trace_add('write',self.edit_hero)
        self.grey_button=button(left,'Grey',165,373,91,lambda:self.hue('#808080'))
        tk.Frame(left,bg=LINE).place(x=14,y=425,width=660,height=1)
        self.suppress=tk.BooleanVar(w,value=self.colors.get('suppress_hit_shading',False))
        self.hitbox=tk.Checkbutton(left,text='Suppress hit shading (experimental)',variable=self.suppress,
            command=self.toggle_shading,bg=PANEL,fg=FG,selectcolor=BG,activebackground=PANEL,
            activeforeground=HI,font=('Segoe UI',10,'bold'),cursor='hand2',bd=0,highlightthickness=0)
        self.hitbox.place(x=12,y=439)
        label(left,'If your hero disappears after smoke or abilities, turn this off and reapply.',14,472,10,SUB)
        self.status=label(w,'',23,615,10,SUB)
        self.status.configure(wraplength=314)
        self.removebtn=button(w,'Remove from Deadlock',330,621,186,self.remove)
        self.applybtn=button(w,'Apply to Deadlock',526,621,186,self.apply,True)
        self.changed();self.tick()
    def toggle_shading(self):
        if self.suppress.get():self.colors['suppress_hit_shading']=True
        else:self.colors.pop('suppress_hit_shading',None)
        self.changed()
    def select(self,k):
        self.selected=k
        self.redraw()
    def select_group(self,group):
        self.select('hero' if group=='hero' else ('wall' if self.selected=='hero' else self.selected))
    def reset(self,group):
        if group=='hero':
            self.hero_hex.set(DEFAULT['hero'])
        else:
            self.hue('#808080')
        self.style(group,'Flat')
    def style(self,group,name):
        if name not in FINISHES:raise ValueError('Unsupported finish')
        styles=dict(self.colors.get('finishes',{}))
        styles.update(dict.fromkeys(('hero',) if group=='hero' else WORLD,name))
        self.colors=validate(dict(self.colors,finishes=styles))
        self.select_group(group)
        self.changed()
    def hit(self,event):
        if event is None:return None
        for item in reversed(self.preview.find_overlapping(event.x,event.y,event.x,event.y)):
            tags=self.preview.gettags(item)
            if tags and tags[0] in NAMES:return tags[0]
        return None
    def scene_click(self,event,edit=False):
        k=self.hit(event)
        if not k:return
        self.w.focus_set()
        self.select(k)
        if edit:self.pick(k)
    def hover(self,event):
        k=self.hit(event)
        self.preview.configure(cursor='hand2' if k else 'arrow')
        self.hint.configure(text='Preview  /  '+NAMES[k]+'   '+self.colors[k] if k else 'Click to select. Double-click to tint the world.')
    def move_light(self,event):
        if not self.colors.get('finishes'):return
        x=(event.x-114)/95
        y=(109-event.y)/95
        scale=max(1,(x*x+y*y)**.5/.97)
        self.light=(x/scale,y/scale)
        self.redraw()
    def redraw(self):
        k=self.selected
        styles=self.colors.get('finishes',{})
        current=styles.get(k,'Flat')
        scene_key=(tuple((self.colors[r],styles.get(r,'Flat')) for r in DEFAULT if r!='hero'),self.light)
        if self.scene_key!=scene_key:
            for role in NAMES:
                self.preview.itemconfigure(role,fill=self.colors[role])
            self.scene_image=ImageTk.PhotoImage(self.lighting.render(self.colors,self.light),master=self.w)
            self.preview.itemconfigure(self.overlay,image=self.scene_image)
            self.scene_key=scene_key
        self.hover(None)
        key=(self.colors[k],current,self.light)
        if key!=self.preview_key:
            self.image=ImageTk.PhotoImage(render(*key).crop((96,0,324,238)),master=self.w)
            self.sphere.delete('all')
            self.sphere.create_image(0,0,image=self.image,anchor='nw')
            self.preview_key=key
        self.sphere.configure(cursor='crosshair' if styles else 'arrow')
        self.light_hint.configure(text=current+'  /  Drag to move light' if styles else 'Flat  /  No shading')
        self.heading.configure(text=NAMES[k])
        self.hex.configure(text=self.colors[k])
        for group,buttons in self.options.items():
            role='hero' if group=='hero' else 'base'
            self.chips[group].configure(bg=self.colors[role],activebackground=self.colors[role])
            self.group_labels[group].configure(fg=HI if (group=='hero')==(k=='hero') else FG)
            for name,b in buttons.items():
                active=name==styles.get(role,'Flat')
                b.configure(bg=HI if active else LINE,fg=BG if active else FG)
    def hue(self,color):
        self.colors.update(world_shades(color))
        self.select_group('world')
        self.changed()
    def pick(self,k):
        group='hero' if k=='hero' else 'world'
        self.select_group(group)
        hero=group=='hero'
        c=colorchooser.askcolor(self.colors['hero' if hero else 'base'],title='Heroes' if hero else 'World hue and saturation',parent=self.w)[1]
        if c:
            if hero:self.hero_hex.set(c.upper())
            else:self.hue(c)
    def edit_hero(self,*args):
        val=self.hero_hex.get().strip().upper()
        if re.fullmatch('[0-9A-F]{6}',val):val='#'+val
        self.invalid=[] if re.fullmatch('#[0-9A-F]{6}',val) else ['hero']
        self.hero_entry.configure(fg='#FF948B' if self.invalid else FG)
        if not self.invalid:self.colors['hero']=val
        self.changed()
    def set(self,p):
        self.colors=editable_palette(p)
        self.suppress.set(self.colors.get('suppress_hit_shading',False))
        self.hero_hex.set(self.colors['hero'])
    def changed(self):
        self.notice=''
        self.redraw()
        self.refresh()
    def refresh(self):
        busy=getattr(self,'busy',True)
        dirty=self.colors!=self.installed
        invalid='Enter six hex digits for '+NAMES[self.invalid[0]]+'.' if self.invalid else ''
        active=self.key is not None
        pending=dirty or not active
        task=('Removing changes…' if self.removing else 'Applying and verifying colors…') if self.job else ''
        msg=self.error or task or invalid or ('Close Deadlock to apply or remove changes.' if busy else '') or self.notice or ('Ready to apply.' if pending else 'No pending changes.')
        state='●  Cannot verify installation' if self.error else ('●  Applied to Deadlock' if active else '○  Not applied to Deadlock')
        if active and not self.error:state+='   /   '+('Default' if self.installed==DEFAULT else 'Custom')
        self.pack.configure(text=state,fg='#FFBE85' if self.error else HI if active else SUB)
        self.status.configure(text=msg,fg='#FFBE85' if busy or invalid or self.error else HI)
        unlocked=not (busy or self.job or self.error)
        ok=pending and unlocked and not invalid
        self.applybtn.configure(state='normal' if ok else 'disabled',bg=HI if ok else LINE)
        self.removebtn.configure(state='normal' if active and unlocked else 'disabled',fg='#FFB6A9')
    def sync(self,force=False):
        if self.job:return
        try:
            stamp=self.store.stamp()
            if not force and stamp==self.last_stamp:return
            clean=self.colors==self.installed and not self.invalid
            self.last_stamp=stamp
            self.key,self.installed=self.store.current()
            self.error=self.notice=''
            if clean:self.set(self.installed)
        except Exception as e:
            self.key=None
            self.error=str(e)
        self.refresh()
    def tick(self):
        self.busy=self.store.busy()
        self.sync()
        self.refresh()
        self.w.after(1000,self.tick)
    def read_file(self,path):
        try:self.set(load(path))
        except Exception as e:messagebox.showerror('Cannot load palette',str(e))
    def undo(self):
        p=self.store.history/'previous.json'
        if p.exists():self.read_file(p)
        else:messagebox.showinfo('Previous palette','A previous palette will be available after your first Apply.')
    def open(self):
        f=filedialog.askopenfilename(parent=self.w,initialdir=ROOT/'palettes',filetypes=[('Color palettes','*.json')])
        if f:self.read_file(Path(f))
    def save(self):
        if self.invalid:return messagebox.showerror('Invalid color','Fix the highlighted color before saving.')
        folder=ROOT/'palettes';folder.mkdir(exist_ok=True)
        f=filedialog.asksaveasfilename(parent=self.w,initialdir=folder,defaultextension='.json',filetypes=[('Color palettes','*.json')])
        if not f:return
        try:
            p=Path(f).resolve()
            if p.suffix.lower()!='.json' or p.is_relative_to(HERE) or p.is_relative_to(HISTORY) or p.is_relative_to(TARGET.parents[2]) or p.parent==ROOT:raise ValueError('Choose a JSON file in the palettes folder or another personal folder.')
            write_json(p,self.colors)
        except Exception as e:messagebox.showerror('Cannot save palette',str(e))
    def remove(self):
        if self.job or self.error or not self.key:return
        self.removing=True
        self.job=self.pool.submit(self.store.remove,self.key)
        self.refresh();self.w.after(80,self.finish)
    def apply(self):
        if self.job or self.invalid or self.error:return
        self.removing=False
        self.sent=self.colors.copy()
        self.job=self.pool.submit(self.store.apply,self.sent,self.key)
        self.refresh();self.w.after(80,self.finish)
    def finish(self):
        if not self.job.done():return self.w.after(80,self.finish)
        job=self.job
        self.job=None
        try:
            self.key=job.result()
            self.last_stamp=self.store.stamp()
            if self.removing:
                self.notice='Changes removed. Your palette is ready to reapply.'
            else:
                self.installed=self.sent
                self.notice='Palette applied and verified.' if self.colors==self.sent else 'Applied. Further edits are pending.'
        except Exception as e:
            self.sync(True)
            messagebox.showerror('Removal stopped' if self.removing else 'Apply stopped',str(e))
        self.refresh()
    def close(self):
        if self.job:return
        if self.colors!=self.installed and not messagebox.askyesno('Close editor','Close without applying these edits? Saved palettes will be kept.'):return
        self.w.destroy()

if __name__=='__main__':
    ctypes.windll.user32.SetProcessDPIAware()
    root=tk.Tk()
    root.tk.call('tk','scaling',96/72)
    App(root)
    root.mainloop()
