"""Experimental camera-local spatial checks. No placements or labels."""
import numpy as np,cv2,math
from typing import NamedTuple
class ROI(NamedTuple):
 left:float
 right:float
 bottom_left:float
 bottom_right:float
 confidence:float
 state:str
 def limits(self,y):
  t=y/480
  return self.left*(1-t)+self.bottom_left*t,self.right*(1-t)+self.bottom_right*t
 def polygon(self,pad=0.):
  a,b,c,d=self[:4];u=(b-a)*pad;v=(d-c)*pad
  return np.float32([[a-u,0],[b+u,0],[d+v,480],[c-v,480]])
def calroi(cal):
 f=cal['width']*.5/math.tan(cal['fov']*.5)
 w=.036*f/(.10+cal['offset'])
 return ROI(320-w,320+w,320-w,320+w,1.,'ok')
def rotation(ang):
 r,p,y=ang
 cr,cp,cy=np.cos(ang);sr,sp,sy=np.sin(ang)
 return np.array([[cy*cp,cy*sp*sr-sy*cr,cy*sp*cr+sy*sr],[sy*cp,sy*sp*sr+cy*cr,sy*sp*cr-cy*sr],[-sp,cp*sr,cp*cr]])
def worldroi(cal,pose,side,profile):
 R=rotation(pose['angles']);x,y,z=pose['pos']
 rail=cal['rail']*(1 if side=='left' else -1)
 f=320/math.tan(cal['fov']/2)
 p=np.column_stack((np.zeros(len(profile)),profile[:,0]+rail-y,profile[:,1]-z))@R-[0,rail,cal['offset']]
 # Longitudinal rail generators in camera coordinates. Intersect with row rays.
 result=[]
 for row in [0,480]:
  q=(row-240)/f
  u=(p[:,2]*q-p[:,0])/(R[0,0]-q*R[0,2])
  depth=p[:,2]+u*R[0,2]
  if not np.all(depth<0):return ROI(0,640,0,640,0.,'pose')
  col=320+f*(p[:,1]+u*R[0,1])/depth
  result.extend([float(col.min()),float(col.max())])
 return ROI(*result,1.,'ok')
Y=np.arange(10,480,20)
def visual(im,consensus=False):
 strip=cv2.cvtColor(im[10::20],cv2.COLOR_BGR2GRAY)
 grad=cv2.absdiff(strip[:,2:],strip[:,:-2])
 vals=[];confidence=1.
 for a,b in [(159,309),(329,479)]:
  window=grad[:,a:b]
  if consensus:
   j=int(np.median(window,axis=0).argmax());l=max(0,j-5);window=window[:,l:j+6];a+=l
  x=window.argmax(1)+a+1.5
  good=window.max(1)>=10
  if good.sum()<2:return ROI(0,640,0,640,0.,'low contrast')
  mask=good & (np.abs(x-np.median(x[good]))<=14)
  for _ in range(2):
   if mask.sum()<2:return ROI(0,640,0,640,0.,'no line')
   y=Y[mask];u=x[mask];m=y.mean();n=u.mean()
   slope=float(np.dot(y-m,u-n)/np.dot(y-m,y-m));top=float(n-slope*m)
   mask=good & (abs(x-top-slope*Y)<=5)
  confidence=min(confidence,float(mask.mean()))
  vals.append((top,top+480*slope))
 (a,c),(b,d)=vals
 reason='weak support' if confidence<.6 else 'width' if not (110<=b-a<=205 and 110<=d-c<=205) else 'slope' if max(abs(c-a),abs(d-b))>55 else 'ok'
 return ROI(a,b,c,d,confidence,reason)
def hybrid(im,cal,consensus=False):
 r=visual(im,consensus);p=calroi(cal)
 if r.state!='ok':return r
 if max(abs(x-y) for x,y in zip(p[:4],r[:4]))>24:return r._replace(state='disagreement')
 return ROI(*[(2*x+y)/3 for x,y in zip(r[:4],p[:4])],r.confidence,'ok')
def validate(r,box):
 x,y,u,v=box
 x=max(x,0);y=max(y,0);u=min(u,640);v=min(v,480)
 if x>=u or y>=v:raise ValueError('invalid visible box')
 a,b=r.limits((y+v)/2);cx=(x+u)/2
 edge=x<=1 or y<=1 or u>=639 or v>=479
 margin=(b-a)*(.15 if edge else .10)
 poly=np.float32([[x,y],[u,y],[u,v],[x,v]])
 area=cv2.intersectConvexConvex(r.polygon(),poly)[0] if r.state=='ok' else 0
 fraction=min(1.,max(0.,area/((u-x)*(v-y))))
 center=a<=cx<=b
 why='fallback' if r.state!='ok' else 'center' if center else 'margin' if a-margin<=cx<=b+margin else 'overlap' if fraction>=.20 else 'outside and overlap <20%'
 return dict(keep=not why.startswith('outside'),reason=why,overlap=fraction,center=center,edge=edge,pad=margin)

