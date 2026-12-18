import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from suppression_service import InfraiClient, PaymentEvent, handle_payment_event


def main() -> None:
    event = PaymentEvent(
        payment_id=os.environ["PAYMENT_ID"],
        customer_email=os.environ["CUSTOMER_EMAIL"],
        amount_cents=int(os.environ["AMOUNT_CENTS"]),
        event_type=os.environ.get("PAYMENT_EVENT", "hard_bounce"),
        audit_recipient=os.environ["AUDIT_RECIPIENT"],
    )
    decision = handle_payment_event(InfraiClient(), event)
    print(f"payment={event.payment_id} action={decision.action} reason={decision.reason}")


if __name__ == "__main__":
    main()
