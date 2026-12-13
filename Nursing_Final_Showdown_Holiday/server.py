import os,json,secrets,threading
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
bank=json.loads(Path(__file__).with_name('questions.json').read_text()); rooms={}; lock=threading.RLock()
class H(BaseHTTPRequestHandler):
 def send(self,obj,status=200):
  b=json.dumps(obj).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path=='/':
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(Path(__file__).with_name('index.html').read_bytes());return
  self.send({},404)
 def do_POST(self):
  try:
   d=json.loads(self.rfile.read(int(self.headers['Content-Length']))); action=self.path[1:]
   with lock:
    if action=='create':
     code=secrets.token_hex(3).upper(); token=secrets.token_hex(16); mode=d['mode'];rooms[code]={'host':token,'qs':bank['3']+bank['4'] if mode=='mixed' else bank[mode],'i':0,'phase':'lobby','players':{},'answers':{}};self.send({'code':code,'token':token});return
    r=rooms[d['code']];t=d.get('token');host=t==r['host'];p=r['players'];
    if action=='join':
     if r['phase']!='lobby':raise ValueError('Game already started')
     t=secrets.token_hex(16);p[t]={'name':str(d['name'])[:40],'score':0};self.send({'token':t});return
    if not host and t not in p:raise ValueError('Invalid session')
    q=r['qs'][r['i']];phase=r['phase']
    if action=='answer' and not host and phase=='question' and t not in r['answers'] and d['i']==r['i']:
     correct=all(sorted(v)==sorted(g['answer']) for v,g in zip(d['answers'],q['groups'])) and len(d['answers'])==len(q['groups']);r['answers'][t]=correct;p[t]['score']+=int(correct)*100
    if action=='advance' and host:
     if phase=='lobby':r['phase']='question'
     elif phase=='question':r['phase']='reveal'
     elif phase=='reveal':
      if r['i']+1==len(r['qs']):r['phase']='done'
      else:r['i']+=1;r['answers']={};r['phase']='question'
    q=r['qs'][r['i']]; reveal=r['phase'] in ('reveal','done'); public={**q,'groups':[{k:v for k,v in g.items() if reveal or k!='answer'} for g in q['groups']]};
    if not reveal:public.pop('rationale',None)
    self.send({'phase':r['phase'],'i':r['i'],'total':len(r['qs']),'q':public if r['phase']!='lobby' else None,'players':sorted(p.values(),key=lambda x:-x['score']),'count':len(r['answers']),'submitted':t in r['answers'],'correct':r['answers'].get(t) if reveal else None})
  except Exception as e:self.send({'error':str(e)},400)
ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),H).serve_forever()
