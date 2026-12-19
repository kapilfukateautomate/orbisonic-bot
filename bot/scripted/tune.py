"""tune_rings: the owner's own design (brief "Escape_2048", 19 Dec 2026), made a daily pattern.
The drawing, timing and sound are the brief's, line for line; only these change per video
(environment variables, set by bot/sim/concepts/tune_rings.py):
  NAME  file name   RINGS  number of rings (brief: 2048)
  RUNS / MISS  comma lists: rings cleared in each run / bounces before it (same totals, so the
               longest run still starts at 32 s and the gold last ring at 37 s)
  NOTES  comma list of the tune (semitones from middle C; empty = the brief's Ode to Joy)
  ROOT   bass note for NOTES   STARS  star field seed (brief: 78)   PAL  colour turn 0..5
With none set it makes exactly the brief's video. Run: python tune.py [preview]
"""
import os
from common import *
import sys,bisect,random
from cmath import rect,phase
D=41
name=os.getenv('NAME','Escape_2048')
def ints(key,default):
 v=os.getenv(key,'').strip()
 return [int(x) for x in v.split(',')] if v else default
runs=ints('RUNS',[4,6,3,8,5,7,4,5,10,0])
miss=ints('MISS',[3,2,3,1,3,2,2,3,2,5])
N=int(os.getenv('RINGS','2048'))
NOTES=ints('NOTES',[])
ROOT=int(os.getenv('ROOT','0'))
PAL=int(os.getenv('PAL','0'))
assert sum(runs)==52 and sum(miss)==26 and runs[-1]==0 and len(runs)==len(miss)==10
segments=[];hits=[];clears=[];gates=[]
a=1.1;t=.5;n=0;step=2.36
def diff(x):return abs(remainder(x,2*pi))
for j,(b,d) in enumerate(zip(miss,runs)):
 s=t+b*.5;target=a+b*step
 w=min([k/100 for k in range(-145,146) if abs(k)>34],key=lambda w:abs(w-(-1)**j*.73)+100*sum(max(0,.88-diff(m*(step-w*.5))) for m in range(1,b+1)))
 assert min(diff(m*(step-w*.5)) for m in range(1,b+1))>.66
 for m in range(b):
  hits.append((t,a))
  t+=.5;a+=step
  segments.append((t-.5,t,a-step,step,n,0))
 num=round((N-1)*sum(runs[:j+1])/52)-n if d else 1
 duration=d*.5 if d else .013
 turn=.31*(-1)**j
 for m in range(num):
  u=m*duration/num
  gates.append((a+u*turn-w*(t+u),w, (.47 if d else .26)+.036*sin(.28*m)+.026*sin(.73*m)))
 clears.append((t,duration,n,num))
 segments.append((t,t+duration,a,turn*duration,n,num))
 a+=turn*duration;t+=duration;n+=num
print('breaks',clears,flush=True)
assert n==N
ends=[p[1] for p in segments]
def state(t):
 if t<.5:return rect(1,1.1)+(t-.5)*1.13*(rect(1,1.1)-rect(1,1.1-step)),0,False
 if t>=ends[-1]:return rect(1+4*(t-ends[-1]),a),N,False
 l,r,ang,da,k,c=segments[bisect.bisect_right(ends,t)]
 u=(t-l)/(r-l)
 if c:return rect(1,ang+da*u),k+c*u,True
 return rect(1,ang)*(1-u)+rect(1,ang+da)*u,k,False
def tune():
 """(half-beat, note) pairs: the brief's Ode to Joy, or NOTES one per half-beat."""
 if not NOTES:
  melody=[4,4,5,7,7,5,4,2,0,0,2,4,4,2,2,None,4,4,5,7,7,5,4,2,0,0,2,4,2,0,0,None,2,2,4,0,2,4,5,4,0,2,4,5,4,2,0,2,7-12,None,4,4,5,7,7,5,4,2,0,0,2,4,2,0,0,None]
  beats=list(range(36))+[36,37,37.5,38,39,40,41,41.5,42,43,44,45,46,47]+list(range(48,64))
  return list(zip(beats+list(range(64,80)),melody+melody[16:32])),[0,7,0,7,0,7,0,7,0,7,0,7,0,7,7,0,7,0,7,0,7,0,2,7,0,7,0,7,0,7,7,0]
 return [(i,NOTES[i%len(NOTES)]) for i in range(80)],[ROOT+(7 if q%2 else 0) for q in range(32)]
def sound():
 A=Audio(D)
 notes,roots=tune()
 for i,k in notes:
  if k!=None:A.hit(i*.5,k+5,.21,.09*sin(i))
 for i in range(0,80,2):
  root=roots[i%64//2]
  A.hit(i*.5,root-19,.19,0);A.hit(i*.5+.25,root-12,.068,-.26)
 for l,ang in hits:A.hit(l,-7,.23,.42*cos(ang),1)
 for l,d,k,num in clears:
  for m in range(num):
   T=l+m*d/num;p=state(T)[0].real
   x=np.arange(970)/sr
   v=(np.sin(2*pi*(1040+550*m/num)*x)+A.rng.normal(size=len(x))*.64)*np.exp(-x*290)
   A.add(T,v*.054,.4*p)
  for m in range(round(d*4)):A.hit(l+m*.25,[17,21,24,29,24,21,17,12][m%8],.062,.3*state(l+m*.25)[0].real,1)
 for i,k in enumerate([-19,5,12,17,21,29]):A.hit(39.5+i*.046,k,.21)
 A.slide(39.45,.44,0,.04);A.write(name)
rng=np.random.default_rng(int(os.getenv('STARS','78')))
base=np.zeros((H,W,3),np.uint8);base[:]=(15,5,3)
for x,y,v in zip(rng.integers(W,size=2200),rng.integers(H,size=2200),rng.integers(15,86,size=2200)):base[y,x]=(v,v*.78,v*.65)
C=np.array([360,650])
U=np.linspace(0,1,216)
def pt(z):return tuple(np.round(C+[z.real,z.imag]).astype(int))
hexes=['65ffe0','48c7ff','8976ff','d482ff','ff91b7','ffce8a']
hexes=hexes[PAL%6:]+hexes[:PAL%6]
colors=np.array([col(c) for c in hexes+hexes[:1]])
def draw(t):
 im=base.copy();z,count,active=state(t);i=ceil(count)
 R=171+104*sum(smooth((t-l)/.55)-smooth((t-l-d)/.46) for l,d,k,num in clears[:-1])
 R+=12*smooth((t-37)/2)
 r=R-11
 if i<N:
  h=min(N-i,85);idx=np.arange(h);rs=R+7.8*(idx+i-count)
  g,w,half=np.array(gates[i:i+h]).T
  angles=g+w*t
  ang=angles[:,None]+half[:,None]+(2*pi-2*half[:,None])*U
  ar=np.rint((C+rs[:,None,None]*np.stack([np.cos(ang),np.sin(ang)],2))*16).astype('int32')
  hue=(t*.28+idx*.027)%6;f=hue%1;ix=hue.astype(int)
  palette=((1-f[:,None])*colors[ix]+f[:,None]*colors[ix+1])*(.91*np.exp(-idx/42)+.095)[:,None]
  for q in range(h-1,0,-1):cv.polylines(im,[ar[q]],False,tuple(palette[q]),1,cv.LINE_AA,4)
  cv.polylines(im,[ar[0]],False,(244,254,255) if i<N-1 else (108,209,255),4,cv.LINE_AA,4)
  for point in ar[0,[0,-1]]:cv.circle(im,tuple(point),53,(217,255,255),-1,cv.LINE_AA,4)
 if t<3.55:
  text(im,'Can you name',148,46,'fffbf3','ExtraBold');text(im,'this tune?',205,49,'67ffdc','ExtraBold')
 if count>=N-1 and t<39.5:text(im,'Last ring',239,44,'ffcf74','ExtraBold')
 text(im,str(N-i),650,111 if i<N else 136,'fff8e9' if i<N else '79ffdc','ExtraBold')
 for T,ang in hits:
  u=(t-T)/.29
  if 0<=u<1:
   p=pt(rect(r,ang));cv.circle(im,p,int(9+44*u),tuple(col('68efff')*(1-u)),2,cv.LINE_AA)
 if active or t>39.49:
  rand=random.Random(round(t*60)//2 if active else 845)
  for m in range(65 if active else 140):
   x=rand.random();p=rect(r,phase(z))+rect((74 if active else 620*(t-39.48))*x,phase(z)+rand.uniform(-2.8,2.8))
   cv.line(im,pt(p),pt(p+rect(12*x,phase(p-rect(r,phase(z))))),tuple(col('9bffea')*(1-x*.88)),1,cv.LINE_AA)
 if not active:
  last=None
  for j in range(23,-1,-1):
   pos=pt(state(max(0,t-j/144))[0]*r)
   if last:cv.line(im,last,pos,tuple(col('71ffe1')*(1-j/24)),max(1,int(15*(1-j/24))),cv.LINE_AA)
   last=pos
 cv.circle(im,pt(z*r),10,(248,255,255),-1,cv.LINE_AA)
 sm=cv.resize(im,(180,320),interpolation=cv.INTER_AREA)
 glow=cv.addWeighted(cv.GaussianBlur(sm,(0,0),1.4),.41,cv.GaussianBlur(sm,(0,0),5),.32,-9)
 return cv.add(im,cv.resize(glow,(W,H)))
if __name__=='__main__':
 if 'preview' in sys.argv:
  cv.imwrite(name+'_preview.jpg',np.hstack([cv.resize(draw(t),(225,400),interpolation=cv.INTER_AREA) for t in [.8,4.2,13.3,36.3,38.4]]))
 else:
  sound();render(name,draw,D)
  os.remove(name+'.wav')
