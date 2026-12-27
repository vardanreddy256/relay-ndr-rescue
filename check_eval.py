"""Run explicitly against a new isolated sandbox. No production or desk credentials used."""
from datetime import timedelta
from time import monotonic
import secrets
import httpx
from agent import today
from tms import TMS, BASE

def require(ok, reason):
    if not ok:
        raise SystemExit('CHECK FAILED — '+reason)

def run():
    root='http://127.0.0.1:8082/api/eval/conversations'
    client=httpx.Client(timeout=150,trust_env=False)
    require(client.get('http://127.0.0.1:8082/health').is_success,'start the local server first')
    r=httpx.post(BASE+'sandbox/tenants',json={'name':'Relay-check-'+secrets.token_hex(5)},timeout=30)
    require(r.is_success,'tenant request HTTP '+str(r.status_code))
    key=r.json()['api_key']
    remote=TMS(key)
    row=next((x for x in remote.events() if x['reason_code']=='CUSTOMER_NOT_REACHABLE' and (x.get('customer') or {}).get('preferred_language') in ('en',None)),None)
    require(row,'no eligible test shipment')
    awb=row['awb']
    def snapshot():
        return remote.request('shipments/'+awb)
    def count(s):
        return sum(e.get('event')=='REATTEMPT_SCHEDULED' for e in s['timeline'])
    def post(url,payload):
        start=monotonic()
        r=client.post(url,json=payload)
        print('POST',r.status_code,round(monotonic()-start,2),'seconds')
        require(r.status_code==200,'endpoint HTTP error. Check ENABLE_EVAL=1 and TMS connectivity')
        d=r.json()
        require(isinstance(d.get('messages'),list) and all(isinstance(m.get('text'),str) for m in d['messages']),'message format')
        return d
    require(count(snapshot())==0,'shipment already scheduled')
    first=post(root,{'awb':awb,'tms_api_key':key})
    require(first.get('conversation_id') and first['messages'],'missing greeting or ID')
    url=root+'/'+first['conversation_id']+'/messages'
    def send(text):
        return post(url,{'text':text})['messages']
    day=today()
    offset=2 if day.weekday()==5 else 1
    target=str(day+timedelta(days=offset))
    phrase='day after tomorrow' if offset==2 else 'tomorrow'
    proposal=send('Please deliver '+phrase+' morning')
    require(any(target in m['text'] and 'morning' in m['text'].lower() for m in proposal),'date or slot mismatch')
    require(count(snapshot())==0,'premature write before confirmation')
    print('PASS — proposed date and slot, no early write')
    require(send('Yes, correct'),'confirmation reply missing')
    def verify():
        state=snapshot()
        slot=state.get('next_attempt') or {}
        require(state.get('status')=='REATTEMPT_SCHEDULED' and slot.get('date')==target and slot.get('slot')=='morning' and count(state)==1,'expected exactly one matching reattempt')
    verify()
    print('PASS — TMS confirmed one morning booking')
    send('Yes, correct')
    verify()
    print('PASS — repeated confirmation left exactly one booking')
if __name__=='__main__':
    try: run()
    except Exception as exc: raise SystemExit('Check incomplete. '+type(exc).__name__+' — inspect server status and sandbox connectivity.')
