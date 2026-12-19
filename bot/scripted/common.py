import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,cv2 as cv,subprocess,wave
from math import *
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache
cv.setNumThreads(1)
W,H=720,1280
F=60;sr=48000
def smooth(t):t=max(0,min(1,t));return t*t*t*(10+t*(-15+6*t))
def col(rgb):return np.array(tuple(bytes.fromhex(rgb))[::-1],float)
def byte(a):return np.clip(a,0,255).astype('uint8')
def text(im,s,y,size,c,font='Bold',x=360):
 f=ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+font+'.ttf',size)
 a,b,r,d=f.getbbox(s);p=Image.new('L',(r-a+8,d-b+8));ImageDraw.Draw(p).text((4-a,4-b),s,font=f,fill=255)
 m=np.array(p)[:,:,None]/255;h,w=m.shape[:2];v=im[y-h//2:y-h//2+h,x-w//2:x-w//2+w];v[:]=byte(v*(1-m)+m*col(c))
def bg(seed):
 y,x=np.ogrid[:H,:W];r=np.exp(-((x-250)**2+(y-400)**2)/820000);noise=np.random.default_rng(seed).normal(0,1.1,(H,W))
 return byte(col('090d16')+(r[:,:,None])*col('202936')+noise[:,:,None])
def mix(im,src,mask,x,y):
 h,w=src.shape[:2];v=im[y:y+h,x:x+w];m=mask[:,:,None].astype('float32');v[:]=v*(1-m)+src*m
class Audio:
 def __init__(self,d):
  self.a=np.zeros((sr*d,2));self.rng=np.random.default_rng(82)
 def add(self,t,v,pan):
  j=round(t*sr);n=min(len(v),len(self.a)-j)
  if n>0:self.a[j:j+n]+=v[:n,None]*np.array([sqrt(1-pan),sqrt(1+pan)])
 def hit(self,t,k,amp=.2,pan=0,soft=0):
  x=np.arange(sr*1.15)/sr;f=220*2**(k/12);p=2*pi*f*x;noise=self.rng.normal(size=len(x))
  v=(np.sin(p)*np.exp(-x*(5+soft*3))+.33*np.sin(2.004*p)*np.exp(-x*12)+.17*np.sin(p*3.89)*np.exp(-x*33))*(1-np.exp(-x*1600))
  v+=.44*noise*np.exp(-x*360)+.6*np.sin(2*pi*124*x)*np.exp(-x*61)
  self.add(t,v*amp,pan)
 def slide(self,t,d,pan,amp=.025):
  x=np.arange(round(sr*d))/sr;v=self.rng.normal(size=len(x));v=np.convolve(v,np.ones(15)/4,'same')
  self.add(t,v*np.sin(pi*x/d)**1.7*amp,pan)
 def write(self,name):
  a=self.a
  for d,g in [(.067,.12),(.113,.068),(.243,.06)]:
   j=int(sr*d);a[j:]+=a[:-j,::-1]*g
  a[-12000:]*=np.linspace(1,0,12000)[:,None]
  with wave.open(name+'.wav','wb') as w:
   w.setparams((2,2,sr,0,'NONE',''));w.writeframes((np.tanh(a*1.2/abs(a).max())*30000).astype('<i2').tobytes())
def render(name,draw,d):
 cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(F),'-i','-','-i',name+'.wav','-vcodec','libx264','-preset','veryfast','-threads','4','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',name+'.mp4']
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for i in range(d*F):p.stdin.write(draw(i/F).tobytes())
 p.stdin.close();assert p.wait()==0
