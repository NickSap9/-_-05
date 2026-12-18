"""Серия «Горизонты». Генеративная графика, NumPy и Pillow."""
import numpy as np
from PIL import Image
from pathlib import Path
base=Path(__file__).resolve().parents[1]
y,x=np.mgrid[0:800,0:1200]/800
for i,palette in enumerate(['e7d7b7 e26b3f 88afa9 418c99 27627b 133a51','f4ce91 fff4ca d97445 b4432a 842d36 411e38','183457 f7d6a6 508ca6 356480 133953 091f37','f9dfb8 e55b49 eba146 bb5439 714555 343651'],1):
 colors=np.array([list(bytes.fromhex(c)) for c in palette.split()])
 rng=np.random.default_rng(i)
 a=np.zeros(x.shape,int)
 a[(x-(.42 if i%2 else .93))**2+(y-.34)**2<.177**2]=1
 for j in range(4):
  h=.47+.126*j+.093*np.sin(x*(3+i*.4)+i+j*1.42)+.035*np.cos(9*x+j)+.01*np.sin(20*x+i)
  a[y>h]=2+j
 v=colors[a].astype(float)
 v+=rng.normal(0,6,y.shape)[:,:,None]+(np.sin(y*360+20*np.sin(x*4+i)+x*12)>0.95)[:,:,None]*np.where(a[:,:,None]>1,24,0)
 im=Image.fromarray(v.clip(0,255).astype('uint8'))
 im.save(base/f'docs/original/{i}.png')
 im.save(base/f'static/{i}.webp',lossless=True,method=6)
