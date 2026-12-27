import time,threading,hashlib,httpx,random
from collections import defaultdict,deque
from urllib.parse import quote
BASE='https://d2fx6o52qv8n2b.cloudfront.net/v1/'
limits=defaultdict(deque)
guard=threading.Lock()
def digest(x): return hashlib.sha256(x.encode()).hexdigest()
def throttle(key, background=False):
    # Reserve eight of thirty slots for interactive calls.
    ceiling = 22 if background else 30
    q=limits[digest(key)]
    while True:
        with guard:
            now=time.monotonic()
            while q and q[0]<=now-60: q.popleft()
            if len(q)<ceiling:
                q.append(now)
                return
            delay=60+q[len(q)-ceiling]-now
        time.sleep(max(.01,delay))

class TMS:
    def __init__(self,key,awb=''):
        self.key=key
        self.awb=awb
        self.history=[]
    def request(self,path,payload=None,params=None):
        headers={'Authorization':'Bearer '+self.key}
        if payload is not None:
            headers['Idempotency-Key']=digest(self.key+'|'+path+'|'+self.event_id)
        for n in range(5):
            throttle(self.key, background=path=='ndr' and not self.awb)
            delay=2**n*.4+random.random()*.3
            try:
                r=httpx.request('POST' if payload is not None else 'GET',BASE+path,
                                headers=headers,json=payload,params=params,timeout=8)
                self.history.append(path.split('/')[-1] if payload!=None else 'lookup')
                self.history[-1]+=' · '+str(r.status_code)
                if r.is_success: return r.json() if r.content else {}
                if r.status_code==429: delay=max(delay,float(r.headers.get('Retry-After','3')))
                elif r.status_code<500 and r.status_code!=408: raise ValueError('TMS rejected request')
            except httpx.TransportError: self.history.append('Network failure')
            if n<4: time.sleep(delay)
        raise ValueError('TMS unavailable')
    def events(self):
        page=1
        while page:
            params=dict(status='open',page=page,per_page=50)
            if self.awb: params['awb']=self.awb
            data=self.request('ndr',params=params)
            rows=data if isinstance(data,list) else next((data[k] for k in ('items','events','ndrs','data','results') if k in data),[data] if 'awb' in data else [])
            for row in rows:
                if not self.awb or row['awb']==self.awb: yield row
            page=data.get('next_page') if isinstance(data,dict) else None
    def serves(self,code):
        return self.request('pincodes/'+code).get('serviceable') is True
    def write(self,a,p):
        endpoint={'reattempt':'reattempt','address_update':'address','prepaid':'payment-mode','rto':'rto','opt_out':'opt-out'}[a]
        if self.key: self.request('shipments/'+quote(self.awb,safe='')+'/'+endpoint,p)
        else: self.history.append('Simulated · '+endpoint)

class Demo(TMS):
    def serves(self,code): return code!='999999'
