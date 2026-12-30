from engine import *
import unittest, tempfile

class EditorTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)
        self.pack=self.path/'pak05_dir.vpk'
        self.pack.write_bytes(BASE.read_bytes())
        self.other=self.path/'pak06_dir.vpk'
        self.other.write_bytes(b'CompLock sentinel')
        self.store=Store(self.pack,self.path/'history',lambda:False)
    def tearDown(self):
        self.assertEqual(self.other.read_bytes(),b'CompLock sentinel')
        self.assertFalse(list(self.path.glob('*.tmp')))
    def test_full_roundtrip(self):
        c={k:'#%06X'%(i*900000) for i,k in enumerate(DEFAULT)}
        c['hero']='#FFFFFF'
        k=self.store.apply(c,ORIGINAL)
        self.assertEqual((k,c),self.store.current())
        self.assertEqual(load(self.store.history/'previous.json'),DEFAULT)
        self.assertEqual(self.store.apply(DEFAULT,k),ORIGINAL)
        self.assertEqual(self.pack.read_bytes(),BASE.read_bytes())
        self.assertEqual(load(self.store.history/'previous.json'),c)
    def test_finishes(self):
        from pack import unpack
        c=dict(DEFAULT, finishes={k:list(SURFACES)[i%5] for i,k in enumerate(DEFAULT)})
        c['finishes']['hero']='Shiny'
        c['finishes']['holiday']='Matte'
        c['finishes']['lights']='Eggshell'
        c['finishes']['tree']='Satin'
        k=self.store.apply(c,ORIGINAL)
        self.assertEqual(self.store.current(),(k,validate(c)))
        source=index(BASE)
        for path,v in index(self.pack).items():
            if path not in ROLES:continue
            b=read(v)
            self.assertEqual(finish(b),c['finishes'][ROLES[path]])
            x,y=unpack(b)
            old,flags=unpack(read(source[path]))
            self.assertEqual(x[-224:],old[-224:])
            self.assertEqual(sum(a!=b for a,b in zip(y,flags)),int(finish(b)!='Flat'))
        self.assertEqual(self.store.apply(DEFAULT,k),ORIGINAL)
        with self.assertRaises(ValueError):validate(dict(DEFAULT,finishes={'hero':'bad'}))
    def test_one_category(self):
        c=dict(DEFAULT,hero='#FF00AA')
        self.store.apply(c,ORIGINAL)
        self.assertEqual(self.store.current()[1],c)
    def test_reject(self):
        for c in [{},dict(DEFAULT,wall='000'),dict(DEFAULT,floor='#xx5544')]:
            with self.assertRaises(ValueError):self.store.apply(c,ORIGINAL)
        with self.assertRaises(ValueError):self.store.apply(DEFAULT,'stale')
        self.pack.write_bytes(b'another mod')
        with self.assertRaises(ValueError):self.store.apply(DEFAULT,ORIGINAL)
        self.assertEqual(self.pack.read_bytes(),b'another mod')
    def test_removal_guards(self):
        self.store.busy=lambda:True
        with self.assertRaises(ValueError):self.store.remove(ORIGINAL)
        self.store.busy=lambda:False
        with self.assertRaises(ValueError):self.store.remove('stale')
        self.assertEqual(digest(self.pack),ORIGINAL)
        self.pack.write_bytes(b'CompLock')
        with self.assertRaises(ValueError):self.store.remove(ORIGINAL)
        self.assertEqual(self.pack.read_bytes(),b'CompLock')
    def test_legacy_hit_shading(self):
        c=dict(DEFAULT,suppress_hit_shading=True,finishes={'hero':'Eggshell'})
        self.pack.write_bytes(build(c))
        old=digest(self.pack)
        write_json(self.store.history/(old+'.json'),c)
        self.assertEqual(self.store.current(),(old,c))
        key=self.store.apply(c,old)
        self.assertNotEqual(old,key)
        self.assertEqual(self.store.current(),(key,dict(DEFAULT,finishes={'hero':'Eggshell'})))
        self.assertEqual(self.store.apply(DEFAULT,key),ORIGINAL)
    def test_running(self):
        for states in [[True],[False,True]]:
            self.store.busy=lambda:states.pop(0)
            with self.assertRaises(ValueError):self.store.apply(dict(DEFAULT,wall='#000000'),ORIGINAL)
            self.assertEqual(digest(self.pack),ORIGINAL)
if __name__=='__main__':unittest.main()
