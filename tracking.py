import math

def locate(box,side,gps,angles,cal=None):
    a,b,c,d=box
    roll,pitch,yaw=angles
    cr,sr,cp,sp,cy,sy=math.cos(roll),math.sin(roll),math.cos(pitch),math.sin(pitch),math.cos(yaw),math.sin(yaw)
    def rotate(x,y,z):
        y,z=cr*y-sr*z,sr*y+cr*z
        x,z=cp*x+sp*z,cp*z-sp*x
        return cy*x-sy*y,sy*x+cy*y,z
    if cal:
        offset=rotate(0,cal['rail']*(1 if side=='left' else -1),cal['offset'])
        x,y,z=[p+q for p,q in zip(gps,offset)]
        scale=2*math.tan(cal['fov']/2)/cal['width']
        u,v,w=rotate((cal['height']-b-d)*scale/2,(cal['width']-a-c)*scale/2,-1)
        return x-z*u/w,y-z*v/w
    offset=rotate(0,.873 if side=='left' else -.873,.10)
    x,y,z=[p+q for p,q in zip(gps,offset)]
    scale=math.tan(.51)/192
    u,v,w=rotate((192-(b+d)/2)*scale,(192-(a+c)/2)*scale,-1)
    return x-z*u/w,y-z*v/w

def overlap(a,b):
    area=lambda x:max(0,x[2]-x[0])*max(0,x[3]-x[1])
    common=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])])
    return common/max(1,area(a)+area(b)-common)

class Tracker:
    def __init__(self,cfg):
        self.cfg=cfg
        self.active=[]
        self.logged=[]
    def update(self,frame,items):
        self.active=[t for t in self.active if frame-t['last']<=self.cfg['lost']+1]
        for item in sorted(items,key=lambda d:-d['confidence']):
            def dist(t):
                if (t['side'],t['label'])!=(item['side'],item['label']): return math.inf
                return math.hypot(item['x']-t['x'],item['y']-t['y'])
            if any(dist(t)<self.cfg['distance'] for t in self.logged): continue
            choices=[t for t in self.active if t['last']!=frame and dist(t)<self.cfg['distance']]
            if choices:
                t=min(choices,key=lambda t:dist(t)-.015*overlap(t['box'],item['box']))
                t['hits']=t['hits']+1 if frame-t['last']==1 else 1
                for k in ('x','y'): item[k]=.65*t[k]+.35*item[k]
            else:
                if any(t['last']==frame and dist(t)<self.cfg['distance'] and overlap(t['box'],item['box'])>=self.cfg['match_iou'] for t in self.active): continue
                t={'hits':1}
                self.active.append(t)
            t.update(item,last=frame)
            if t['hits']>=self.cfg['confirm']:
                self.logged.append(t.copy())
                self.active.remove(t)
                yield dict(item,id=len(self.logged))

