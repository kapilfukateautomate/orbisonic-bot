"""ring_countdown: the owner's own design (brief "Escape_1794", 19 Dec 2026), made a daily pattern.
The drawing, timing and sound are the brief's, line for line; only these change per video
(environment variables, set by bot/sim/concepts/ring_countdown.py):
  NAME  file name   RINGS  number of rings (brief: 1794)   KEY  musical key 0..4 (brief: 1)
  HUE   colour turn in degrees (brief: 0)   ROT  where the run starts, radians (brief: 0)
With none set it makes exactly the brief's video. Run: python countdown.py [preview]
"""
import os, sys, subprocess, colorsys, wave, math, random
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, cv2 as cv
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
from math import *
cv.setNumThreads(1)
K=int(os.getenv('KEY','1'))
name=os.getenv('NAME','Escape_1794')
N=int(os.getenv('RINGS','1794'))
HUE=float(os.getenv('HUE','0'))
ROT=float(os.getenv('ROT','0'))
W,H=720,1280
fps=60;D=20;sr=44100
P=pi*2
def unit(a):return complex(cos(a),sin(a))
def clamp(x):return min(max(x,0),1)
def smooth(x):x=clamp(x);return x*x*(3-2*x)
@lru_cache(None)
def col(h,s=0.78,l=1):return tuple(int(v*255) for v in colorsys.hsv_to_rgb(h%360/360,s,l)[::-1])
def color(x,s=.78,l=1):return col(round(x)%360,s,l)
white=(255,252,252)
def pt(z):return (round(z.real),round(z.imag))
def scale(c,f):return tuple(round(q*f) for q in c)
def line(a,b,c,w=1):cv.line(im,pt(a),pt(b),c,w,cv.LINE_AA)
def dot(z,r,c):cv.circle(im,pt(z),max(1,round(r)),c,-1,cv.LINE_AA)
def arc(z,r,a,b,c,w=2):
 cv.ellipse(im,pt(z),(round(r),round(r)),0,a*180/pi,b*180/pi,c,w,cv.LINE_AA)
def ring(z,r,c,w=2):cv.circle(im,pt(z),max(1,round(r)),c,w,cv.LINE_AA)
def spray(z,c,t,n=12,seed=0,v=130):
 if t<0 or t>=.66:return
 for i in range(n):
  vel=unit(i*2.4+seed)*v*(.4+.73*sin(i*34+seed)**2);p=z+t*vel+106j*t*t
  line(p,p+.045*vel,scale(c,(1-t/.66)**.7),2)
@lru_cache(512)
def textmask(txt,size,bold):
 font_path=os.path.join(os.getenv('FONT_DIR','/usr/share/fonts/truetype/open-sans'),'OpenSans-'+('Bold' if bold else 'Regular')+'.ttf')
 if not os.path.isfile(font_path) and os.name=='nt':font_path=os.path.join(os.getenv('WINDIR','C:/Windows'),'Fonts','arialbd.ttf')
 f=ImageFont.truetype(font_path,size)
 a,b,x,y=f.getbbox(txt)
 p=Image.new('L',(x-a+8,y-b+8));ImageDraw.Draw(p).text((4-a,4-b),txt,font=f,fill=255)
 return np.array(p).astype(np.float32)[:,:,None]/255
def label(txt,y,size,c=white,bold=True,x=360):
 mask=textmask(str(txt),size,bold);h,w=mask.shape[:2];xx=x-w//2;yy=y-h//2
 area=im[yy:yy+h,xx:xx+w];area[:]=area*(1-mask)+mask*np.array(c,dtype=np.float32)
audio=np.zeros(sr*D)
def note(t,k,amp=.15,length=.43,style=0):
 if t<0 or t>=D:return
 start=round(t*sr);size=min(len(audio)-start,int(sr*length));x=np.arange(size)/sr
 steps=[0,2,4,7,9]
 f=220*2**((steps[k%5]+12*(k//5)+(K%5))/12)
 a=P*f*x;env=(1-np.exp(-x*520))*np.exp(-6*x/length)
 y=np.sin(a+style*.55*np.exp(-x*45)*np.sin(a*2.01))+.28*np.sin(a*2.003)*np.exp(-x*14)+.12*np.sin(a*3.02)*np.exp(-x*29)
 audio[start:start+size]+=amp*env*y
def chord(t,k=0):
 for i,j in enumerate([0,2,4,5,7]):note(t+.055*i,j+k,.13,1.55)
def soundfile():
 for delay,gain in [(.16,.15),(.29,.09)]:
  s=int(delay*sr);audio[s:]+=audio[:-s]*gain
 audio[-11025:]*=np.linspace(1,0,11025)
 a=np.tanh(audio*min(4,.68/(abs(audio).max()+1e-4)))
 with wave.open(name+'.wav','wb') as w:
  w.setparams((1,2,sr,0,'NONE',''));w.writeframes((a*30000).astype('<i2').tobytes())
def counts(n):
 """The brief's rings broken by the end of each run, scaled to n rings (the last run leaves 1)."""
 out=[];prev=0
 for c in [6,74,268,477,701,987]:
  prev=max(prev+1,round(c*n/1794));out.append(prev)
 return out+[n-1,n]
C=360+620j
base=np.full((H,W,3),(14,5,4),np.uint8)
# Choreographed intervals along the inside surface with free flights between cascades
A=list(zip([.56,2.13,3.84,6.66,8.75,11.06,13.43,18.53],[1.18,3.24,5.58,8.22,10.17,12.94,16.98,18.56],counts(N)))
runs=[];hits=[];prev=0;last=0;theta=.65+ROT
for i,(st,en,count) in enumerate(A):
 dur=st-last;n=0 if i==0 else (3 if i==7 else 1 if dur<.7 else 2)
 step=2.33+.17*sin(i)
 start=theta+n*step;turn=(en-st)*[1.6,-1.5,1.9,1.57,-1.93,2.1,-2.23,0][i]
 runs.append((last,st,en,prev,count,theta,start,turn,n,step))
 for k in range(n):
  h=last+(st-last)*k/n
  hits.append((h,theta+k*step))
  note(h,k+1,.24,.53,1);note(h,-5,.16,.31)
 for j in range(count-prev):
  u=(j+.5)/(count-prev);tm=st+(en-st)*acos(1-2*u)/pi
  if j%max(1,int((count-prev)/(en-st)/27))==0:note(tm,(j//max(1,round((count-prev)/9)))%10,.051,.14,2)
 for j in range(round((en-st)*7)):
  note(st+j/7,[0,2,3,4,5,7,6,8,9,7,5,4,3,2,4,5][j%16]+i%3,.137,.59,1)
 theta=start+turn;prev=count;last=en
chord(18.56);note(18.56,-5,.29,1.4)
for j in range(36):
 note(.04+j*.5,[-5,-3,-2,-4][j//4%4],.062,1.15)
def state(t):
 for idx,(last,st,en,prev,count,theta,start,turn,n,step) in enumerate(runs):
  if t<st:
   u=(t-last)/(st-last)
   if not n:z=(u*180+(1-u)*(-54))*unit(start)-34j*sin(u*pi)
   else:
    m=floor(u*n);v=u*n-m
    z=180*((1-v)*unit(theta+step*m)+v*unit(theta+step*(m+1)))-32j*v*(1-v)
   return prev,z,(start-1.02*(1-u) if not n else theta+step*n*u),0,idx
  if t<en:
   v=(t-st)/(en-st);f=.5-.5*cos(v*pi)
   ang=start+turn*v+.12*sin(v*P)
   return prev+(count-prev)*f,unit(ang)*(180+23*sin(pi*v)),ang,sin(v*pi),idx
 return N,unit(theta)*(180+490*(t-en))+95j*(t-en)**2+280*(t-en)**2,theta,0,7
def draw(t):
 global im
 im=base.copy()
 u,z,a,p,idx=state(t);n=floor(u);left=N-n
 h=174+u*.225*(1794/N)+t*12+HUE
 for j in range(min(32,left)-1,-1,-1):
  r=196+4.48*(j+n+1-u)
  ang=a+(.041+.034*sin(1.1*t))*j+.35*sin(j*.09)*sin(t*1.6)
  gap=.263+.032*cos(j*.15)
  c=color(h+5.55*j,.85,clamp((340-r)/20))
  arc(C,r,ang+gap,ang+P-gap,c,2 if j else 4)
  if j%3==0:
   for b in (ang-gap,ang+gap):dot(C+r*unit(b),1,c)
 for when,b in hits:
  if 0<=t-when<.39:
   s=t-when;ring(C+180*unit(b),5+110*s,scale(white,.78*(1-s/.39)),2)
   spray(C+180*unit(b),color(h),s,12,b,195)
 # Shards emitted at the actual opening
 for q in range(0,32,2):
  d=q/fps
  if d>t:break
  ux,zx,ax,px,_=state(t-d)
  if px<.04:continue
  for j in range(8):
   seed=j+8*round((t-d)*fps);side=(-1)**j
   origin=C+196*unit(ax+.263*side)
   v=unit(ax+side*(.58+sin(seed*4)*.8))*(106+158*cos(seed)**2)
   pt0=origin+d*v+d*d*160j
   line(pt0,pt0+.035*v,color(h+seed%54,.65,(1-d*1.8)*.92),2)
 if not left:
  s=t-18.56
  for i in range(130):
   if s<1.32:
    v=unit(P*i/130);x=C+v*(195+s*(60+110*sin(i)**2))+s*s*108j
    line(x,x+v*7,color(i*3+HUE,.68,max(.01,1-s/1.32)),3)
 for i in range(21,0,-1):
  b=state(max(0,t-i/120))[1];e=state(max(0,t-(i-1)/120))[1]
  line(C+b,C+e,color(h-i*2,.74,(1-i/22)**1.4),int(1+19*(1-i/22)))
 dot(C+z,15,color(h,.6));dot(C+z,12,white)
 label('Can it escape',165,44)
 label(f'{N:,} rings?',232,60,color(173+HUE,.57))
 label(f'{left:,}',1051,78 if left else 86,white)
 label('R I N G S   L E F T' if left else 'E S C A P E D',1126,22,color(h,.43))
 small=cv.resize(im,(180,320),interpolation=cv.INTER_AREA)
 glow=cv.GaussianBlur(small,(15,15),3)
 return cv.addWeighted(im,1,cv.resize(glow,(W,H)),.47,-4)
if __name__=='__main__':
 if len(sys.argv)>1:
  cv.imwrite(name+'_preview.jpg',np.hstack([cv.resize(draw(t),(216,384),interpolation=cv.INTER_AREA) for t in [.2,4.73,12.4,18.1,18.77]]))
 else:
  soundfile()
  p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','720x1280','-r','60','-i','-','-i',name+'.wav','-c:v','libx264','-preset','veryfast','-threads','4','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',name+'.mp4'],stdin=subprocess.PIPE)
  for f in range(D*fps):p.stdin.write(draw(f/fps).tobytes())
  p.stdin.close();assert p.wait()==0
  os.remove(name+'.wav')
