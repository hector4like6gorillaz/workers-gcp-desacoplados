import asyncio
from typing import Any, Awaitable, Callable, Optional

from worker_system.config.settings import Settings
from worker_system.core.logger import get_logger
from worker_system.core.database import init_db
from worker_system.integrations.pubsub import PubSubConsumer
from worker_system.integrations.storage import StorageService

# A job handler is called with the decoded message dict, plus the storage
# client when the worker declared use_storage=True:
#   (payload)            when use_storage is False
#   (payload, storage)   when use_storage is True
JobHandler = Callable[..., Awaitable[None]]


class BaseWorker:
    def __init__(
        self,
        settings: Settings,
        consumer: PubSubConsumer,
        job_handler: JobHandler,
        use_db: bool = True,
        use_storage: bool = False,
    ) -> None:
        self.settings = settings
        self.logger = get_logger()

        self.consumer = consumer
        self.job_handler = job_handler

        self.use_db = use_db
        self.use_storage = use_storage

        self.storage: Optional[StorageService] = None

        self.semaphore = asyncio.Semaphore(3)

    # =========================================================
    # ⚙️ SETUP
    # =========================================================
    async def setup(self) -> None:
        self.logger.info("⚙️ Initializing worker infrastructure...")

        # 🔥 DB
        if self.use_db:
            db_ok = await init_db()

            if not db_ok:
                self.logger.warning("⚠️ Running WITHOUT database")

        # 🔥 STORAGE
        if self.use_storage:
            self.logger.info("🪣 Initializing storage...")

            self.storage = StorageService(self.settings)
            await self.storage.start()

            self.logger.info("✅ Storage ready")

        self.logger.info("✅ Worker setup complete")

    # =========================================================
    # 🚀 START
    # =========================================================
    async def start(self) -> None:
        self.logger.info("🚀 Worker starting...")

        await self.setup()

        # 👇 si hay storage, lo inyectamos al handler
        async def _with_storage(payload: dict[str, Any]) -> None:
            await self.job_handler(payload, self.storage)

        handler: Callable[[dict[str, Any]], Awaitable[None]] = (
            _with_storage if self.storage is not None else self.job_handler
        )

        await self.consumer.wait_for_subscription()
        await self.consumer.listen(handler)
