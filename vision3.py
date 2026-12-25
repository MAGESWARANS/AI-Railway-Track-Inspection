"""Dual-camera inference shared by offline replay and live inspection."""
import time,cv2
from tracking import locate
def infer(model,imgs,cfg,pos,angles,draw=True):
    margin=int(cfg.get('margin',0)*imgs[0].shape[1])
    views=[im[:,margin:im.shape[1]-margin].copy() for im in imgs]
    start=time.perf_counter()
    results=model.predict(views,conf=.06 if cfg['cal'] else cfg['confidence'],iou=cfg['iou'],imgsz=cfg['imgsz'],verbose=False,end2end=False)
    latency=time.perf_counter()-start
    items=[]
    rendered={}
    for side,img,res in zip(('left','right'),imgs,results):
        if draw:
            canvas=img.copy()
            keep=res.boxes.conf>=cfg['confidence']
            if 'squat' in cfg:
                keep &= (res.boxes.cls!=4) | (res.boxes.conf>=cfg['squat'])
            canvas[:,margin:img.shape[1]-margin]=res[keep].plot(line_width=2)
            rendered[side]=cv2.imencode('.jpg',canvas)[1].tobytes()
        for *box,conf,k in res.boxes.data.cpu().tolist():
            box[0]+=margin
            box[2]+=margin
            x,y=locate(box,side,pos,angles,cfg['cal'])
            items.append(dict(label=res.names[int(k)],side=side,confidence=conf,x=x,y=y,box=box))
    return items,rendered,latency

