"""A single replaceable stereo preview. Inference never consumes preview images."""
import base64,time,sys
from core import BUS,put,read
SIDES=('left','right')
def publish_status(data):
 # One extra attempt only after a stationary idle sample. Never extend
 # freshness, swallow persistent errors, or retry a moving or active state.
 try:put(BUS/'status.json',data)
 except PermissionError:
  if data['state']!='Idle' or data['active'] or data['target']!=0 or not abs(data['speed'])<.002:raise
  print('Idle status retry',data['session'],data['stamp'],file=sys.stderr,flush=True)
  put(BUS/'status.json',data)
def read_pair(session=None):
 # Each slot is atomically replaced. A prior fallback can outlive a process.
 latest=None
 for path in (BUS/'pair.json',BUS/'pair-fallback.json'):
  packet=read(path)
  if packet and (session is None or packet.get("session")==session) and (not latest or packet['stamp']>latest['stamp']):latest=packet
 return latest
def publish(session,seq,t,imgs,inference):
 try:_publish(session,seq,t,imgs,inference)
 except Exception as e:
  try:print('Preview publication failed',session,seq,t,type(e).__name__,str(e),file=sys.stderr,flush=True)
  except OSError:pass
def _publish(session,seq,t,imgs,inference):
 import cv2
 packet=dict(session=session,seq=seq,sim=t,stamp=time.monotonic(),inference=inference)
 for side,img in zip(SIDES,imgs):
  try:
   if img is None:raise ValueError('missing camera input')
   if img.shape!=(480,640,3):raise ValueError('invalid camera size')
   ok,data=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,84])
   if not ok:raise ValueError('JPEG failed')
   packet[side]=dict(jpeg=base64.b64encode(data).decode(),health='live')
  except Exception as e:packet[side]=dict(health=str(e))
 try:put(BUS/'pair.json',packet)
 except PermissionError:
  put(BUS/'pair-fallback.json',packet)
  try:print('Preview fallback',session,seq,t,file=sys.stderr,flush=True)
  except OSError:pass
def capture(cams,session,seq,t):
 import numpy as np
 images=[]
 for cam in cams:
  buf=cam.getImage()
  images.append(np.frombuffer(buf,np.uint8).reshape(480,640,4)[:,:,:3].copy() if buf and len(buf)==1228800 else None)
 if any(x is None for x in images):
  publish(session,seq,t,images,'blocked: missing input')
  raise RuntimeError('Missing camera input: '+','.join(k for k,x in zip(SIDES,images) if x is None))
 return images
def get_pair(state):
 for _ in range(3):
  packet=read_pair(state.get('session'))
  if packet:break
  time.sleep(.003)
 if not packet or packet.get('session')!=state.get('session'):
  return dict(left=dict(health='missing'),right=dict(health='missing'),inference='unavailable')
 age=time.monotonic()-packet['stamp']
 packet['age']=age
 for side in SIDES:
  item=packet.get(side,{})
  if item.get('health')=='live':
   if not 0<=age<1.2:packet[side]=dict(health='stale')
   elif not item.get('jpeg'):packet[side]=dict(health='missing')
  elif not item:packet[side]=dict(health='missing')
 return packet
