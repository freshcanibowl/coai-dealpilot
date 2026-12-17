import os,sys,time,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import sandbox_gateway as gw
import dealpilot as d
SECRET='s'*40

def event(now=None):
    return {'event_id':'evt-100','order_id':'DP-1234','amount_cents':4980,'currency':'MYR','status':'paid', 'timestamp':int(time.time()) if now is None else now}

class SignedGatewayTests(unittest.TestCase):
    def test_valid(self):
        e=event();self.assertTrue(gw.verify(e,gw.sign(e,SECRET),SECRET))
    def test_bad_signature(self):
        e=event()
        with self.assertRaisesRegex(gw.SandboxSignatureError,'INVALID_SIGNATURE'):gw.verify(e,'abc',SECRET)
    def test_tampered_amount(self):
        e=event();s=gw.sign(e,SECRET);e['amount_cents']+=100
        with self.assertRaisesRegex(gw.SandboxSignatureError,'INVALID_SIGNATURE'):gw.verify(e,s,SECRET)
    def test_expired_signature(self):
        e=event(int(time.time())-900)
        with self.assertRaisesRegex(gw.SandboxSignatureError,'STALE_EVENT'):gw.verify(e,gw.sign(e,SECRET),SECRET)
    def test_wrong_currency(self):
        e=event();e['currency']='USD'
        with self.assertRaisesRegex(gw.SandboxSignatureError,'UNSUPPORTED_GATEWAY_EVENT'):gw.verify(e,gw.sign(e,SECRET),SECRET)
    def test_wrong_event_type(self):
        e=event();e['status']='pending'
        with self.assertRaisesRegex(gw.SandboxSignatureError,'UNSUPPORTED_GATEWAY_EVENT'):gw.verify(e,gw.sign(e,SECRET),SECRET)
    def test_missing_fields(self):
        with self.assertRaisesRegex(gw.SandboxSignatureError,'INVALID_EVENT_SHAPE'):gw.sign({'event_id':'a'},SECRET)
    def test_short_secret(self):
        with self.assertRaisesRegex(gw.SandboxSignatureError,'SANDBOX_SECRET_TOO_SHORT'):gw.sign(event(),'bad')
    def test_stale_fails_even_signed(self):
        e=event(100)
        with self.assertRaisesRegex(gw.SandboxSignatureError,'STALE_EVENT'):gw.verify(e,gw.sign(e,SECRET),SECRET,now=9999)
    def test_event_id_replay_no_double_stock(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,'test.sqlite');d.seed(path)
            o=d.quote('synthetic','CB-CHICKEN-400',2,'Mont Kiara',path)
            d.merchant_approve_and_reserve(o['order_id'],path)
            e=event();e['order_id']=o['order_id'];self.assertTrue(gw.verify(e,gw.sign(e,SECRET),SECRET))
            self.assertFalse(d.mock_payment_callback(e['order_id'],e['event_id'],e['amount_cents'],path)['replay'])
            self.assertTrue(d.mock_payment_callback(e['order_id'],e['event_id'],e['amount_cents'],path)['replay'])
            self.assertEqual(d.catalog(path)[0]['stock'],10)
    def test_order_requires_token(self):
        try:from fastapi import HTTPException
        except ImportError:self.skipTest('FastAPI not installed')
        from app import require_merchant
        orig=os.environ.get('DEALPILOT_MERCHANT_TOKEN')
        try:
            os.environ['DEALPILOT_MERCHANT_TOKEN']='x'*40
            with self.assertRaises(HTTPException) as e:require_merchant('bad')
            self.assertEqual(e.exception.status_code,403)
            require_merchant('x'*40)
        finally:
            if orig is None:os.environ.pop('DEALPILOT_MERCHANT_TOKEN',None)
            else:os.environ['DEALPILOT_MERCHANT_TOKEN']=orig

if __name__=='__main__':unittest.main()

class FollowupTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.path=os.path.join(self.temp.name,'followup.sqlite')
  d.seed(self.path)
 def tearDown(self):self.temp.cleanup()
 def due(self):
  o=d.quote('synthetic','CB-CHICKEN-400',2,'Mont Kiara',self.path)
  d.merchant_approve_and_reserve(o['order_id'],self.path)
  with d.tx(self.path) as c:
   c.execute("UPDATE followups SET due_at='2020-01-01T00:00:00+00:00' WHERE order_id=?",(o['order_id'],))
  return o
 def test_due_queue_and_mark_complete(self):
  self.due();items=d.due_followups(self.path);self.assertEqual(len(items),1)
  self.assertFalse(d.complete_followup(items[0]['id'],self.path)['customer_contact_verified'])
  self.assertEqual(d.due_followups(self.path),[])
 def test_followup_not_duplicated(self):
  self.due();task=d.due_followups(self.path)[0]['id']
  d.complete_followup(task,self.path)
  with self.assertRaisesRegex(d.RuleError,'FOLLOWUP_NOT_ACTIONABLE'):d.complete_followup(task,self.path)
 def test_paid_order_drops_followup(self):
  o=self.due();d.mock_payment_callback(o['order_id'],'ev-paid',4980,self.path)
  self.assertEqual(d.due_followups(self.path),[])
 def test_expired_order_has_no_due(self):
  o=self.due()
  with d.tx(self.path) as c:
   c.execute("UPDATE orders SET reservation_expires='2020-01-01T00:00:00+00:00' WHERE id=?",(o['order_id'],))
  self.assertEqual(d.due_followups(self.path),[])
 def test_nonexistent_task_rejected(self):
  with self.assertRaisesRegex(d.RuleError,'UNKNOWN_FOLLOWUP'):d.complete_followup('absent',self.path)
