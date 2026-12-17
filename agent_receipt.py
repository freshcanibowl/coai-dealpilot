"""Real-model invocation probe: never substitutes a fake provider or fake tool trace.
Writes an explicit NOT_VERIFIED error receipt on failure; PASS only if tools ran in an actual Agent.run.
"""
import argparse, json, sys, time, uuid
from datetime import datetime, timezone
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--message',default='我要2包鸡肉鲜食送去Mont Kiara')
    p.add_argument('--output',default='evidence/openminion_probe.json')
    args=p.parse_args()
    output=Path(args.output);output.parent.mkdir(parents=True,exist_ok=True)
    receipt={'run_id':str(uuid.uuid4()),'started_at':datetime.now(timezone.utc).isoformat(),
             'sdk':'openminion','provider':'NOT_VERIFIED','tool_calls':[],'gate':'NOT_VERIFIED',
             'real_model_verified':False,'synthetic_catalog':True}
    t0=time.monotonic()
    try:
        import openminion
        from openminion import Agent, tool
        from dealpilot import seed,catalog,parse_inquiry_demo
        receipt['sdk_version']=getattr(openminion,'__version__','VERSION_NOT_EXPOSED')
        seed()
        @tool(min_scope='READ_ONLY',idempotent=True)
        def get_catalog() -> str:
            """Get actual synthetic SKU prices and stock from local SQLite before answering."""
            rows=catalog();receipt['tool_calls'].append({'tool':'get_catalog','count':len(rows)})
            return json.dumps(rows,ensure_ascii=False)
        @tool(min_scope='READ_ONLY',idempotent=True)
        def parse_customer_message(customer_message:str) -> str:
            """Extract supported SKU, quantity and delivery location conservatively for followup."""
            parsed=parse_inquiry_demo(customer_message)
            receipt['tool_calls'].append({'tool':'parse_customer_message','missing':parsed['missing']})
            return json.dumps(parsed,ensure_ascii=False)
        instruction=('You are DealPilot in a LOCAL SYNTHETIC SHOP DEMO. Call get_catalog and '
                     'parse_customer_message, then respond to the customer. '
                     'Never invent price, calculate a final payment total, reserve inventory, '
                     'send messages, or claim a real transaction. Ask for missing info.')
        with Agent(instructions=instruction,tools=[get_catalog,parse_customer_message],
                   forced_tools=['get_catalog','parse_customer_message'],
                   session_id='dealpilot-probe-'+receipt['run_id'][:12]) as agent:
            result=agent.run(args.message,timeout_seconds=90)
            receipt['session_id']=str(getattr(result,'session_id','UNKNOWN'))
            receipt['response_text']=str(getattr(result,'text',''))[:1200]
            receipt['model_usage']=str(getattr(result,'usage','NOT_EXPOSED'))[:500]
            receipt['model_metadata']=str(getattr(result,'metadata','NOT_EXPOSED'))[:500]
        tools={v['tool'] for v in receipt['tool_calls']}
        if {'get_catalog','parse_customer_message'} <= tools and receipt['response_text']:
            receipt['gate']='REAL_SDK_TOOL_CALLS_OBSERVED'
            receipt['real_model_verified']=True
            receipt['provider']='CONFIGURED_PROVIDER_RUN; IDENTITY_TO_VALIDATE_IN_PROVIDER_LOGS'
        else:receipt['error']='EXPECTED_TOOLS_NOT_EXECUTED'
    except Exception as exc:
        receipt['error_type']=type(exc).__name__
        receipt['error']=str(exc)[:500]
    finally:
        receipt['elapsed_ms']=round((time.monotonic()-t0)*1000)
        output.write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf-8')
        print(json.dumps({'gate':receipt['gate'],'receipt':str(output),'elapsed_ms':receipt['elapsed_ms']}))
    return 0 if receipt['real_model_verified'] else 2

if __name__=='__main__':sys.exit(main())
