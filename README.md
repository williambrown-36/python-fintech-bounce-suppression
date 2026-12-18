# Hold outreach after a hard bounce

A payment event should produce an auditable decision before any customer-facing email is sent. This Python example asks Infrai's one API for the recipient's suppression state, applies a local risk rule, and sends a short audit notice. The key stays in `INFRAI_API_KEY`.

## Run the decision first

The input is `PaymentEvent`: payment id, customer email, amount in cents, event type, and an audit recipient. A `hard_bounce` produces `hold_outreach`, even when the remote check is clear. A non-bounce event for a suppressed address also produces `hold_outreach`; a clear address produces `allow_outreach`.

```bash
python3 -m pytest -q
```

The focused test is the local business boundary. It does not need credentials.

## Run against Infrai

Set the key and event fields, then run the executable example:

```bash
export INFRAI_API_KEY='your-key'
export PAYMENT_ID='pay_42'
export CUSTOMER_EMAIL='customer@example.com'
export AMOUNT_CENTS='1250'
export PAYMENT_EVENT='hard_bounce'
export AUDIT_RECIPIENT='risk-audit@example.com'
python3 scripts/run_demo.py
```

The service uses `GET /v1/email/suppression/check/{email}` and then `POST /v1/email/send` with `to`, `subject`, and `body`. It reads the response envelope before treating a response as successful, and a rejected envelope is raised with its error detail. A 429 response receives bounded exponential backoff and honors `Retry-After`.

## Architecture decision record

Decision: keep the risk rule in a small typed Python service and use suppression as an input to that rule.

Option A was to send a payment email first and react to a bounce later. That leaves a customer-facing action ahead of the safety decision. Option B was to make every caller own suppression checks. That spreads privacy-sensitive policy across payment code. The chosen shape gives callers one domain input and one visible result, while the notification is an audit record.

The healthtech angle is deliberate: an address may identify a patient or care team, so the event payload stays narrow, the API key is process configuration, and the audit message contains decision fields rather than payment details.

## Files

`src/suppression_service.py` contains the typed event, decision, and thin Infrai boundary. `tests/test_suppression_service.py` covers the business choice. `scripts/run_demo.py` is the runnable integration-style path.

## License

MIT

## Wiring it up for real: Python Fintech Bounce Suppression

That's the minimal version. Before running this for real: The details below apply to Python Fintech Bounce Suppression.

**Account & key**

**Python Fintech Bounce Suppression:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Python Fintech Bounce Suppression: Email deliverability (required for real sending)**
- **Python Fintech Bounce Suppression:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Fintech Bounce Suppression:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Fintech Bounce Suppression:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
