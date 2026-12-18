from suppression_service import PaymentEvent, decide_outreach


def test_hard_bounce_holds_customer_outreach_even_when_remote_list_is_clear():
    event = PaymentEvent("pay_42", "patient@example.test", 1250, "hard_bounce", "audit@example.test")

    decision = decide_outreach(event, {"ok": True, "data": {"suppressed": False}})

    assert decision.action == "hold_outreach"
    assert decision.reason == "hard_bounce"


def test_suppressed_recipient_is_held_for_a_non_bounce_event():
    event = PaymentEvent("pay_43", "patient@example.test", 1250, "payment_failed", "audit@example.test")

    decision = decide_outreach(event, {"ok": True, "data": {"suppressed": True}})

    assert decision == decision.__class__("hold_outreach", "suppressed_recipient")
