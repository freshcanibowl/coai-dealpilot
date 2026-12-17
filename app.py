"""LOCAL-ONLY synthetic API. Never publicly expose as an authenticated commerce system.
Write paths require explicitly configured operator token. Simulated payment requires explicit
local sandbox switch + distinct signed webhook secret; it is not a payment integration.
"""
import os
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from dealpilot import (RuleError,seed,catalog,parse_inquiry_demo,quote,get_order,
                       merchant_approve_and_reserve,mock_payment_callback,fulfill,expire)
from sandbox_gateway import verify, SandboxSignatureError

app=FastAPI(title='CoAi DealPilot Build02 — LOCAL Synthetic Demo',version='0.2.0')
seed()
class Inquiry(BaseModel):
    message:str=Field(min_length=1,max_length=1000)
class Draft(BaseModel):
    customer_ref:str=Field(min_length=1,max_length=80)
    sku:str
    qty:int=Field(ge=1,le=100)
    delivery_area:str
class SandboxEvent(BaseModel):
    event_id:str
    order_id:str
    amount_cents:int
    currency:str
    status:str
    timestamp:int

def require_merchant(token):
    import hmac
    secret=os.getenv('DEALPILOT_MERCHANT_TOKEN','')
    if len(secret)<32:raise HTTPException(503,'MERCHANT_TOKEN_NOT_CONFIGURED')
    if not token or not hmac.compare_digest(token,secret):raise HTTPException(403,'MERCHANT_NOT_AUTHORIZED')

def guard(fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except RuleError as exc:raise HTTPException(409,str(exc))

@app.get('/')
def home():return {'name':'CoAi DealPilot','mode':'LOCAL_SYNTHETIC_ONLY','payments':'NO_REAL_PAYMENT_INTEGRATION'}
@app.get('/catalog')
def products():return catalog()
@app.post('/inquiry/demo')
def inquiry(request:Inquiry):return parse_inquiry_demo(request.message)
@app.post('/quotes')
def create_quote(request:Draft,x_merchant_token:str|None=Header(None)):
    require_merchant(x_merchant_token)
    return guard(quote,request.customer_ref,request.sku,request.qty,request.delivery_area)
@app.get('/orders/{order_id}')
def order(order_id:str,x_merchant_token:str|None=Header(None)):
    require_merchant(x_merchant_token)
    result=get_order(order_id)
    if result is None:raise HTTPException(404,'UNKNOWN_ORDER')
    return result
@app.post('/orders/{order_id}/merchant-approve')
def approve(order_id:str,x_merchant_token:str|None=Header(None)):
    require_merchant(x_merchant_token)
    return guard(merchant_approve_and_reserve,order_id)
@app.post('/sandbox-gateway/signed-callback')
def signed_sandbox_callback(payload:SandboxEvent,x_sandbox_signature:str|None=Header(None)):
    if os.getenv('DEALPILOT_ENABLE_SYNTHETIC_PAYMENTS')!='1':
        raise HTTPException(404,'SYNTHETIC_PAYMENTS_DISABLED')
    secret=os.getenv('DEALPILOT_SANDBOX_WEBHOOK_SECRET','')
    if len(secret)<32:raise HTTPException(503,'SANDBOX_SECRET_NOT_CONFIGURED')
    try:verify(payload.model_dump(),x_sandbox_signature,secret)
    except SandboxSignatureError as exc:raise HTTPException(403,str(exc))
    return guard(mock_payment_callback,payload.order_id,payload.event_id,payload.amount_cents)
@app.post('/orders/{order_id}/demo-fulfill')
def fulfill_order(order_id:str,x_merchant_token:str|None=Header(None)):
    require_merchant(x_merchant_token)
    return guard(fulfill,order_id)
@app.post('/maintenance/expire-reservations')
def cleanup(x_merchant_token:str|None=Header(None)):
    require_merchant(x_merchant_token)
    return expire()

@app.get('/followups/due')
def followups_due(x_merchant_token:str|None=Header(None)):
    require_merchant(x_merchant_token)
    from dealpilot import due_followups
    return due_followups()
@app.post('/followups/{task_id}/complete')
def followup_complete(task_id:str,x_merchant_token:str|None=Header(None)):
    require_merchant(x_merchant_token)
    from dealpilot import complete_followup
    return guard(complete_followup,task_id)
