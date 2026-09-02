import asyncio
import json
from typing import Any, Awaitable, Callable

from google.cloud import pubsub_v1
from google.api_core import exceptions

from worker_system.config.settings import Settings
from worker_system.core.logger import get_logger


logger = get_logger()

# The generic consumer hands the decoded JSON object to the worker handler.
# Each worker is responsible for validating that dict into its own typed
# contract (e.g. a Pydantic model) — the runtime stays domain-agnostic.
MessageHandler = Callable[[dict[str, Any]], Awaitable[None]]


class PubSubConsumer:
    def __init__(self, settings: Settings, subscription_id: str | None = None):
        self.settings = settings

        self.project_id = settings.GCP_PROJECT_ID
        # The subscription is provided by the caller (the runtime resolves it
        # from the selected worker's spec). Fallback keeps older callers that
        # relied on EXAMPLE_SUBSCRIPTION_ID working.
        self.subscription_id = subscription_id or settings.EXAMPLE_SUBSCRIPTION_ID

        if settings.PUBSUB_EMULATOR_HOST:
            self.subscriber = pubsub_v1.SubscriberClient(
                client_options={"api_endpoint": settings.PUBSUB_EMULATOR_HOST}
            )
        else:
            self.subscriber = pubsub_v1.SubscriberClient()

        self.subscription_path = self.subscriber.subscription_path(
            self.project_id,
            self.subscription_id,
        )

    # =========================================================
    # ⏳ WAIT FOR SUBSCRIPTION
    # =========================================================
    async def wait_for_subscription(self):
        logger.info(
            f"⏳ Waiting for subscription: {self.subscription_id} "
            f"(project: {self.project_id})"
        )

        while True:
            try:
                await asyncio.to_thread(
                    self.subscriber.get_subscription,
                    request={"subscription": self.subscription_path},
                )

                logger.info("✅ Subscription ready")
                return

            except Exception:
                logger.warning("⏳ Not ready, retrying in 2s...")
                await asyncio.sleep(2)

    # =========================================================
    # 🔁 LISTEN LOOP
    # =========================================================
    async def listen(self, handler: MessageHandler):
        logger.info(f"👂 Listening to {self.subscription_id}")

        while True:
            try:
                response = await asyncio.to_thread(
                    self.subscriber.pull,
                    request={
                        "subscription": self.subscription_path,
                        "max_messages": 1,
                    },
                    timeout=5.0,
                )

                if not response.received_messages:
                    await asyncio.sleep(1)
                    continue

                for msg in response.received_messages:
                    # --- decode: must be UTF-8 JSON object ---
                    try:
                        data = json.loads(msg.message.data.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as e:
                        logger.error(
                            f"❌ Non-JSON message {msg.message.message_id!r}, "
                            f"skipping without ACK: {e}"
                        )
                        continue

                    if not isinstance(data, dict):
                        logger.error(
                            f"❌ Message {msg.message.message_id!r} is not a JSON "
                            f"object ({type(data).__name__}), skipping without ACK"
                        )
                        continue

                    # --- handle + ACK only on success ---
                    try:
                        await handler(data)

                        await asyncio.to_thread(
                            self.subscriber.acknowledge,
                            request={
                                "subscription": self.subscription_path,
                                "ack_ids": [msg.ack_id],
                            },
                        )

                        logger.info("✅ ACK")

                    except Exception as e:
                        logger.error(f"❌ Processing error (no ACK, will retry): {e}")

            except (exceptions.DeadlineExceeded, TimeoutError):
                continue

            except Exception as e:
                logger.error(f"💥 Worker crash: {e}")
                await asyncio.sleep(5)
