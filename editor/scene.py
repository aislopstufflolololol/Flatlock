"""A tagged perspective street scene. Coordinates are in the 420 x 238 preview."""
def street(c,colors):
    ink='#444951'
    def shape(role,*coords):
        c.create_polygon(*coords,fill=colors[role],outline=ink,width=1,tags=(role,))
    def box(role,x,y,w,h):
        shape(role,x,y,x+w,y,x+w,y+h,x,y+h)
    def oval(role,x,y,rx,ry):
        c.create_oval(x-rx,y-ry,x+rx,y+ry,fill=colors[role],outline=ink,tags=(role,))
    def line(role,width,*coords):
        c.create_line(*coords,width=width,fill=colors[role],capstyle='round',tags=(role,))
    # Distant skyline and the gate at the end of the street.
    for x,y,w in [(129,55,47),(174,30,32),(202,64,54),(247,41,31),(272,21,44)]:
        box('backdrop',x,y,w,106)
        box('backdrop',x+5,y-6,w-10,6)
    line('backdrop',3,190,24,190,12)
    box('base',137,94,146,59)
    box('base',136,90,148,8)
    box('base',172,84,76,8)
    box('trim',191,113,38,38)
    for x in (175,232):box('base',x,103,11,48)
    box('floor',-2,145,425,95)
    shape('street',188,145,232,145,325,240,95,240)
    shape('edge',181,145,188,145,95,240,73,240)
    shape('edge',232,145,239,145,347,240,325,240)
    # Left wall, brick course, right shop front and inset panes.
    shape('wall',-2,-2,57,-2,156,72,156,151,-2,197)
    shape('warm',-2,125,156,128,156,151,-2,197)
    shape('trim',-2,111,156,121,156,130,-2,126)
    shape('trim',39,-2,59,-2,162,71,158,78)
    shape('facade',264,74,365,-2,422,-2,422,197,264,151)
    shape('trim',258,71,360,-2,380,-2,263,78)
    for i in range(3):
        x=277+i*47
        shape('window',x,85-i*20,x+33,73-i*20,x+33,117,x,119)
        line('trim',3,x+16,80-i*20,x+16,117)
    shape('trim',264,123,422,117,422,131,264,130)
    shape('window',349,135,412,136,412,190,349,172)
    box('sign',101,53,37,62)
    for y in (62,79,96):box('accent',108,y,23,10)
    # Hanging pennants and individual bulbs.
    for j in range(7):
        x=143+20*j
        y=43+int(17*(1-((x-203)/70)**2))
        shape('holiday',x,y,x+18,y,x+10,y+17)
        oval('lights',x+10,y+18,5,5)
    # Tree, grass, and shipping crates.
    shape('green',269,157,325,164,372,186,294,178)
    shape('tree',311,166,317,117,298,100,304,96,318,109,333,91,336,98,324,119,325,168)
    for x,y,r in [(300,97,20),(334,94,23),(315,73,25)]:
        oval('tree',x,y,r,r)
    for x,y in [(62,151),(21,164),(43,122)]:
        shape('prop',x,y,x+32,y,x+42,y-7,x+11,y-7)
        shape('prop',x+32,y,x+42,y-7,x+42,y+22,x+32,y+31)
        box('prop',x,y,32,31)
        line('trim',3,x+3,y+3,x+29,y+28)

import numpy as np
from PIL import Image,ImageDraw
from sphere import shade

class StreetLighting:
    """Cache visible pixels and normals from the same shapes used for picking."""
    def __init__(self,c):
        ids=Image.new('I',(420,238))
        pen=ImageDraw.Draw(ids)
        objects={}
        for item in c.find_all():
            role=c.gettags(item)[0]
            pts=c.coords(item)
            kind=c.type(item)
            objects[item]=(role,kind,pts)
            if kind=='polygon':
                pen.polygon(pts,fill=item,outline=0)
            elif kind=='oval':
                pen.ellipse(pts,fill=item,outline=0)
            elif kind=='line':
                pen.line(pts,fill=item,width=int(float(c.itemcget(item,'width'))))
        ids=np.asarray(ids)
        yy,xx=np.mgrid[:238,:420].astype('float32')
        nx=np.zeros_like(xx)
        ny=np.zeros_like(yy)
        regions={}
        for item,(role,kind,pts) in objects.items():
            mask=ids==item
            regions.setdefault(role,[]).append(item)
            mid=sum(pts[::2])/len(pts[::2])
            if kind=='oval':
                x0,y0,x1,y1=pts
                nx[mask]=(xx[mask]-mid)/((x1-x0)/2)
                ny[mask]=((y1+y0)/2-yy[mask])/((y1-y0)/2)
            elif role in ('floor','edge','street','green'):
                ny[mask]=.79
            elif role in ('wall','warm') or (role=='trim' and mid<166 and kind!='line'):
                nx[mask]=.66
            elif role in ('facade','window') or (role=='trim' and mid>260):
                nx[mask]=-.66
            elif role=='prop' and kind=='polygon':
                if pts[3]<pts[1]:nx[mask]=.72
                elif pts[5]<pts[1]:ny[mask]=.8
            elif role=='holiday':
                ny[mask]=.15
        nz=np.sqrt(np.maximum(0,1-nx*nx-ny*ny))
        self.regions={}
        for role,items in regions.items():
            y,x=np.nonzero(np.isin(ids,items))
            self.regions[role]=(y,x,(nx[y,x],ny[y,x],nz[y,x]),(xx[y,x]-210)/175,(110-yy[y,x])/100)
    def render(self,colors,light):
        # A transparent overlay leaves flat colors, outlines and the sky untouched.
        pixels=np.zeros((238,420,4),dtype=np.uint8)
        for role,style in colors.get('finishes',{}).items():
            if style=='Flat' or role not in self.regions:continue
            y,x,normal,u,v=self.regions[role]
            dx=light[0]*1.45-u
            dy=light[1]*1.35-v
            distance=dx*dx+dy*dy
            scale=1/np.sqrt(.62+distance)
            rgb=shade(colors[role],style,dx*scale,dy*scale,normal,1.28/(1+.42*distance))
            pixels[y,x,:3]=np.rint(rgb).astype('uint8')
            pixels[y,x,3]=255
        return Image.fromarray(pixels)
