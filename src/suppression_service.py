"""Small boundary for bounce-aware notifications in a payment workflow."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class PaymentEvent:
    payment_id: str
    customer_email: str
    amount_cents: int
    event_type: str
    audit_recipient: str


@dataclass(frozen=True)
class OutreachDecision:
    action: str
    reason: str


class InfraiClient:
    """A narrow, explicit HTTP client for the two calls this service needs."""

    def __init__(self, key: str | None = None, opener: Callable[..., Any] | None = None) -> None:
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.opener = opener or urllib.request.urlopen
        self.base_url = "https://api.infrai.cc"

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=body,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                    if not envelope.get("ok"):
                        error = envelope.get("error", {})
                        raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
                    if status >= 400:
                        raise InfraiError("HTTP_REJECTED", envelope, status)
                    return envelope
            except urllib.error.HTTPError as error:
                envelope = json.loads(error.read().decode("utf-8"))
                if error.code == 429 and attempt < 2:
                    retry_after = error.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, error.code) from error
        raise RuntimeError("retry budget exhausted")

    def suppression_check(self, email: str) -> dict[str, Any]:
        encoded = urllib.parse.quote(email, safe="")
        return self.request("GET", f"/v1/email/suppression/check/{encoded}")

    def send_audit_notice(self, recipient: str, event: PaymentEvent, decision: OutreachDecision) -> dict[str, Any]:
        return self.request(
            "POST",
            "/v1/email/send",
            {
                "to": recipient,
                "subject": f"Payment {event.payment_id} outreach decision",
                "body": f"action={decision.action}; reason={decision.reason}; payment={event.payment_id}",
            },
        )


def decide_outreach(event: PaymentEvent, suppression_data: dict[str, Any]) -> OutreachDecision:
    """Keep a hard bounce from triggering another customer-facing message."""
    remote_match = bool(suppression_data.get("data", {}).get("suppressed", False))
    if event.event_type == "hard_bounce":
        return OutreachDecision("hold_outreach", "hard_bounce")
    if remote_match:
        return OutreachDecision("hold_outreach", "suppressed_recipient")
    return OutreachDecision("allow_outreach", "recipient_clear")


def handle_payment_event(client: InfraiClient, event: PaymentEvent) -> OutreachDecision:
    suppression = client.suppression_check(event.customer_email)
    decision = decide_outreach(event, suppression)
    client.send_audit_notice(event.audit_recipient, event, decision)
    return decision
