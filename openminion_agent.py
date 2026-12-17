"""Actual OpenMinion SDK adapter. Requires openminion + configured real model provider.
No fake agent fallback: missing SDK/provider fails with explicit error.
Agent tools are READ-ONLY. Approval and payment are outside model control.
"""
import json, sys
from dealpilot import seed,parse_inquiry_demo,catalog

def run(text: str):
    try:
        from openminion import Agent, ProviderError, TurnTimeoutError, tool
    except ImportError as exc:
        raise SystemExit('OPENMINION_NOT_INSTALLED: install openminion==0.1.25 and configure a real provider') from exc
    seed()
    @tool(min_scope='READ_ONLY',idempotent=True)
    def get_catalog() -> str:
        """Read the synthetic product catalog and exact stock/price values; never invent prices."""
        return json.dumps(catalog(),ensure_ascii=False)

    @tool(min_scope='READ_ONLY',idempotent=True)
    def find_inquiry_slots(customer_message: str) -> str:
        """Find supported SKUs, quantities and areas using conservative deterministic demo parser."""
        return json.dumps(parse_inquiry_demo(customer_message),ensure_ascii=False)

    instructions=('You are a commerce inquiry assistant in a SYNTHETIC DEMO. '
                  'Always call find_inquiry_slots and get_catalog. '
                  'Never calculate a final quote or claim stock is reserved; these require server actions. '
                  'If missing slots, ask one clear question. '
                  'Quote approval, inventory reserve and payment are NOT available tools. '
                  'Do not claim a real WhatsApp message, payment, or order was sent.')
    try:
        with Agent(instructions=instructions,tools=[get_catalog,find_inquiry_slots],
                   forced_tools=['get_catalog','find_inquiry_slots'],session_id='dealpilot-build01-demo') as agent:
            result=agent.run(text,timeout_seconds=60)
            print(json.dumps({'mode':'REAL_OPENMINION_SDK','response':result.text,'session_id':result.session_id},ensure_ascii=False))
    except (ProviderError,TurnTimeoutError) as exc:
        raise SystemExit('REAL_PROVIDER_OR_TIMEOUT_FAILURE: '+str(exc)) from exc

if __name__=='__main__':
    run(' '.join(sys.argv[1:]) or '我要2包鸡肉鲜食送去Mont Kiara')
