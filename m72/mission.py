"""Measurement only. Controller decisions remain in Drive."""
import math

def valid_pose(pos, odo, speed, period):
    return (period == 16 and pos is not None and len(pos) == 3 and
            all(type(v) in (float,int) and math.isfinite(v) for v in (*pos,odo,speed))
            and abs(pos[1]) <= .035 and pos[2] >= .06)

class Mission:
    def __init__(self, route, odo, wall):
        self.route, self.previous, self.wall = route, odo, wall
        self.distance = 0.
        self.last = None
        self.spans = []

    def step(self, odo, automatic):
        self.distance += abs(odo-self.previous)
        self.previous = odo
        if not automatic:
            self.last = None

    def commit(self, t, x):
        # Successful stereo inference only. Never bridge missed frames or reversals.
        if not self.route:
            return
        a,b = self.route['start'], self.route['end']
        prev, self.last = self.last, (t,x)
        if not prev or abs(t-prev[0]-.128)>1e-6:
            return
        y = prev[1]
        if (x-y)*(b-a)<=0 or abs(x-y)>.030:
            return
        lo,hi = max(min(a,b),min(x,y)),min(max(a,b),max(x,y))
        if lo>=hi:
            return
        merged=[]
        for l,h in sorted(self.spans+[(lo,hi)]):
            if merged and l<=merged[-1][1]:
                merged[-1]=(merged[-1][0],max(h,merged[-1][1]))
            else:
                merged.append((l,h))
        self.spans=merged

    def metrics(self, x, state, speed, wall):
        m=dict(track_length=100.,position_m=x,travel=self.distance,wall_seconds=wall-self.wall,
               displacement=None,remaining=None,progress=None,covered_m=None,coverage=None,
               overshoot=None,eta_sim=None,status=state)
        if self.route:
            a,b,n = (self.route[k] for k in ('start','end','length'))
            along=(x-a)*(1 if b>a else -1)
            covered=min(n,sum(h-l for l,h in self.spans))
            eta=0 if state=='Complete' else (n-along)/speed if state=='Auto' and speed>0 and along<=n else None
            m.update(displacement=x-a,remaining=abs(b-x),overshoot=max(0,along-n),
                     progress=100*min(1,max(0,along/n)),covered_m=covered,
                     coverage=100*(covered/n),eta_sim=eta)
        return m

