"""No provider, no payment gateway, no customer contact. Runs locally with synthetic catalog."""
import json,os,tempfile,time
from pathlib import Path
from fastapi.testclient import TestClient
from sandbox_gateway import sign

def main():
    with tempfile.TemporaryDirectory(prefix='dealpilot-synthetic-') as tmp:
        os.environ['DEALPILOT_DB']=str(Path(tmp)/'demo.sqlite3')
        os.environ['DEALPILOT_MERCHANT_TOKEN']='M'*40
        os.environ['DEALPILOT_ENABLE_SYNTHETIC_PAYMENTS']='1'
        os.environ['DEALPILOT_SANDBOX_WEBHOOK_SECRET']='S'*40
        # import AFTER env setup
        from app import app
        import dealpilot as d
        client=TestClient(app)
        auth={'x-merchant-token':os.environ['DEALPILOT_MERCHANT_TOKEN']}
        inquiry=client.post('/inquiry/demo',json={'message':'我要2包鸡肉鲜食送到Mont Kiara'}).json()
        assert inquiry['missing']==[],inquiry
        quote=client.post('/quotes',headers=auth,json={'customer_ref':'synthetic-001','sku':inquiry['sku'],'qty':inquiry['qty'],'delivery_area':inquiry['delivery_area']})
        assert quote.status_code==200,quote.text
        q=quote.json();order_id=q['order_id']
        a=client.post(f'/orders/{order_id}/merchant-approve',headers=auth)
        assert a.status_code==200,a.text
        with d.tx() as c:
            c.execute("UPDATE followups SET due_at='2020-01-01T00:00:00+00:00' WHERE order_id=?",(order_id,))
        tasks=client.get('/followups/due',headers=auth).json()
        assert len(tasks)==1,tasks
        event={'event_id':'evt-local-001','order_id':order_id,'amount_cents':4980,'currency':'MYR','status':'paid','timestamp':int(time.time())}
        signature=sign(event,os.environ['DEALPILOT_SANDBOX_WEBHOOK_SECRET'])
        pay=client.post('/sandbox-gateway/signed-callback',json=event,headers={'x-sandbox-signature':signature})
        assert pay.status_code==200,pay.text
        replay=client.post('/sandbox-gateway/signed-callback',json=event,headers={'x-sandbox-signature':signature})
        assert replay.status_code==200 and replay.json()['replay'] is True,replay.text
        assert client.get('/followups/due',headers=auth).json()==[]
        done=client.post(f'/orders/{order_id}/demo-fulfill',headers=auth)
        assert done.status_code==200,done.text
        evidence={'gate':'PASS_LOCAL_SYNTHETIC_API_E2E','ai_model':'NOT_EXECUTED','real_payment':'NOT_EXECUTED',
                  'real_whatsapp':'NOT_CONNECTED','inquiry':inquiry,'quote':q,
                  'merchant_reservation':a.json(),'followups_due_before_payment':len(tasks),
                  'payment':pay.json(),'payment_replay':replay.json(),'fulfillment':done.json()}
        out=Path(__file__).parent/'evidence'/'build02_synthetic_e2e.json'
        out.write_text(json.dumps(evidence,indent=2,ensure_ascii=False),encoding='utf8')
        print(json.dumps({'gate':evidence['gate'],'receipt':str(out)},ensure_ascii=False))

if __name__=='__main__':main()
