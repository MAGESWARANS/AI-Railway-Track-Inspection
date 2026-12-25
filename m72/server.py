from core import *
from flask import Flask,request,jsonify,send_file,abort
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from collections import Counter
import csv,threading,re,traceback,hashlib
version=hashlib.sha256(Path(__file__).read_bytes()+(HOME/'stream72.py').read_bytes()+(HOME/'core.py').read_bytes()+(HOME/'mission.py').read_bytes()+(HOME/'origin.json').read_bytes()).hexdigest()
app=Flask(__name__)
app.json.ensure_ascii=False
lock=threading.Lock()
owner=None
generation=uuid.uuid4().hex
last_stop=0
snapshots={}
snapshot_lock=threading.Lock()
def snapshot(name):
 # Windows file replacement can briefly deny a reader. Never refresh the original timestamp.
 with snapshot_lock:
  for i in range(3):
   row=read(BUS/name)
   if isinstance(row,dict) and 'session' in row:
    snapshots[name]=row
    return row.copy()
   time.sleep(.002)
  return snapshots.get(name,{}).copy()
def export(p):
 m=read(p/'mission.json');rows=read(p/'records.json')
 if len(rows)!=m['confirmed']:raise ValueError('Event count mismatch')
 fields=list(rows[0]) if rows else 'mission fault_id label confidence latitude longitude source accuracy fix map side chainage date evidence'.split()
 g=m.get('metrics',{})
 r=m['route'] or {}
 meta=dict(status=m['status'],reason=m['reason'],point_A=json.dumps(r.get('A')),point_B=json.dumps(r.get('B')),
           planned_m=r.get('length'),direction=r.get('direction'),actual_start=json.dumps(m['start']),actual_end=json.dumps(m['end']),
           travelled_m=m['distance'],coverage_m=g.get('covered_m'),coverage_pct=g.get('coverage'),progress_pct=g.get('progress'),
           remaining_m=g.get('remaining'),elapsed_sim_s=m['elapsed'],elapsed_wall_s=g.get('wall_seconds'),history=json.dumps(m['history']))
 with (p/'report.csv').open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fields+list(meta));w.writeheader()
  for row in rows or [dict(mission=m['id'])]:w.writerow({**row,**meta})
 put(p/'report.json',dict(mission=m,records=rows))
 c=Canvas(str(p/'pending.pdf'),pagesize=A4)
 def txt(x,y,s,size=10,b=False):
  c.setFont('Helvetica-Bold' if b else 'Helvetica',size);c.drawString(x,y,str(s))
 def header(title):
  c.setFillColorRGB(.04,.15,.22);c.rect(0,732,596,110,fill=1,stroke=0)
  c.setFillColorRGB(.42,.94,.8);txt(34,804,'RAIL INSPECTION    /    PHASE II     +     '+p.name,10,True)
  c.setFillColorRGB(1,1,1);txt(34,761,title,22,True)
  c.setFillColorRGB(.05,.18,.24);txt(34,34,'Development only   /   Simulated GPS   /   Accuracy unavailable   /   Human review required',9)
 header(m['mode']+'   /   '+m['status'])
 route=m['route']
 count=Counter(r['label'] for r in rows)
 for i,line in enumerate([m['date']+'    to    '+m['finished'][:19],f"Start   {m['start']}",f"Point A   {route['A']}     Point B   {route['B']}" if route else 'Manual control   /   No planned destination',f"Final   {m['end']}",f"Planned   {route['length']:.3f} m    /    {route['direction']}" if route else 'Hold-to-run',f"Travelled   {m['distance']:.3f} m     /     {m['elapsed']:.2f} simulated seconds",f"Stop reason    {m['reason']}","Model A   /   384 px   /   calibrated ROI   /   two observations",f"Raw boxes   {m['raw']}     Spatial rejects   {m['rejected']}     Confirmations   {len(rows)}",'    '.join(k+' '+str(count[k]) for k in ['Cracks','Flakings','Shellings','Spallings','Squats']),'Provider   Webots GPS with local reference    /    Fix   Simulated',*( [f"Position   {g['progress']:.2f}%    /    Remaining   {g['remaining']:.3f} m    /    Displacement   {g['displacement']:+.3f} m",
 f"Verified stereo coverage   {g['covered_m']:.3f} m   ({g['coverage']:.2f}%)    /    Unique consecutive inference spans"] if route and g else []),
 *([f"Elapsed wall time   {g['wall_seconds']:.2f} s"] if g else []),'Controller history']):
  txt(34,697-i*25,line,10,i in (8,11))
 y=697-(i+1)*25
 for e in m['history']:
  if y<60:c.showPage();header('Controller history');y=696
  txt(34,y,f"{e['time'][:19]}    {e['state']}    {e['reason']}"[:98],9);y-=19
 c.showPage()
 for i,r in enumerate(rows):
  j=i%4
  if not j:header('Confirmed observations')
  y=588-161*j
  c.drawImage(str(p/r['evidence']),34,y,160,120)
  txt(208,y+105,r['fault_id'],9)
  txt(208,y+83,f"{r['label']}   {r['confidence']:.1%}   /   {r['side']}   {r['chainage']:.3f} m",13,True)
  txt(208,y+60,f"{r['latitude']:.9f}, {r['longitude']:.9f}")
  txt(208,y+39,r['date'][:19]);txt(208,y+13,'Open Google Maps   >',10,True)
  c.linkURL(r['map'],(208,y+9,340,y+28))
  if j==3 or i==len(rows)-1:c.showPage()
 c.save();(p/'pending.pdf').replace(p/'report.pdf')
def worker():
 while True:
  for f in RUNS.glob('*/mission.json'):
   p=f.parent
   if not (p/'report.pdf').exists() and not (p/'failure.txt').exists():
    try:export(p)
    except Exception:(p/'failure.txt').write_text(traceback.format_exc())
  time.sleep(.45)
@app.get('/')
def index():return send_file(HOME/'index.html',max_age=0)
@app.get('/ui/<asset>')
def ui(asset):
 if asset not in ('panel.js','panel.css'):abort(404)
 return send_file(HOME/asset,max_age=0)
@app.after_request
def utf8(res):
 if res.mimetype in ('text/html','text/javascript','application/javascript','text/css','application/json','text/csv'):
  res.headers['Content-Type']=res.mimetype+'; charset=utf-8'
  res.headers['Cache-Control']='no-store'
 return res
@app.get('/hardware')
def hardware():return send_file(HOME/'hardware.html')
from stream72 import get_pair
from flask import Response
import base64
@app.get('/stereo')
def pair():
 return jsonify(get_pair(snapshot('status.json'))),200,{'Cache-Control':'no-store'}
@app.get('/feed/<side>')
def img(side):
 if side not in ('left','right'):abort(404)
 item=get_pair(snapshot('status.json'))[side]
 if item['health']!='live':return jsonify(error=item['health']),503
 return Response(base64.b64decode(item['jpeg']),mimetype='image/jpeg',headers={'Cache-Control':'no-store'})
@app.get('/file/<mid>/<name>')
def file(mid,name):
 if not re.fullmatch('[a-z0-9-]+',mid) or not re.fullmatch(r'fault-\d+\.jpg|report\.(csv|pdf|json)|records.json|mission.json',name):abort(404)
 return send_file(RUNS/mid/name,as_attachment='download' in request.args,max_age=0)
@app.get('/state')
def state():
 s=snapshot('status.json')
 s['version']=version
 if s.get('session') and (HOME/'sim/experiments'/s['session']/'done').is_file():
  s['ended']=True
 hist=sorted([p.parent.name for p in RUNS.glob('*/mission.json')],key=lambda k:(RUNS/k/'mission.json').stat().st_mtime,reverse=True)
 s.update(online=not s.get('ended') and fresh(s.get('stamp'),time.monotonic(),1.2),history=hist,ready=[k for k in hist if (RUNS/k/'report.pdf').exists()],errors=[k for k in hist if (RUNS/k/'failure.txt').exists()],origin=geo.point(0),end=geo.point(100),heading=geo.heading,limitA=geo.point(.60),limitB=geo.point(99.40),error=read(BUS/'error.json',{}))
 h=snapshot('heartbeat.json')
 mine=bool(owner and request.headers.get('X-Console')==owner)
 current=fresh(h.get('sent'),time.monotonic(),1.2) and h.get('session')==s.get('session') and h.get('generation')==generation
 control=bool(s['online'] and mine and current and s.get('link') and s.get('lease')==generation)
 s.update(control=control,connection='Controller offline' if not s['online'] else 'Control connected' if control else 'Observer' if current and not mine else 'Reconnecting')
 return jsonify(s)
@app.post('/command')
def command():
 global owner,last_stop,generation
 if request.host!='127.0.0.1:5072' or request.headers.get('Origin','http://127.0.0.1:5072')!='http://127.0.0.1:5072' or not request.is_json:abort(403)
 d=request.json
 if type(d)!=dict:abort(400)
 op=d.get('op')
 client=d.get('client')
 with lock:
  s=snapshot('status.json');now=time.monotonic()
  if op=='plan':
   try:return jsonify(geo.plan(d.get('A'),d.get('B')))
   except ValueError as e:return jsonify(error=str(e)),400
  if op not in 'beat start pause resume forward reverse stop speed estop reset shutdown'.split():return jsonify(error='Invalid command'),400
  if op not in ('stop','estop') and (not isinstance(client,str) or not client):return jsonify(error='Missing operator ID'),400
  if op=='beat':
   if not fresh(d.get('issued'),time.time()+.02,.4) or not fresh(s.get('stamp'),now,1.2) or d.get('session')!=s.get('session'):return jsonify(error='Stale heartbeat'),409
   h=snapshot('heartbeat.json')
   age=now-h.get('sent',-100)
   same=h.get('session')==s.get('session')
   if same and owner!=client and (age<=1.2 or s.get('state') in ('Auto','Manual') or s.get('speed',1)>.002):
    return jsonify(error='Another console has control'),409
   if not same or owner!=client or age>1.2:generation=uuid.uuid4().hex
   owner=client
   with snapshot_lock:
    packet=dict(sent=now,session=s['session'],generation=generation)
    put(BUS/'heartbeat.json',packet)
    snapshots['heartbeat.json']=packet
   with (BUS/'beats.jsonl').open('a') as f:print(json.dumps([s['session'],now,round(age,4),generation[:8]]),file=f)
   return jsonify(ok=True)
  if op!='estop' and (not fresh(s.get('stamp'),now,1.2) or d.get('session')!=s.get('session')):return jsonify(error='Controller offline or restarted'),409
  if op not in ('stop','estop') and not fresh(d.get('issued'),time.time()+.02,.4):return jsonify(error='Command expired'),409
  if op not in ('stop','estop'):
   if owner!=client or not s.get('link') or s.get('lease')!=generation:return jsonify(error='No operator lease'),409
   previous=read(BUS/'command.json',{})
   if previous.get('session')==s.get('session') and previous.get('seq',0)>read(BUS/'ack.json',{}).get('seq',0) and fresh(previous.get('sent'),now,.45):return jsonify(error='Awaiting acknowledgement'),409
   if d['issued']<=last_stop:return jsonify(error='Command superseded by stop'),409
   if op in ('forward','reverse','start','resume') and d.get('epoch')!=s.get('epoch'):return jsonify(error='Stale control state'),409
  else:last_stop=time.time()
  seq=time.monotonic_ns()//1000
  if op=='estop':put(BUS/'emergency.json',dict(seq=seq))
  if op=='reset':
   if s.get('state')!='Latched':return jsonify(error='Wait for latch'),409
   d['latch']=s.get('latch')
  if op=='start':
   try:geo.plan(d.get('A'),d.get('B'))
   except ValueError as e:return jsonify(error=str(e)),400
  d.update(lease=generation,sent=now,seq=seq,session=s.get('session'))
  put(BUS/'command.json',d)
  return jsonify(seq=seq)
if __name__=='__main__':
 import logging
 logging.getLogger('werkzeug').setLevel(logging.ERROR)
 threading.Thread(target=worker,daemon=True).start()
 app.run(port=5072,threaded=True)
