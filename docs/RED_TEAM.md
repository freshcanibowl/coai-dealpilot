# Build 01 — Red Team / GO-NO-GO

## Critical corrections to initial business spec

1. **Quotes do not reserve stock.** Each inquiry is not a purchase commitment. Merchant approval on an actual customer-confirmed quote makes an expiring 30-minute reservation.
2. **Never treat generated payment links as funds received.** Only signature-verified server-side callbacks plus reconciliation can mark payment success. Build 01 uses a local-only synthetic endpoint. Never deploy it publicly.
3. **Use minor units for money.** Prices in integer cents, never LLM arithmetic; use deterministic fee table.
4. **Don't claim 24-hour production go-live.** Requires Meta verification, business approval, billing rules, merchant consent, payment contract, auth, security testing and operational support.
5. **Don't use real customer chat without consent.** PDPA/retention/access controls and data processing contract must be established.
6. **Never auto-send customer payment reminders before legitimate user opt-in and template/window checks.** The scheduled followup exists only as a DB task, not an outbound message.
7. **OpenMinion isn't optional for judging**, unlike Portal/Gemma4. A synthetic parser is only a bootstrap; real model tool-use verification is a separate hard gate.
8. **No self-adjudicated fulfillment.** This proof models merchant fulfillment with a local action; an actual system requires authorization and inventory/logistics reconciliation.

## Commercial experiment: measurable, not assumed

Enroll 3 small merchants with synthetic/example SKUs and record: inquiries, reply latency, percentage requiring follow-up, quote accuracy, accepted quotes, paid conversions, operator minutes, dispute rate. No customer data without explicit consent. Compare a week of manual versus assisted handling on comparable inbound inquiries. SaaS RM49–149/month is an untested hypothesis, not proven willingness-to-pay.

## Why continue / Kill criterion

| Why Continue | Stop/Kill Criteria |
| --- | --- |
| Converts inquiry into a concrete quote and task | Model invents SKU/price instead of returning `NEEDS_CLARIFICATION` |
| Deterministic stock handling and repeat-safe payments | Oversell, double deduction, unsigned payment acceptance or refund mismatch |
| Real OpenMinion tools can demonstrate value | Provider/tool call cannot be independently reproduced |
| Local merchant prototype may reduce quote time | No measurable response-time improvement or interest after 3 observed pilots |
| Seed merchant CaniBowl can define first product catalog | Actual BOM/price and delivery restrictions not provided by merchant |
