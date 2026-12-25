"""Local Webots mission controls. All times for operator leases use monotonic wall seconds."""
import math,time,json,os,uuid
from pathlib import Path
from math import sin,cos,radians,exp,sqrt,isfinite
HOME=Path(__file__).resolve().parent
BUS=HOME/'bus'
RUNS=HOME/'missions'
for p in (BUS,RUNS):p.mkdir(exist_ok=True)
def read(p,default=None):
 try:return json.loads(p.read_text(encoding='utf-8-sig'))
 except (OSError,ValueError):return default
def put(p,d):
 tmp=p.with_suffix('.'+uuid.uuid4().hex+'.tmp')
 tmp.write_text(json.dumps(d,allow_nan=False))
 for i in range(12):
  try:tmp.replace(p);return
  except PermissionError:time.sleep(.003)
 raise PermissionError(str(p))
def valid(lat,lon):
 return all(type(v) in (float,int) and isfinite(v) for v in (lat,lon)) and abs(lat)<=90 and abs(lon)<=180
def maps(lat,lon):
 if not valid(lat,lon):raise ValueError('Invalid coordinates')
 return f'https://www.google.com/maps?q={lat:.8f},{lon:.8f}'
class GNSS:
 def fix(self,lat,lon,timestamp,status,accuracy=None,now=None):
  now=time.time() if now is None else now
  if not valid(lat,lon) or type(timestamp) not in (float,int) or not isfinite(timestamp):raise ValueError('invalid GNSS sample')
  if not 0<=now-timestamp<=2:raise ValueError('stale GNSS sample')
  if status not in ('3D','RTK float','RTK fixed'):raise ValueError('fix unavailable')
  if accuracy is not None and (type(accuracy) not in (float,int) or not isfinite(accuracy) or accuracy<=0):raise ValueError('invalid accuracy')
  return dict(latitude=lat,longitude=lon,timestamp=timestamp,fix=status,source='GNSS receiver',accuracy=accuracy,map=maps(lat,lon))
class SimGPS:
 def __init__(self,origin=None):
  d=read(HOME/'origin.json') if origin is None else origin
  self.lat,self.lon=d['latitude'],d['longitude']
  if not valid(self.lat,self.lon) or abs(self.lat)>85 or not 0<=d['heading']<360:raise ValueError('Invalid corridor reference')
  self.heading=d['heading']
  a=radians(self.lat);b=radians(self.heading)
  self.c,self.s=cos(b),sin(b)
  f=1-.00669437999014*sin(a)**2
  self.N=radians(6335439.327/f**1.5);self.E=radians(6378137*cos(a)/sqrt(f))
 def point(self,x,y=0):
  lat=self.lat+(x*self.c+y*self.s)/self.N;lon=self.lon+(x*self.s-y*self.c)/self.E
  if not valid(lat,lon):raise ValueError('Unavailable position')
  return [round(lat,9),round(lon,9)]
 def fix(self,x,y=0):
  lat,lon=self.point(x,y)
  return dict(latitude=lat,longitude=lon,source='Simulated GPS',accuracy=None,fix='Simulated',map=maps(lat,lon))
 def project(self,p):
  if not isinstance(p,list) or len(p)!=2 or not valid(*p):raise ValueError('Invalid coordinates')
  n=(p[0]-self.lat)*self.N;e=(p[1]-self.lon)*self.E
  x=round(n*self.c+e*self.s,3)
  if abs(n*self.s-e*self.c)>.25 or not .60<=x<=99.40:raise ValueError('Outside corridor or end buffer')
  return x
 def plan(self,a,b):
  x,y=self.project(a),self.project(b)
  if x==y:raise ValueError('Identical endpoints')
  if round(abs(y-x),3)<.25:raise ValueError('Minimum route 0.25 m')
  return dict(A=self.point(x),B=self.point(y),start=x,end=y,direction='Forward' if y>x else 'Reverse',length=abs(y-x))
geo=SimGPS()
class Drive:
 def __init__(self):
  self.state='Idle';self.speed=.2;self.route=None;self.sign=0;self.until=0;self.reason='Ready';self.epoch=0
 def stop(self,why,state='Idle'):
  self.reason=why;self.state=state;self.sign=0;self.epoch+=1
 def command(self,d,x,now):
  op=d['op']
  if op=='estop':self.stop('Emergency stop','Latched');return
  if self.state=='Latched':
   if op!='reset':raise ValueError('Emergency stop latched')
   self.stop('Reset • start separately');return
  if op=='stop':self.stop('Operator stop');return
  if op=='speed':
   v=float(d['speed'])
   if not .03<=v<=.2:raise ValueError('Speed range 0.03–0.20')
   self.speed=v;return
  if op=='pause' and self.state=='Auto':self.stop('Operator pause','Paused');return
  if op=='resume' and self.state=='Paused':self.state='Auto';self.reason='Resumed';return
  if op=='start' and self.state=='Idle':
   p=geo.plan(d['A'],d['B'])
   if abs(p['start']-x)>.05:raise ValueError('Move to A within 5 cm or use current position')
   self.route=p;self.state='Auto';self.reason='Authorized';return
  if op in ('forward','reverse') and self.state in ('Idle','Manual'):
   sign=1 if op=='forward' else -1
   if self.sign and sign!=self.sign:raise ValueError('Stop before reversing')
   self.state='Manual';self.until=d['sent']+.45;self.sign=sign;self.reason='Hold to run';return
  raise ValueError('Invalid transition • stop before changing mode')
 def tick(self,x,front,rear,now,link):
  if self.state not in ('Auto','Manual'):return 0
  if not link:self.stop('Communication lost','Paused' if self.state=='Auto' else 'Idle');return 0
  if self.state=='Manual' and now>=self.until:self.stop('Dead-man expired');return 0
  sign=self.sign or (1 if self.route['end']>self.route['start'] else -1)
  clearance=front if sign>0 else rear
  if not isfinite(clearance) or clearance<.65:self.stop('Obstacle');return 0
  dist=(99.40-x if sign>0 else x-.60)
  if self.state=='Auto':dist=min(dist,sign*(self.route['end']-x))
  if dist<=.009:
   if self.state=='Auto' and abs(x-self.route['end'])<=.025:self.stop('Destination','Complete')
   else:self.stop('End buffer')
   return 0
  return sign*min(self.speed,max(.025,dist*3))
def fresh(sent,now,life):
 return type(sent) in (int,float) and 0<=now-sent<=life
def fault(ev,mid):
 return dict(mission=mid,fault_id=mid+'-'+str(ev['id']),label=ev['label'],confidence=ev['confidence'],**geo.fix(ev['x'],ev['y']),side=ev['side'],chainage=ev['x'],date=ev['date'],evidence=ev['evidence'])

