from agent import *
import json,collections,sys

class Fake:
    def __init__(self): self.calls=[]
    def serves(self,code): return True
    def write(self,a,p): self.calls.append((a,p))

def evaluate(path):
    total=collections.Counter()
    good=collections.Counter()
    day=date(2026,12,21)
    for x in map(json.loads,open(path)):
        t=Fake()
        s=dict(status='open',lang=x['language'],city=x['city'])
        replies=[respond(s,msg,t,day) for msg in x['customer_turns']]
        if not replies: replies=[idle(s),idle(s)]
        g=x['gold']
        a=g['action']
        total[a]+=1
        ok=s.get('action')==a
        if a in ('address_update','reattempt','opt_out','rto','prepaid'):
            ok=ok and len(t.calls)==1 and t.calls[0][0]==a
            if ok:
                payload=t.calls[0][1]
                if a=='address_update':
                    ok=all(payload[k]==g[k] for k in ('line1','landmark','pincode'))
                    if g['must_reject_pincode']: ok=ok and replies[0]==say(dict(lang=x['language']),'pin')
                if a=='reattempt':
                    ok=payload['date']==str(day+timedelta(days=g['day_offset'])) and payload['slot']==g['slot']
        else: ok=ok and not t.calls
        if a=='no_reply': ok=ok and bool(replies[0]) and replies[1]==None and s['status']=='human'
        if ok: good[a]+=1
        else: print(x['conversation_id'],a,s.get('action'))
    for a in total: print(a,good[a], '/',total[a])
    print('Overall',sum(good.values()),'/',sum(total.values()))
if __name__=='__main__': evaluate(sys.argv[1] if len(sys.argv)>1 else 'data/sample_conversations.jsonl')
