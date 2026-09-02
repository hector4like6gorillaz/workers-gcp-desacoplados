from functools import lru_cache
from typing import Optional

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # =========================================================
    # 🌐 CORE
    # =========================================================
    PROJECT_NAME: str = "event-worker-template"
    ENVIRONMENT_NAME: str = "LOCALDEV"
    LOG_LEVEL: str = "DEBUG"

    # =========================================================
    # 🧩 WORKER SELECTION
    # =========================================================
    # Logical worker/domain this runtime should run. Supplied from outside
    # (Docker Compose / environment). The generic runtime loads
    # worker_system.workers.<WORKER_NAME>.
    WORKER_NAME: Optional[str] = None

    # =========================================================
    # 📬 PUB/SUB
    # =========================================================
    GCP_PROJECT_ID: Optional[str] = None

    PUBSUB_EMULATOR_HOST: Optional[str] = None

    # Per-worker subscriptions. Each worker resolves its own from settings
    # (e.g. a future "orders" worker would add ORDERS_SUBSCRIPTION_ID).
    EXAMPLE_SUBSCRIPTION_ID: Optional[str] = None

    # =========================================================
    # 🪣 STORAGE (MINIO / GCS)
    # =========================================================
    STORAGE_PROVIDER: Optional[str] = None
    STORAGE_BUCKET: Optional[str] = None

    MINIO_ENDPOINT: Optional[str] = None
    MINIO_ACCESS_KEY: Optional[str] = None
    MINIO_SECRET_KEY: Optional[str] = None
    MINIO_SECURE: bool = False

    # =========================================================
    # 🗄️ DATABASE (opcional)
    # =========================================================
    DATABASE_URL: Optional[str] = None
    DATABASE_SCHEMA: Optional[str] = None

    # =========================================================
    # 🔐 SECURITY (opcional)
    # =========================================================
    JWT_SECRET_KEY: Optional[SecretStr] = None

    # =========================================================
    # ⚙️ CONFIG
    # =========================================================
    model_config = SettingsConfigDict(
        env_file=".env.localdev",
        extra="ignore",
    )

    # =========================================================
    # 🔥 VALIDACIONES SUAVES
    # =========================================================
    def log_summary(self, logger):
        logger.info(f"🌍 ENV: {self.ENVIRONMENT_NAME}")
        logger.info(f"🧩 WORKER_NAME: {self.WORKER_NAME}")
        logger.info(f"📡 PUBSUB: {self.PUBSUB_EMULATOR_HOST}")
        logger.info(f"📦 BUCKET: {self.STORAGE_BUCKET}")

        if not self.WORKER_NAME:
            logger.warning("⚠️ Missing WORKER_NAME")

        if not self.GCP_PROJECT_ID:
            logger.warning("⚠️ Missing GCP_PROJECT_ID")


# =========================================================
# 🧠 SINGLETON
# =========================================================
@lru_cache()
def get_settings() -> Settings:
    return Settings()
