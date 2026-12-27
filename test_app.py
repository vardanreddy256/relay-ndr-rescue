import os,unittest,tempfile
from unittest.mock import patch
from datetime import date
import httpx
from fastapi.testclient import TestClient
temp=tempfile.TemporaryDirectory()
os.environ.update(DB=temp.name+'/test.db',ENABLE_EVAL='1',TMS_API_KEY='',OPS_TOKEN='testing')
import app
from agent import respond,idle
from evaluate import Fake

class Tests(unittest.TestCase):
    def setUp(self):
        self.s=dict(lang='en',status='open',city='Mumbai')
        self.t=Fake()
    def chat(self,m):
        return respond(self.s,m,self.t,date(2026,12,26))
    def test_sunday(self):
        self.chat('tomorrow morning')
        self.chat('yes')
        self.assertFalse(self.t.calls)
    def test_stop(self):
        self.chat('day after tomorrow morning')
        self.chat('STOP')
        self.assertIsNone(self.chat('yes'))
        self.assertEqual(self.t.calls,[('opt_out',{})])
    def test_reminder(self):
        self.assertTrue(idle(self.s))
        self.assertIsNone(idle(self.s))
        self.assertEqual(self.s['status'],'human')
    def test_pin(self):
        self.t.serves=lambda code:False
        self.chat('Flat 13, near market, 999999')
        self.chat('yes')
        self.assertFalse(self.t.calls)
    def test_takeover(self):
        c=TestClient(app.app)
        cid=c.post('/demo').json()['id']
        url='/cases/'+cid
        c.post(url+'/take',json={'text':'take'})
        self.assertEqual(c.post(url+'/customer',json={'text':'cancel'}).json(),[])
        self.assertEqual(c.get(url,headers={'X-Ops':'testing'}).status_code,403)
    def test_lost_response(self):
        seen=[]
        def request(method,url,**kw):
            if method=='GET':
                return httpx.Response(200,json={'items':[dict(awb='X11',reason_code='COD_NOT_READY')]})
            seen.append(kw['headers']['Idempotency-Key'])
            if len(seen)==1: raise httpx.ReadTimeout('lost')
            return httpx.Response(200,json={'ok':True})
        with patch('tms.httpx.request',request),patch('tms.time.sleep'):
            c=TestClient(app.app)
            url='/api/eval/conversations'
            r=c.post(url,json=dict(awb='X11',tms_api_key='test-only'))
            u=url+'/'+r.json()['conversation_id']+'/messages'
            for text in ['pay online','yes','yes']:
                self.assertEqual(c.post(u,json={'text':text}).status_code,200)
            self.assertEqual(len(seen),2)
            self.assertEqual(len(set(seen)),1)
    def test_pages(self):
        responses=[httpx.Response(429,headers={'Retry-After':'2'}),httpx.Response(500)]
        responses+=[httpx.Response(200,json=dict(items=[dict(awb=str(i))],next_page=2 if i==1 else None)) for i in (1,2)]
        with patch('tms.httpx.request',side_effect=responses),patch('tms.time.sleep') as sleep:
            self.assertEqual(len(list(app.TMS('test').events())),2)
            self.assertEqual(sleep.call_count,2)
