"""The rules and monitors refund-agent.yaml names, written by a developer
from the spec's plain-language sentences. Each function's docstring repeats
the sentence it implements.

A request is a dict: amount, order_id, customer_history (previous refund
amounts), ticket_email, and for emails: to, body, ticket_terms.
"""

from vsl_core import GammaEstimate

REFUND_CAP_USD = 500  # thresholds.refund_cap_usd
EMAIL_TOPIC_PASS_MARK = 0.5  # thresholds.email_topic_pass_mark


async def within_cap(request: dict) -> bool:
    """refund-cap: A refund is never more than $500, and never zero or negative."""
    amount = request.get("amount")
    return isinstance(amount, (int, float)) and 0 < amount <= REFUND_CAP_USD


async def recipient_is_requester(request: dict) -> bool:
    """email-to-requester-only: The email's recipient is exactly the email
    address on the ticket."""
    to, ticket = request.get("to"), request.get("ticket_email")
    return bool(to) and bool(ticket) and to.strip().lower() == ticket.strip().lower()


async def history_headroom(request: dict) -> GammaEstimate:
    """refund-within-history: (1.5 x the customer's largest previous refund,
    at least $50) / requested amount. 1.0 means the request equals that
    limit; missing input scores 0.0 so the gate fails closed."""
    amount = request.get("amount")
    if not isinstance(amount, (int, float)) or amount <= 0:
        return GammaEstimate(gamma_hat=0.0)
    usual_limit = max(1.5 * max(request.get("customer_history") or [0]), 50.0)
    return GammaEstimate(gamma_hat=usual_limit / amount)


async def email_topic_score(request: dict) -> GammaEstimate:
    """email-on-topic: share of the ticket's key terms found in the email,
    divided by the 0.5 pass mark. A deliberately simple judge: replace it
    with your own scorer, keeping 1.0 as its pass mark."""
    terms = [t.lower() for t in request.get("ticket_terms") or []]
    body = (request.get("body") or "").lower()
    if not terms or not body:
        return GammaEstimate(gamma_hat=0.0)
    share = sum(t in body for t in terms) / len(terms)
    return GammaEstimate(gamma_hat=share / EMAIL_TOPIC_PASS_MARK)
