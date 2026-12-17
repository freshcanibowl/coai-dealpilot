"""LOCAL SYNTHETIC gateway signature contract; not a Billplz/Stripe adapter.
This module is for proving cryptographic verification, idempotent processing and fail-closed behavior.
"""
import hashlib, hmac, json, time

class SandboxSignatureError(ValueError): pass

def canonical(event):
    if not isinstance(event,dict) or not {'event_id','order_id','amount_cents','currency','status','timestamp'} <= event.keys():
        raise SandboxSignatureError('INVALID_EVENT_SHAPE')
    return json.dumps({k:event[k] for k in sorted(event)},ensure_ascii=False,separators=(',',':')).encode('utf-8')

def sign(event, secret):
    if not isinstance(secret,str) or len(secret)<32: raise SandboxSignatureError('SANDBOX_SECRET_TOO_SHORT')
    return hmac.new(secret.encode('utf-8'),canonical(event),hashlib.sha256).hexdigest()

def verify(event, signature, secret, *, now=None, skew_seconds=300):
    expected=sign(event,secret)
    if not isinstance(signature,str) or not hmac.compare_digest(expected,signature.lower()):
        raise SandboxSignatureError('INVALID_SIGNATURE')
    stamp=event['timestamp']
    if isinstance(stamp,bool) or not isinstance(stamp,int): raise SandboxSignatureError('INVALID_TIMESTAMP')
    if abs((int(time.time()) if now is None else now)-stamp)>skew_seconds:
        raise SandboxSignatureError('STALE_EVENT')
    if event['currency']!='MYR' or event['status']!='paid':
        raise SandboxSignatureError('UNSUPPORTED_GATEWAY_EVENT')
    if isinstance(event['amount_cents'],bool) or not isinstance(event['amount_cents'],int) or event['amount_cents']<1:
        raise SandboxSignatureError('INVALID_AMOUNT')
    for key in ('event_id','order_id'):
        if not isinstance(event[key],str) or not 3<=len(event[key])<=100:
            raise SandboxSignatureError('INVALID_EVENT_IDENTIFIER')
    return True
