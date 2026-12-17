"""CoAi DealPilot Build 01: synthetic local commerce proof of workflow.
No real customer messages or money movement. SQLite transactions are source of truth.
"""
import json, os, re, sqlite3, uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DB_PATH = os.environ.get('DEALPILOT_DB', str(Path(__file__).resolve().parent / 'dealpilot_demo.sqlite3'))

class RuleError(ValueError): pass

def utcnow(): return datetime.now(timezone.utc)
def iso(t): return t.isoformat(timespec='seconds')
def money(v): return (Decimal(str(v)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))

@contextmanager
def tx(db_path=None):
    conn=sqlite3.connect(db_path or DB_PATH, timeout=15, isolation_level=None)
    conn.row_factory=sqlite3.Row
    try:
        conn.execute('PRAGMA busy_timeout=15000')
        conn.execute('BEGIN IMMEDIATE')
        yield conn
        conn.execute('COMMIT')
    except Exception:
        if conn.in_transaction: conn.execute('ROLLBACK')
        raise
    finally: conn.close()

def init_db(db_path=None):
    # Close explicitly: `with` on a sqlite3 connection is a transaction scope,
    # not a close, and an open handle keeps the Windows file locked.
    c = sqlite3.connect(db_path or DB_PATH)
    try:
        with c:
            c.executescript('''
        CREATE TABLE IF NOT EXISTS products(
            sku TEXT PRIMARY KEY, name TEXT NOT NULL, aliases_json TEXT NOT NULL,
            unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents>=0),
            stock INTEGER NOT NULL CHECK(stock>=0), reserved INTEGER NOT NULL DEFAULT 0 CHECK(reserved>=0),
            CHECK(reserved<=stock));
        CREATE TABLE IF NOT EXISTS orders(
            id TEXT PRIMARY KEY, customer_ref TEXT NOT NULL, sku TEXT NOT NULL REFERENCES products(sku),
            qty INTEGER NOT NULL CHECK(qty>0), delivery_area TEXT NOT NULL,
            delivery_cents INTEGER NOT NULL, total_cents INTEGER NOT NULL,
            status TEXT NOT NULL, reservation_expires TEXT,
            created_at TEXT NOT NULL, paid_at TEXT);
        CREATE TABLE IF NOT EXISTS followups(
            id TEXT PRIMARY KEY, order_id TEXT NOT NULL, due_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'PENDING', kind TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS payments(
            event_id TEXT PRIMARY KEY, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL,
            status TEXT NOT NULL, received_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS event_log(
            id TEXT PRIMARY KEY, order_id TEXT, event_type TEXT NOT NULL, body TEXT NOT NULL, at TEXT NOT NULL);
        ''')
    finally:
        c.close()


def seed(db_path=None):
    init_db(db_path)
    with tx(db_path) as c:
        for sku,name,aliases,price,stock in [
            ('CB-CHICKEN-400','Chicken Fresh Meal 400g',['鸡肉鲜食','chicken','ayam','鸡肉'],1890,12),
            ('CB-FISH-400','Fish Fresh Meal 400g',['鱼肉鲜食','fish','ikan','鱼肉'],2190,8)]:
            c.execute('INSERT OR IGNORE INTO products VALUES(?,?,?,?,?,0)',(sku,name,json.dumps(aliases,ensure_ascii=False),price,stock))

def log(c,order_id,event_type,body):
    c.execute('INSERT INTO event_log VALUES(?,?,?,?,?)',(uuid.uuid4().hex,order_id,event_type,json.dumps(body,ensure_ascii=False),iso(utcnow())))

def catalog(db_path=None):
    with tx(db_path) as c:
        return [dict(row) for row in c.execute('SELECT sku,name,unit_price_cents,stock,reserved,stock-reserved AS available FROM products')]

def parse_inquiry_demo(message,db_path=None):
    """Deterministic demo parser, NOT AI and NOT production Chinese NLP."""
    text=message.lower()
    with tx(db_path) as c:
        products=[dict(r) for r in c.execute('SELECT * FROM products')]
    matches=[]
    for p in products:
        keys=[p['name'].lower(),p['sku'].lower()]+json.loads(p['aliases_json'])
        if any(k.lower() in text for k in keys): matches.append(p)
    sku=matches[0]['sku'] if len(matches)==1 else None
    qty_match=re.search(r'(?<!\d)(\d{1,3})\s*(?:包|packs?|pkt|bungkus)',message,re.I)
    qty=int(qty_match.group(1)) if qty_match else None
    if qty is not None and not 1<=qty<=100: qty=None
    area='Mont Kiara' if 'mont kiara' in text else ('KL' if re.search(r'\bkl\b|kuala lumpur',text) else ('Petaling Jaya' if re.search(r'\bpj\b|petaling jaya',text) else None))
    return {'intent':'INQUIRY','sku':sku,'qty':qty,'delivery_area':area,
            'missing':[k for k,v in [('sku',sku),('qty',qty),('delivery_area',area)] if v is None],
            'parser':'DETERMINISTIC_DEMO_NOT_MODEL'}

def quote(customer_ref,sku,qty,delivery_area,db_path=None):
    if not isinstance(qty,int) or isinstance(qty,bool) or not 1<=qty<=100: raise RuleError('INVALID_QTY')
    if not isinstance(customer_ref,str) or not 1<=len(customer_ref)<=80: raise RuleError('INVALID_CUSTOMER_REF')
    if delivery_area not in {'KL','Mont Kiara','Petaling Jaya'}: raise RuleError('UNSUPPORTED_DELIVERY_AREA')
    fee={'KL':700,'Mont Kiara':1200,'Petaling Jaya':900}[delivery_area]
    with tx(db_path) as c:
        p=c.execute('SELECT * FROM products WHERE sku=?',(sku,)).fetchone()
        if p is None: raise RuleError('UNKNOWN_SKU')
        if p['stock']-p['reserved']<qty: raise RuleError('INSUFFICIENT_STOCK_AT_QUOTE')
        oid='DP-'+uuid.uuid4().hex[:12].upper(); total=p['unit_price_cents']*qty+fee
        c.execute('INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                  (oid,customer_ref,sku,qty,delivery_area,fee,total,'DRAFT',None,iso(utcnow()),None))
        log(c,oid,'QUOTE_DRAFT',{'sku':sku,'qty':qty,'total_cents':total,'no_reservation':True})
        return {'order_id':oid,'status':'DRAFT','total_myr':str(money(Decimal(total)/100)),
                'stock_reserved':False,'currency':'MYR','delivery_fee_myr':str(money(Decimal(fee)/100))}

def get_order(order_id,db_path=None):
    with tx(db_path) as c:
        row=c.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
        return dict(row) if row else None

def release_expired(c):
    now=iso(utcnow())
    rows=c.execute("SELECT * FROM orders WHERE status='RESERVED' AND reservation_expires<=?",(now,)).fetchall()
    for o in rows:
        c.execute('UPDATE products SET reserved=reserved-? WHERE sku=? AND reserved>=?',(o['qty'],o['sku'],o['qty']))
        c.execute("UPDATE orders SET status='EXPIRED' WHERE id=?",(o['id'],))
        c.execute("UPDATE followups SET status='CANCELLED' WHERE order_id=? AND status='PENDING'",(o['id'],))
        log(c,o['id'],'RESERVATION_EXPIRED',{})
    return len(rows)

def expire(db_path=None):
    with tx(db_path) as c: return {'expired_count':release_expired(c)}

def merchant_approve_and_reserve(order_id,db_path=None):
    """Human approval must be an explicit application action, not granted by model."""
    with tx(db_path) as c:
        release_expired(c)
        o=c.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
        if o is None: raise RuleError('UNKNOWN_ORDER')
        if o['status']!='DRAFT': raise RuleError('APPROVAL_INVALID_STATE')
        updated=c.execute('UPDATE products SET reserved=reserved+? WHERE sku=? AND stock-reserved>=?',(o['qty'],o['sku'],o['qty'])).rowcount
        if updated!=1: raise RuleError('INSUFFICIENT_STOCK_AT_RESERVE')
        until=iso(utcnow()+timedelta(minutes=30))
        c.execute("UPDATE orders SET status='RESERVED',reservation_expires=? WHERE id=?",(until,order_id))
        c.execute('INSERT INTO followups VALUES(?,?,?,?,?)',(uuid.uuid4().hex,order_id,iso(utcnow()+timedelta(minutes=20)),'PENDING','QUOTE_FOLLOWUP'))
        log(c,order_id,'MERCHANT_APPROVED',{'expires':until})
        return {'order_id':order_id,'status':'RESERVED','expires_at':until,'payment_link':'NOT_CONFIGURED_DEMO_ONLY'}

def mock_payment_callback(order_id,event_id,amount_cents,db_path=None):
    """Explicit synthetic test gateway ONLY; never an Internet-facing payment webhook."""
    with tx(db_path) as c:
        release_expired(c)
        existing=c.execute('SELECT * FROM payments WHERE event_id=?',(event_id,)).fetchone()
        if existing:
            if existing['order_id']!=order_id or existing['amount_cents']!=amount_cents: raise RuleError('EVENT_ID_REUSE_MISMATCH')
            return {'order_id':order_id,'status':c.execute('SELECT status FROM orders WHERE id=?',(order_id,)).fetchone()['status'],'replay':True}
        o=c.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
        if not o: raise RuleError('UNKNOWN_ORDER')
        if o['status']!='RESERVED': raise RuleError('PAYMENT_INVALID_STATE')
        if amount_cents!=o['total_cents']: raise RuleError('PAYMENT_AMOUNT_MISMATCH')
        c.execute('UPDATE products SET stock=stock-?,reserved=reserved-? WHERE sku=? AND reserved>=? AND stock>=?',(o['qty'],o['qty'],o['sku'],o['qty'],o['qty']))
        if c.execute('SELECT changes()').fetchone()[0]!=1: raise RuleError('INVENTORY_INVARIANT_FAILURE')
        c.execute('UPDATE orders SET status=\'PAID\',paid_at=? WHERE id=?',(iso(utcnow()),order_id))
        c.execute('INSERT INTO payments VALUES(?,?,?,?,?)',(event_id,order_id,amount_cents,'MOCK_PAID',iso(utcnow())))
        c.execute("UPDATE followups SET status='CANCELLED' WHERE order_id=? AND status='PENDING'",(order_id,))
        log(c,order_id,'SIMULATED_PAYMENT',{'event_id':event_id,'amount_cents':amount_cents})
        return {'order_id':order_id,'status':'PAID','replay':False,'gateway':'SIMULATED_ONLY'}

def fulfill(order_id,db_path=None):
    with tx(db_path) as c:
        o=c.execute('SELECT status FROM orders WHERE id=?',(order_id,)).fetchone()
        if not o or o['status']!='PAID': raise RuleError('FULFILL_INVALID_STATE')
        c.execute("UPDATE orders SET status='FULFILLED' WHERE id=?",(order_id,))
        log(c,order_id,'FULFILLED',{'synthetic':True})
        return {'order_id':order_id,'status':'FULFILLED'}

if __name__=='__main__':
    seed()
    print('DB initialized with SYNTHETIC CaniBowl sample SKUs')

def due_followups(db_path=None):
    """Return due uncompleted reminders as read-only queue; sends NO messages.
    Reservation expiration is not applied here; stale reserved orders are excluded,
    and cleanup remains an explicitly authorized maintenance operation.
    """
    now=iso(utcnow())
    with tx(db_path) as c:
        return [dict(r) for r in c.execute('''
          SELECT f.id, f.order_id, f.due_at, f.kind, o.status AS order_status,
                 o.reservation_expires, o.total_cents
          FROM followups f JOIN orders o ON o.id=f.order_id
          WHERE f.status='PENDING' AND f.due_at<=? AND o.status='RESERVED'
                AND o.reservation_expires>?
          ORDER BY f.due_at ASC
        ''',(now,now)).fetchall()]

def complete_followup(task_id,db_path=None):
    """Merchant records completed outreach; not evidence a customer received a message."""
    with tx(db_path) as c:
        f=c.execute('''SELECT f.*,o.status AS order_status, o.reservation_expires
                       FROM followups f JOIN orders o ON o.id=f.order_id
                       WHERE f.id=?''',(task_id,)).fetchone()
        if not f:raise RuleError('UNKNOWN_FOLLOWUP')
        if f['status']!='PENDING' or f['order_status']!='RESERVED' or f['reservation_expires']<=iso(utcnow()):
            raise RuleError('FOLLOWUP_NOT_ACTIONABLE')
        c.execute("UPDATE followups SET status='COMPLETED' WHERE id=?",(task_id,))
        log(c,f['order_id'],'FOLLOWUP_MARKED_COMPLETED',{'task_id':task_id,'customer_contact_not_verified':True})
        return {'task_id':task_id,'status':'COMPLETED','customer_contact_verified':False}
