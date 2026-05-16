import logging

from app.core.config import get_settings
from app.models.models import Organization

logger = logging.getLogger(__name__)
settings = get_settings()

stripe_lib = None
if get_settings().STRIPE_SECRET_KEY:
    try:
        import stripe as stripe_lib

        stripe_lib.api_key = get_settings().STRIPE_SECRET_KEY
    except ImportError:
        stripe_lib = None


class BillingService:
    async def create_customer(self, org: Organization) -> str:
        if not stripe_lib:
            return f"cus_mock_{org.id}"
        customer = stripe_lib.Customer.create(
            name=org.name,
            metadata={"org_id": str(org.id)},
        )
        return customer.id

    async def create_subscription(self, customer_id: str, price_id: str, seat_count: int) -> str:
        if not stripe_lib:
            return f"sub_mock_{customer_id}"
        sub = stripe_lib.Subscription.create(
            customer=customer_id,
            items=[{"price": price_id, "quantity": seat_count}],
        )
        return sub.id

    async def update_seats(self, subscription_id: str, new_seat_count: int) -> None:
        if not stripe_lib:
            return
        sub = stripe_lib.Subscription.retrieve(subscription_id)
        item_id = sub["items"]["data"][0]["id"]
        stripe_lib.SubscriptionItem.modify(
            item_id,
            quantity=new_seat_count,
        )

    async def cancel_subscription(self, subscription_id: str) -> None:
        if not stripe_lib:
            return
        stripe_lib.Subscription.delete(subscription_id)

    async def get_portal_url(self, customer_id: str, return_url: str) -> str:
        if not stripe_lib:
            return return_url
        session = stripe_lib.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url,
        )
        return session.url

    async def get_checkout_url(
        self, price_id: str, customer_id: str, success_url: str, cancel_url: str
    ) -> str:
        if not stripe_lib:
            return success_url
        session = stripe_lib.checkout.Session.create(
            customer=customer_id,
            mode="subscription",
            line_items=[{"price": price_id, "quantity": 1}],
            success_url=success_url,
            cancel_url=cancel_url,
        )
        return session.url


billing_service = BillingService()
