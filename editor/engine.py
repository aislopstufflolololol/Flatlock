import json, os, re, tempfile, psutil
from pack import Path,sha256,md5,tint,lit,finish,hero_proxy,SURFACES,index,read,archive
HERE=Path(__file__).resolve().parent
import sys
FROZEN=getattr(sys,'frozen',False)
ROOT=Path(os.environ['LOCALAPPDATA'])/'Flatlock' if FROZEN else HERE.parent
HISTORY=ROOT/'history' if FROZEN else HERE/'history'
BASE=ROOT/'neutral-default.vpk'
ORIGINAL='f86f8fb8479400c76ae16ba864300c159748e9379c7e6bd6bf9dc2c0894f2090'
LEGACY_BASE=ROOT/'flatlock-v4.vpk'
def game_dir():
    path=os.environ.get('FLATLOCK_CITADEL')
    if not path and (ROOT/'citadel.txt').exists():
        path=(ROOT/'citadel.txt').read_text(encoding='utf-8-sig').strip()
    return Path(path) if path else Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam/steamapps/common/Deadlock/game/citadel'

TARGET=game_dir()/'addons/pak05_dir.vpk'
LEGACY_HASH='cf35f399fda769095648b3cfa6e133e9e14fc0843edc678474cb37376d9987bc'
raw=(HERE/'materials.json').read_bytes()
if sha256(raw).hexdigest()!='1072df38d13052fc5994066a03fd1664ebe7131a70303afbe4d3e818a75aaff6':
    raise ValueError('The material list changed')
meta=json.loads(raw)
DEFAULT=meta['defaults']
ROLES=meta['roles']

def validate(colors):
    if not isinstance(colors,dict):raise ValueError('Invalid palette')
    colors=colors.copy()
    suppress=colors.pop('suppress_hit_shading',False)
    if type(suppress) is not bool:raise ValueError('Invalid hit shading option')
    styles=colors.pop('finishes',{})
    if not isinstance(styles,dict) or not styles.keys()<=DEFAULT.keys() or any(not isinstance(v,str) or v not in SURFACES for v in styles.values()):
        raise ValueError('Invalid surface finish')
    if colors.keys()!=DEFAULT.keys() or not all(isinstance(c,str) and re.fullmatch('#[0-9a-fA-F]{6}',c) for c in colors.values()):
        raise ValueError('Choose a palette with all 18 hex colors.')
    result={k:c.upper() for k,c in colors.items()}
    styles={k:v for k,v in styles.items() if v!='Flat'}
    if suppress:result['suppress_hit_shading']=True
    if styles:result['finishes']=styles
    return result

def active_palette(colors):
    # Keep the original build path for identifying and removing old packs.
    colors=validate(colors)
    colors.pop('suppress_hit_shading',None)
    return colors

def running():
    return any((p.info['name'] or '').lower()=='deadlock.exe' for p in psutil.process_iter(['name']))

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def write_json(path,colors):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w') as f:
        json.dump(validate(colors),f,indent=2)
    os.replace(f.name,path)

def load(path):
    return validate(json.loads(path.read_text()))

def build(colors,legacy=False):
    source,expected=(LEGACY_BASE,LEGACY_HASH) if legacy else (BASE,ORIGINAL)
    colors=validate(colors)
    if digest(source)!=expected:raise ValueError('The saved default pack changed. Installation blocked.')
    if colors==DEFAULT:return source.read_bytes()
    files={}
    for k,v in index(source).items():
        b=read(v)
        r=ROLES.get(k)
        if r and colors[r]!=DEFAULT[r]:b=tint(b,colors[r])
        if r=='hero' and colors.get('suppress_hit_shading'):b=hero_proxy(b,True)
        files[k]=lit(b,colors.get('finishes',{}).get(r,'Flat'))
    return archive(files)

def verify(path,colors):
    raw=path.read_bytes()
    if md5(raw[:-16]).digest()!=raw[-16:]:raise ValueError('Archive checksum failed')
    src=index(BASE)
    dest=index(path)
    if src.keys()!=dest.keys():raise ValueError('Material list mismatch')
    for k,v in dest.items():
        b=read(v)
        role=ROLES.get(k)
        if role and tint(b)!=colors[role]:raise ValueError('Color verification failed for '+k)
        style=colors.get('finishes',{}).get(role,'Flat')
        if role and finish(b)!=style:raise ValueError('Finish verification failed for '+k)
        if role=='hero':
            if hero_proxy(b)==bool(colors.get('suppress_hit_shading')):
                raise ValueError('Hero status setting did not match')
            if colors.get('suppress_hit_shading'):continue
        if (not role or (colors[role]==DEFAULT[role] and style=='Flat')) and b!=read(src[k]):
            raise ValueError('Unrelated entry changed')

class Store:
    def __init__(self,target=TARGET,history=HISTORY,busy=running):
        self.target=target
        self.history=history
        self.busy=busy
    def stamp(self):
        try:
            st=self.target.lstat()
            return (st.st_ino,st.st_mtime_ns,st.st_size,st.st_nlink,st.st_file_attributes)
        except FileNotFoundError:
            return None if self.target.parent.is_dir() else 'missing folder'
    def current(self):
        if not self.target.parent.is_dir():
            raise ValueError('Deadlock add-ons folder unavailable.')
        if self.stamp() is None:
            last=self.history/'removed.json'
            return None,active_palette(load(last)) if last.is_file() else DEFAULT.copy()
        if not self.target.is_file() or self.target.is_symlink() or self.target.stat().st_nlink!=1:
            raise ValueError('Linked or invalid pack. Changes blocked.')
        key=digest(self.target)
        if key in (ORIGINAL,LEGACY_HASH):return key,DEFAULT.copy()
        profile=self.history/(key+'.json')
        if not profile.is_file():raise ValueError('Another pack occupies pak05. Changes blocked to protect other mods.')
        colors=load(profile)
        if sha256(build(colors)).hexdigest()!=key and sha256(build(colors,legacy=True)).hexdigest()!=key:raise ValueError('Saved pack does not match its palette.')
        return key,colors
    def apply(self,colors,expected):
        colors=active_palette(colors)
        if self.busy():raise ValueError('Close Deadlock before applying.')
        key,old=self.current()
        if key!=expected:raise ValueError('Installed pack changed. Reopen the editor.')
        data=build(colors)
        new=sha256(data).hexdigest()
        if new==key:return key
        with tempfile.NamedTemporaryFile(prefix='flatlock-',suffix='.tmp',dir=self.target.parent,delete=False) as f:
            tmp=Path(f.name)
        try:
            with tmp.open('wb') as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            verify(tmp,colors)
            if digest(tmp)!=new:raise ValueError('Staged file changed')
            write_json(self.history/(new+'.json'),colors)
            write_json(self.history/'previous.json',old)
            if self.busy() or (expected is not None and digest(self.target)!=expected):raise ValueError('Game opened or pack changed. Retry after closing Deadlock.')
            if expected is None:
                # On Windows rename fails if another mod claimed the empty slot.
                os.rename(tmp,self.target)
            else:
                os.replace(tmp,self.target)
            if digest(self.target)!=new:raise ValueError('Installed file verification failed.')
            return new
        finally:
            tmp.unlink(missing_ok=True)

    def remove(self,expected):
        if self.busy():raise ValueError('Close Deadlock before removing changes.')
        key,old=self.current()
        if not expected or key!=expected:raise ValueError('Pack changed. Refresh the editor.')
        if digest(BASE)!=ORIGINAL:raise ValueError('Default pack unavailable. Cannot guarantee reinstallation.')
        write_json(self.history/'removed.json',old)
        if self.busy() or self.target.is_symlink() or digest(self.target)!=key:
            raise ValueError('Game opened or pack changed. Removal stopped.')
        self.target.unlink()
        return None
