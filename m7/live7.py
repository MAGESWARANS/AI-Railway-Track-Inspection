"""Live only. No evaluation inputs."""
import os,json,csv,datetime,time,hashlib,cv2,numpy as np
from vision3 import infer
from roi65 import calroi,validate
SIDES=('left','right')
def verify(root,cfg,scene,speed):
    m=json.loads((root/'approved.json').read_text())
    if m[scene]!=dict(cfg,scene=scene,speed=speed):raise ValueError('Calibration or detection configuration mismatch')
    if os.environ.get('RAIL_ROI','1') not in ('0','1'):raise ValueError('Invalid ROI switch')
    for k,h in m['hashes'].items():
        p=(root if k.startswith(('assets/','protos/','worlds/')) else root.parents[1])/k
        if not p.is_file():raise FileNotFoundError(k)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('Protected input mismatch '+k)
def setup(root,cfg):
    from ultralytics import YOLO
    model=YOLO(root.parents[1]/'models'/cfg['model'])
    model.predict([np.zeros((480,640,3),np.uint8) for _ in SIDES],conf=.06,iou=cfg['iou'],imgsz=cfg['imgsz'],end2end=False,verbose=False,device=0)
    if not next(model.model.parameters()).is_cuda:raise RuntimeError('Expected CUDA')
    return model
def acquire(cams):
    result=[]
    for c in cams:
        b=c.getImage()
        if not b or len(b)!=480*640*4:raise RuntimeError('Missing or truncated camera frame '+c.getName())
        result.append(np.frombuffer(b,np.uint8).reshape(480,640,4)[:,:,:3].copy())
    return result
def write(p,b):
    tmp=p.with_suffix('.part')
    tmp.write_bytes(b)
    for i in range(10):
        try:return tmp.replace(p)
        except PermissionError:time.sleep(.005)
    raise PermissionError(str(p))
def stamp():return datetime.datetime.now().astimezone().isoformat()
class Survey:
    def __init__(self,out,tracker,cams,cfg):
        import psutil,pynvml as nv,sys,torch
        nv.nvmlInit()
        self.gpu=nv.nvmlDeviceGetHandleByIndex(0)
        self.nv=nv
        self.cpu=psutil.cpu_percent
        self.cpu()
        for name,c in zip(SIDES,cams,strict=True):
            if c.getName()!=name or (c.getWidth(),c.getHeight())!=(640,480) or abs(c.getFov()-cfg['cal']['fov'])>1e-6:raise ValueError('Camera calibration mismatch '+name)
        self.out,self.tracker,self.cfg=out,tracker,cfg
        self.roi=calroi(cfg['cal'])
        self.enabled=os.getenv('RAIL_ROI','1')=='1'
        self.log=(out/'frames.jsonl').open('x')
        self.csv=(out/'faults.csv').open('x',newline='')
        self.writer=csv.DictWriter(self.csv,'id label confidence x y z distance side date sim_time evidence run rover_x frame'.split())
        self.writer.writeheader()
        self.csv.flush()
        self.events=[]
        self.total=self.rejected=self.passing_reject=self.passing=0
        self.started=stamp()
        write(out/'faults.json',b'[]')
        write(out/'runtime.json',json.dumps(dict(start=self.started,python=sys.executable,torch=torch.__version__,gpu=nv.nvmlDeviceGetName(self.gpu),roi=self.enabled,head=self.roi)).encode())
    def process(self,model,imgs,frame,pos,angles,t):
        q,_,latency=infer(model,imgs,self.cfg,pos,angles,False)
        flags=[validate(self.roi,a['box']) if self.enabled else dict(keep=True,reason='disabled') for a in q]
        self.total+=len(q)
        chosen=[]
        for a,b in zip(q,flags):
            b['passing']=a['confidence']>=self.cfg['squat' if a['label']=='Squats' else 'confidence']
            self.rejected+=int(not b['keep'])
            self.passing_reject+=int(not b['keep'] and b['passing'])
            self.passing+=int(b['passing'])
            if b['keep'] and a['confidence']>=self.cfg['confidence']:chosen.append(a.copy())
        events=list(self.tracker.update(frame,chosen))
        self.row=dict(frame=frame,pos=pos,angles=angles,t=t,items=q,flags=flags,ms=1000*latency,events=events,sha256=[hashlib.sha256(im).hexdigest() for im in imgs])
        for side,im in zip(SIDES,imgs):
            for a,b in zip(q,flags):
                if a['side']!=side or not b['passing']:continue
                x,y,u,v=map(round,a['box'])
                color=(55,225,90) if b['keep'] else (60,55,255)
                label=('Candidate ' if b['keep'] else 'Rejected ')+a['label']+f" {a['confidence']:.0%}"
                cv2.rectangle(im,(x,y),(u,v),color,2)
                cv2.putText(im,label,(min(x,362),max(y-6,20)),0,.57,color,2)
            jpg=cv2.imencode('.jpg',im)[1].tobytes()
            if frame%4==1 or events:write(self.out/(side+'.jpg'),jpg)
            if frame<=260 or events or any(not b['keep'] and b['passing'] for b in flags):write(self.out/f'{frame}-{side}.jpg',jpg)
            for a in events:
                if a['side']!=side:continue
                ev=a.copy()
                x,y,u,v=map(round,ev.pop('box'))
                evidence=f"fault-{a['id']}.jpg"
                marked=im.copy()
                cv2.rectangle(marked,(x,y),(u,v),(0,219,255),3)
                cv2.putText(marked,f"#{a['id']} confirmed {a['label']}",(10,466),0,.69,(0,219,255),2)
                write(self.out/evidence,cv2.imencode('.jpg',marked)[1].tobytes())
                ev.update(z=0,distance=a['x'],date=stamp(),sim_time=t,evidence=evidence,run=self.out.name,rover_x=pos[0],frame=frame)
                self.writer.writerow(ev)
                self.csv.flush()
                self.events.append(ev)
                write(self.out/'faults.json',json.dumps(self.events).encode())
        return latency
    def commit(self,s,before,frame):
        n,g=self.nv,self.gpu
        if frame%10==1:self.sample=dict(cpu=self.cpu(),gpu=n.nvmlDeviceGetUtilizationRates(g).gpu,temp=n.nvmlDeviceGetTemperature(g,0),vram=n.nvmlDeviceGetMemoryInfo(g).used/2**20)
        s.update(start=self.started,wall=s['time']/s['rtf'],roi=self.enabled,bounds=self.roi[:2],raw=self.total,rejected=self.rejected,passing=self.passing,rejected_passing=self.passing_reject,confirmed=len(self.events),frame=frame,**self.sample)
        write(self.out/'status.json',json.dumps(s).encode())
        self.row.update(process_ms=1000*(time.perf_counter()-before),clearance=s['range'],speed=s['speed'],**self.sample)
        print(json.dumps(self.row),file=self.log,flush=True)
    def close(self):
        self.log.close()
        self.csv.close()
        self.tracker.log.close()
