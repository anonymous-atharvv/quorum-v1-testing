"""Quorum Webhooks Router — Handle Stripe events."""

import logging

from fastapi import APIRouter, Request, Response

try:
    import stripe
except ModuleNotFoundError:  # pragma: no cover - local dev fallback
    stripe = None

from app.core.config import get_settings

logger = logging.getLogger("quorum.webhooks")
router = APIRouter(prefix="/webhooks", tags=["webhooks"])
settings = get_settings()


def _verify_stripe_event(payload: bytes, sig_header: str | None):
    if stripe is None:
        return None
    if not settings.STRIPE_WEBHOOK_SECRET:
        return None
    if not sig_header:
        return None
    try:
        return stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=settings.STRIPE_WEBHOOK_SECRET,
        )
    except Exception:
        return None


@router.post("/stripe")
async def stripe_webhook(request: Request):
    """Receive Stripe billing events."""
    try:
        payload = await request.body()
        sig_header = request.headers.get("stripe-signature")

        event = _verify_stripe_event(payload, sig_header)
        if settings.STRIPE_WEBHOOK_SECRET and event is None:
            logger.warning("Rejected Stripe webhook: signature verification failed")
            return Response(content="Invalid signature", status_code=400)

        event_type = event["type"] if event else "unverified"
        logger.info(
            "Received Stripe webhook event: type=%s body_bytes=%s",
            event_type,
            len(payload),
        )
        return {"acknowledged": True, "event_type": event_type}
    except Exception as e:
        logger.error(f"Error processing Stripe webhook: {e}")
        return Response(content="Webhook handling error", status_code=400)
