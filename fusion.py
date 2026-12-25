from tracking import overlap
import math,json
class Fusion:
    """One association per object and frame. Classification is a vote, not a key."""
    def __init__(self,cfg,log=None):
        self.cfg=cfg
        self.tracks=[]
        self.count=0
        self.log=log
    def update(self,frame,items):
        self.tracks=[t for t in self.tracks if t['event'] or frame-t['last']<=self.cfg['lost']+1]
        for d in sorted(items,key=lambda d:-d['confidence']):
            threshold=self.cfg['confidence']
            if d['label']=='Squats': threshold=self.cfg.get('squat',threshold)
            if d['confidence']<threshold: continue
            def dist(t):
                return math.hypot(d['x']-t['x'],d['y']-t['y']) if d['side']==t['side'] else math.inf
            choices=[t for t in self.tracks if dist(t)<self.cfg.get('gate',.026)]
            if any(t['last']==frame and math.hypot(t['rawx']-d['x'],t['rawy']-d['y'])<.012 and overlap(t['box'],d['box'])>.18 for t in choices):
                if self.log: print(json.dumps(dict(frame=frame,action='overlapping box',item=d)),file=self.log)
                continue
            choices=[t for t in choices if t['last']!=frame]
            if choices:
                t=min(choices,key=lambda t:dist(t)-.004*overlap(t['box'],d['box']))
            else:
                t=dict(track=len(self.tracks)+frame*100,last=frame-1,x=d['x'],y=d['y'],side=d['side'],event=0,hits=0,votes={},peak={})
                self.tracks.append(t)
            if frame-t['last']>2 and not t['event']:
                t.update(hits=0,votes={},peak={})
            k=d['label']
            t['votes'][k]=t['votes'].get(k,0)+d['confidence']
            t['peak'][k]=max(t['peak'].get(k,0),d['confidence'])
            t['hits']+=1
            for key in ['x','y']: t[key]+=(d[key]-t[key])/t['hits']
            t.update(last=frame,box=d['box'],rawx=d['x'],rawy=d['y'])
            winner=max(t['votes'],key=t['votes'].get)
            action='already logged' if t['event'] else 'track'
            if not t['event'] and t['hits']>=self.cfg['confirm'] and winner==k:
                action='confirm'
                self.count+=1
                t['event']=self.count
                yield dict(d,id=self.count,x=t['x'],y=t['y'])
            if self.log:
                print(json.dumps(dict(t,frame=frame,action=action,label=k,confidence=d['confidence'])),file=self.log,flush=True)

