import os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import dealpilot as d

class Tests(unittest.TestCase):
 def setUp(self):
    self.t=tempfile.TemporaryDirectory();self.path=os.path.join(self.t.name,'test.sqlite');d.seed(self.path)
 def tearDown(self): self.t.cleanup()
 def create(self,sku='CB-CHICKEN-400',qty=2,area='KL'):
    return d.quote('cust-demo',sku,qty,area,self.path)
 def test_stock_seed(self):self.assertEqual(d.catalog(self.path)[0]['stock'],12)
 def test_parser(self):
    x=d.parse_inquiry_demo('我要 2包鸡肉鲜食送到Mont Kiara',self.path)
    self.assertEqual((x['sku'],x['qty'],x['delivery_area']),('CB-CHICKEN-400',2,'Mont Kiara'))
 def test_parser_missing(self):self.assertIn('delivery_area',d.parse_inquiry_demo('2包鸡肉鲜食',self.path)['missing'])
 def test_unknown_keyword(self):self.assertIsNone(d.parse_inquiry_demo('2 packs unknown food to KL',self.path)['sku'])
 def test_price(self):self.assertEqual(self.create()['total_myr'],'44.80')
 def test_quote_not_reserve(self):
    self.create(); self.assertEqual(d.catalog(self.path)[0]['reserved'],0)
 def test_approve_reserve(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path);self.assertEqual(d.catalog(self.path)[0]['reserved'],2)
 def test_no_double_approve(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path)
    with self.assertRaises(d.RuleError): d.merchant_approve_and_reserve(o['order_id'],self.path)
 def test_oversell_reserve_blocked(self):
    a=self.create(qty=10);b=self.create(qty=5);d.merchant_approve_and_reserve(a['order_id'],self.path)
    with self.assertRaises(d.RuleError):d.merchant_approve_and_reserve(b['order_id'],self.path)
 def test_bad_area(self):
    with self.assertRaises(d.RuleError):self.create(area='Penang')
 def test_bad_qty(self):
    with self.assertRaises(d.RuleError):self.create(qty=0)
 def test_bad_sku(self):
    with self.assertRaises(d.RuleError):self.create(sku='imaginary')
 def test_payment_approved(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path)
    a=d.mock_payment_callback(o['order_id'],'ev1',4480,self.path)
    self.assertEqual(a['status'],'PAID');self.assertEqual(d.catalog(self.path)[0]['stock'],10);self.assertEqual(d.catalog(self.path)[0]['reserved'],0)
 def test_no_payment_without_approval(self):
    o=self.create()
    with self.assertRaises(d.RuleError):d.mock_payment_callback(o['order_id'],'ev1',4480,self.path)
 def test_wrong_amount_no_inventory_change(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path)
    with self.assertRaises(d.RuleError):d.mock_payment_callback(o['order_id'],'ev1',1,self.path)
    self.assertEqual((d.catalog(self.path)[0]['stock'],d.catalog(self.path)[0]['reserved']),(12,2))
 def test_replay_idempotent(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path)
    d.mock_payment_callback(o['order_id'],'ev1',4480,self.path)
    self.assertTrue(d.mock_payment_callback(o['order_id'],'ev1',4480,self.path)['replay'])
    self.assertEqual(d.catalog(self.path)[0]['stock'],10)
 def test_event_id_reuse_mismatch(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path)
    d.mock_payment_callback(o['order_id'],'ev1',4480,self.path)
    with self.assertRaises(d.RuleError):d.mock_payment_callback(o['order_id'],'ev1',9,self.path)
 def test_expire(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path)
    with d.tx(self.path) as c:c.execute("UPDATE orders SET reservation_expires='2020-01-01T00:00:00+00:00' WHERE id=?",(o['order_id'],))
    self.assertEqual(d.expire(self.path)['expired_count'],1);self.assertEqual(d.catalog(self.path)[0]['reserved'],0)
    self.assertEqual(d.get_order(o['order_id'],self.path)['status'],'EXPIRED')
 def test_followup_cancel_on_payment(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path);d.mock_payment_callback(o['order_id'],'ev1',4480,self.path)
    with d.tx(self.path) as c:self.assertEqual(c.execute('SELECT status FROM followups WHERE order_id=?',(o['order_id'],)).fetchone()['status'],'CANCELLED')
 def test_fulfill(self):
    o=self.create();d.merchant_approve_and_reserve(o['order_id'],self.path);d.mock_payment_callback(o['order_id'],'ev1',4480,self.path)
    self.assertEqual(d.fulfill(o['order_id'],self.path)['status'],'FULFILLED')
 def test_no_fulfill_unpaid(self):
    o=self.create()
    with self.assertRaises(d.RuleError):d.fulfill(o['order_id'],self.path)

if __name__=='__main__':unittest.main()
