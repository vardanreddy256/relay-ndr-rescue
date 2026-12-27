import os,time,json,sqlite3,threading,secrets,statistics
from collections import defaultdict
from contextlib import asynccontextmanager,closing
from fastapi import FastAPI,HTTPException,Header
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from dotenv import load_dotenv
from agent import say,respond,idle,brands
from tms import TMS,Demo,digest
load_dotenv()
DB=os.getenv('DB','rescue.db')
KEY=os.getenv('TMS_API_KEY','')
TOKEN=os.getenv('OPS_TOKEN','')
locks=defaultdict(threading.RLock)
keys={}
with closing(sqlite3.connect(DB)) as c:
    c.execute('create table if not exists cases(id primary key, scope, body)')

def save(s):
    with closing(sqlite3.connect(DB)) as c:
        c.execute('insert or replace into cases values(?,?,?)',(s['id'],s['scope'],json.dumps(s,ensure_ascii=False)))
        c.commit()

def get(cid):
    with closing(sqlite3.connect(DB)) as c:
        row=c.execute('select body from cases where id=?',(cid,)).fetchone()
    if not row: raise HTTPException(404)
    return json.loads(row[0])

def cases(scope):
    with closing(sqlite3.connect(DB)) as c:
        return [json.loads(r[0]) for r in c.execute('select body from cases where scope=?',(scope,))]

def log(s,role,text):
    if text:
        s['events'].append(dict(role=role,text=text,at=time.time()))
        s['updated']=time.time()

def create(row,key='',scope='demo',nonce=''):
    cid=digest(scope+':'+key+':'+row['awb']+':'+str(row.get('ndr_id',''))+nonce)
    with locks[cid]:
        if key: keys[cid]=key
        try: return get(cid)
        except HTTPException: pass
        s=dict(id=cid,awb=row['awb'],brand=row.get('brand','Dellivery'),scope=scope,
               city=(row.get('address') or {}).get('city') or row.get('city',''),
               lang=(row.get('customer') or {}).get('preferred_language') or row.get('language') or 'en',
               reason=row['reason_code'],ndr=row.get('ndr_id',row['awb']),status='open',events=[],start=time.time())
        log(s,'system','NDR · '+s['reason'])
        prefix='👋 ' if brands.get(s['brand'],{}).get('tone')=='warm' else ''
        log(s,'agent',prefix+s['brand']+' · '+say(s,s['reason']))
        save(s)
        return s

def tick():
    interval=int(os.getenv('REMINDER_SECONDS',1800))
    for group in ('demo','ops','eval'):
        for row in cases(group):
            if row['status']!='open' or time.time()-row['updated']<interval: continue
            with locks[row['id']]:
                s=get(row['id'])
                if s['status']=='open' and time.time()-s['updated']>=interval:
                    msg=idle(s)
                    log(s,'agent' if msg else 'system',msg or 'Assigned to desk')
                    save(s)

def background(stop):
    while not stop.wait(5): tick()

def poll(stop):
    while not stop.is_set():
        try:
            for row in TMS(KEY).events():
                if stop.is_set(): return
                create(row,KEY,'ops')
        except Exception: print('Feed sync failed. Check sandbox status and configuration.')
        stop.wait(120)

@asynccontextmanager
async def lifespan(app):
    stop=threading.Event()
    for task in [background]+([poll] if KEY and TOKEN else []):
        threading.Thread(target=task,args=(stop,),daemon=True).start()
    yield
    stop.set()
app=FastAPI(lifespan=lifespan)
@app.get('/')
def home(): return FileResponse('index.html')
@app.get('/health')
def health(): return {'ok':True,'polling_configured':bool(KEY and TOKEN)}

def scope(token):
    if not token: return 'demo'
    if TOKEN and secrets.compare_digest(token,TOKEN): return 'ops'
    raise HTTPException(403)

@app.get('/cases')
def listing(x_ops:str=Header('')):
    group=scope(x_ops)
    rows=cases(group)
    if not rows and group=='demo':
        for i,(reason,lang,brand) in enumerate(zip(['CUSTOMER_NOT_REACHABLE','ADDRESS_ISSUE','COD_NOT_READY','CUSTOMER_REFUSED','FUTURE_DELIVERY_REQUESTED'],['en','hinglish','ta','hi','en'],['Wakefit','Plum','Bewakoof','Noise','boAt'])):
            rows.append(create(dict(awb='DEMO100'+str(i),reason_code=reason,language=lang,brand=brand,city='Bengaluru')))
    done=[s for s in rows if s['status']=='resolved']
    saved=sum(s['action']!='rto' for s in done)
    cost=float(os.getenv('PILOT_COST_INR','0'))
    return dict(rows=[{k:s[k] for k in ['id','awb','brand','status','reason','updated','lang']} for s in rows],
                metrics={'Contacted':len(rows),'Resolved':len(done),'Rescued %':round(saved*100/max(1,len(rows)),1),
                'Median min':round(statistics.median(s['updated']-s['start'] for s in done)/60,1) if done else '—',
                '₹ / rescue':round(cost/saved,2) if cost and saved else '—'})

@app.post('/demo')
def new():
    return create(dict(awb='DEMO'+secrets.token_hex(3),reason_code='CUSTOMER_NOT_REACHABLE',city='Bengaluru'),nonce=secrets.token_hex(8))

def check(cid,group):
    s=get(cid)
    if s['scope']!=group: raise HTTPException(403)
    return s
@app.get('/cases/{cid}')
def detail(cid:str,x_ops:str=Header('')): return check(cid,scope(x_ops))

class Message(BaseModel):
    text:str=Field(min_length=1,max_length=1500)

def send(cid,text,group):
    with locks[cid]:
        s=check(cid,group)
        if s['status']=='opt_out': return []
        key=keys.get(cid,KEY if group=='ops' else '')
        if group!='demo' and not key: raise HTTPException(503,'Restart conversation with key')
        t=(TMS if key else Demo)(key,s['awb'])
        t.event_id=str(s['ndr'])
        if s['status'] in ('closed','resolved') and not text.lower().strip().startswith(('stop','unsubscribe','opt out')): return []
        log(s,'customer',text)
        try:
            msg=respond(s,text,t)
        except Exception:
            if s['status']!='opt_out': s['status']='human'
            msg=None if s['status']=='opt_out' else say(s,'ops')
            t.history.append('Reconcile with TMS before further action')
        for line in t.history: log(s,'system',line)
        log(s,'agent',msg)
        save(s)
        return [{'text':msg}] if msg else []

@app.post('/cases/{cid}/{action}')
def operate(cid:str,action:str,m:Message,x_ops:str=Header('')):
    group=scope(x_ops)
    if action=='customer': return send(cid,m.text,group)
    with locks[cid]:
        s=check(cid,group)
        if s['status'] not in ['open','human']: raise HTTPException(409)
        if action=='take':
            s.update(status='human',pending=None)
            log(s,'system','Desk took over')
        elif action=='reply' and s['status']=='human':
            log(s,'desk',m.text)
        else: raise HTTPException(409)
        save(s)
        return s

class Start(BaseModel):
    awb:str=Field(pattern='^[a-zA-Z0-9_-]{1,100}$')
    tms_api_key:str=Field(min_length=1,max_length=512)

def enabled():
    if os.getenv('ENABLE_EVAL')!='1': raise HTTPException(404)

@app.post('/api/eval/conversations')
def start(m:Start):
    enabled()
    try: row=next(TMS(m.tms_api_key,m.awb).events(),None)
    except Exception: raise HTTPException(502,'Sandbox read failed')
    if not row: raise HTTPException(404,'Open NDR missing')
    s=create(row,m.tms_api_key,'eval')
    return dict(conversation_id=s['id'],messages=[] if s['status']=='opt_out' else [{'text':s['events'][1]['text']}])

@app.post('/api/eval/conversations/{id}/messages')
def message(id:str,m:Message):
    enabled()
    return dict(messages=send(id,m.text,'eval'))
