from worker_system.core.logger import get_logger
from worker_system.core.database import init_db


class BaseWorker:
    def __init__(self, settings, consumer, job_handler):
        self.settings = settings
        self.logger = get_logger()

        self.consumer = consumer
        self.job_handler = job_handler

    # =========================================================
    # ⚙️ SETUP (infra)
    # =========================================================
    async def setup(self):
        self.logger.info("⚙️ Initializing worker infrastructure...")

        # 🔥 DB
        db_ok = await init_db()

        if not db_ok:
            self.logger.warning("⚠️ Running WITHOUT database")

        # 🔥 aquí podrías agregar:
        # - storage.start()
        # - cache
        # - clients externos

        self.logger.info("✅ Worker setup complete")

    # =========================================================
    # 🚀 START
    # =========================================================
    async def start(self):
        self.logger.info("🚀 Worker starting...")

        await self.setup()

        await self.consumer.wait_for_subscription()
        await self.consumer.listen(self.job_handler)
