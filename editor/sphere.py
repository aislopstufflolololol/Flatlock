"""Orthographic, analytic sphere with a movable key light and soft floor shadow."""
import numpy as np
from PIL import Image
from pack import SURFACES

Y,X=np.mgrid[:238,:420].astype('float32')
x=(X-210)/95
y=(109-Y)/95
r=x*x+y*y
z=np.sqrt(np.maximum(0,1-r))
mask=np.clip((1-np.sqrt(r))*95+.5,0,1)
ground=np.exp(-((X-210)/99)**2-((Y-213)/9)**2)
falloff=np.exp(-((X-210)/225)**2-((Y-142)/170)**2)
bg=(np.array([21,26,32])+falloff[:,:,None]*[45,51,56])*(1-.76*ground[:,:,None])
def shade(color,style,falloff_x,falloff_y,normal,attenuation=1):
    # Both previews use the same linear diffuse and roughness-dependent highlight.
    nx,ny,nz=normal
    base=np.array(list(bytes.fromhex(color[1:])),dtype='float32')/255
    rough=SURFACES[style][0]
    if rough is None:return base*255
    q=rough/255
    lx,ly=falloff_x,falloff_y
    lz=np.sqrt(np.maximum(.02,1-lx*lx-ly*ly))
    nl=np.clip(nx*lx+ny*ly+nz*lz,0,1)
    nh=np.clip((nx*lx+ny*ly+nz*(lz+1))/np.sqrt(2+2*lz),0,1)
    diffuse=.12+.13*(ny+1)/2+.86*nl*attenuation
    spec=(.012+.98*(1-q)**2)*nh**(3+1.7/(q**3+.003))
    spec+=.095*(1-q)*nh**(4+15*(1-q))+.115*(1-q)*(1-nz)**3
    return 255*np.clip(base**2.2*diffuse[...,None]+(spec*attenuation)[...,None],0,1)**(1/2.2)

def render(color,style,light=(-.48,.67)):
    rgb=shade(color,style,*light,(x,y,z))
    return Image.fromarray(np.rint(bg*(1-mask[:,:,None])+rgb*mask[:,:,None]).astype('uint8'))
