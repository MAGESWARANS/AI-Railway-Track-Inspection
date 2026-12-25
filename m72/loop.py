import pynvml as nv
from mission import Mission,valid_pose
metrics={}
from stream72 import capture,publish as preview,publish_status
rear=device('rear')
d=Drive()
session=out.name
def latched():return kill.exists() and read(kill,{})!=read(BUS/'reset.json',None)
kill=BUS/'emergency.json'
if latched():d.stop('Emergency stop','Latched')
live=None;mid=None;frame=0;tick=0;last=0;odom=0;target=0
ack={};history=[];serial=0;since=time.monotonic();shutdown=False
telemetry=(out/'motion.jsonl').open('x')
lease=None;beat=-100;last_state=None;waiting=False
def event(msg):
 row=dict(time=stamp(),sim=t,state=d.state,reason=msg,beatAge=time.monotonic()-beat,position=geo.point(x),speed=gps.getSpeed())
 history.append(row)
 with (out/'events.jsonl').open('a') as f:print(json.dumps(row),file=f)
def finish():
 global live,metrics
 if d.state=='Complete' and abs(route['end']-x)>.025:
  d.stop('Outside destination tolerance');event(d.reason)
 live.close()
 status=d.state if d.state!='Idle' else 'Stopped'
 metrics=measures.metrics(x,status,d.speed,time.monotonic())
 data=dict(id=mid,mode=mode,route=route,start=startfix,destination=route['B'] if route else None,end=geo.point(x),date=live.started,finished=stamp(),status=d.state if d.state!='Idle' else 'Stopped',reason=d.reason,metrics=metrics,intervals=measures.spans,distance=measures.distance,elapsed=t-t0,history=history[begin:],frames=frame,raw=live.total,rejected=live.rejected,confirmed=len(live.events))
 put(folder/'mission.json',data)
 live=None
nv.nvmlInit()
gpu=nv.nvmlDeviceGetHandleByIndex(0)
latency=0;ms=0;diagnostics={};lastdata={}
try:
 while r.step(16)!=-1:
  tick+=1;t=r.getTime();now=time.monotonic()
  pos=gps.getValues();odo=sum(e.getValue() for e in enc)*.025
  ok=valid_pose(pos,odo,gps.getSpeed(),gps.getSamplingPeriod())
  if not ok:
   for m in motors:m.setVelocity(0)
   raise RuntimeError('Invalid GPS, odometry or unstable pose')
  x=pos[0]
  if live:measures.step(odo,d.state=='Auto')
  h=read(BUS/'heartbeat.json',{})
  if h.get('session')==session and h.get('sent',-1)>beat:
   if d.state in ('Auto','Manual') and (h['sent']-beat>1.2 or h['generation']!=lease):
    d.tick(x,3,3,time.monotonic(),False)
   beat=h['sent'];lease=h['generation']
  now=time.monotonic()
  link=fresh(beat,now,1.2)
  latch=read(kill,{})
  if latched() and d.state!='Latched':d.stop('Emergency stop','Latched')
  cmd=read(BUS/'command.json',{})
  if cmd.get('session')==session and cmd.get('seq',0)>serial:
   now=time.monotonic();serial=cmd['seq'];op=cmd['op'];msg='Accepted'
   try:
    if op not in ('estop','stop') and (not link or cmd.get('lease')!=lease):raise ValueError('Stale operator lease')
    if op not in ('estop','stop') and not fresh(cmd.get('sent'),now,.4):raise ValueError('Expired command')
    if op=='resume' and (gps.getSpeed()>.002 or cmd.get('epoch')!=d.epoch):raise ValueError('Wait for stationary rover')
    if op=='shutdown':
     if live or gps.getSpeed()>.003:raise ValueError('Stop first')
     shutdown=True
    else:
     if op=='reset':
      if d.state!='Latched' or gps.getSpeed()>.003 or cmd.get('latch')!=latch.get('seq'):raise ValueError('Wait for stationary latch')
      put(BUS/'reset.json',dict(seq=latch['seq']))
     if op in ('start','forward','reverse','resume') and (not link or waiting or (d.state=='Idle' and gps.getSpeed()>.003)):raise ValueError('Wait for stationary connected rover')
     if op in ('forward','reverse') and cmd.get('epoch')!=d.epoch:raise ValueError('Release and press again')
     d.command(cmd,x,now)
     
   except (ValueError,TypeError,KeyError) as err:msg=str(err)
   ack=dict(seq=serial,op=op,result=msg,ms=round(1000*(now-cmd['sent']),2))
   put(BUS/'ack.json',ack)
   if op not in ('forward','reverse') or msg!='Accepted':event(op+' '+msg)
  if d.state=='Complete' and not live:d.state='Idle'
  if latched() and d.state!='Latched':d.stop('Emergency stop','Latched')
  desired=d.tick(x,front.getValue(),rear.getValue(),now,link)
  if desired and live is None:
   mode=d.state;route=d.route if mode=='Auto' else None
   mid=session+'-'+str(tick);folder=RUNS/mid;folder.mkdir()
   startfix=geo.point(x);t0=t;measures=Mission(route,odo,now);frame=0;begin=max(0,len(history)-1) if mode=="Auto" else len(history);lastdata={}
   live=Survey(folder,Fusion(cfg,(folder/'tracks.jsonl').open('w')),cams,cfg)
   awaiting_phase=mode=='Auto'
   put(folder/'records.json',[])
   put(folder/'settings.json',cfg)
  if d.state!=last_state:
   event(d.reason);last_state=d.state
  if live and d.state!="Auto":measures.last=None
  # Cameras are enabled at world initialization. Start ramp one step after
  # a stereo tick, as at autonomous startup. Never block Drive or commands.
  if live and awaiting_phase and desired:
   if tick%8==1:
    awaiting_phase=False
    event('Automatic ramp started')
   else:
    desired=0.
  target=math.copysign(min(abs(desired),abs(target)+.0192),desired) if desired else 0.
  for m in motors:m.setVelocity(target*10)
  waiting=live is not None and d.state not in ('Auto','Manual','Paused')
  if waiting and gps.getSpeed()<.002:
   finish();waiting=False
  if shutdown:
   final=read(BUS/'status.json',{})
   final.update(ack=ack,shutdown=True,target=0,stamp=now)
   put(BUS/'status.json',final)
   break
  if desired or waiting or tick%8==0 or last!=serial:
   print(json.dumps([t,now,x,odo,gps.getSpeed(),target,d.state,serial,front.getValue(),rear.getValue()]),file=telemetry,flush=True)
  if tick%8==0:
   before=time.monotonic()
   imgs=capture(cams,session,tick//8,t)
   if live and not awaiting_phase and d.state in ('Manual','Auto'):
    frame+=1;old=len(live.events)
    latency=live.process(model,imgs,frame,pos,imu.getRollPitchYaw(),t)
    diagnostics=dict(speed=gps.getSpeed(),range=front.getValue(),time=t,rtf=t/max(.001,now-since))
    live.commit(diagnostics,before,frame)
    if d.state=='Auto':measures.commit(t,x)
    if len(live.events)>old:put(folder/'records.json',[fault(e,mid) for e in live.events])
    lastdata=dict(raw=live.total,rejected=live.rejected,confirmed=len(live.events),bounds=live.roi[:2])
    preview(session,tick//8,t,imgs,'processed')
   else:
    preview(session,tick//8,t,imgs,'idle')
    time.sleep(.055)
   ms=1000*(time.monotonic()-before)
  if tick%4==0 or serial!=last:
   last=serial
   if live:metrics=measures.metrics(x,d.state,d.speed,time.monotonic())
   data=dict(target=target,lease=lease,beatAge=now-beat,latch=latch.get('seq'),session=session,stamp=time.monotonic(),state=d.state,epoch=d.epoch,reason=d.reason,ack=ack,link=link,fix=geo.fix(x,pos[1]),position=geo.point(x,pos[1]),mission=mid,active=bool(live),route=route if mid else None,track_position=x,metrics=metrics,travel=metrics.get('travel'),remaining=metrics.get('remaining'),speed=gps.getSpeed(),limit=d.speed,fps=2/latency if latency and live and d.state!='Paused' else 0,ms=ms,gpu=nv.nvmlDeviceGetName(gpu),temp=nv.nvmlDeviceGetTemperature(gpu,0),model=cfg['model'],roi=True,log=history[-10:],**lastdata)
   publish_status(data)
except Exception as err:
 for m in motors:m.setVelocity(0)
 (out/'done').write_text('Failed')
 put(BUS/'error.json',dict(session=session,error=str(err)))
 raise
finally:
 for m in motors:m.setVelocity(0)
 telemetry.close()
if shutdown:(out/'done').write_text('Stopped')

