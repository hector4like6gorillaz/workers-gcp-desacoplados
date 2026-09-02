"""
Generic worker runtime.

This is the single, worker-agnostic entrypoint. The worker/domain to run is
selected from outside the code through the WORKER_NAME environment variable
(see worker_system.config.settings.Settings.WORKER_NAME).

    WORKER_NAME=example   python src/worker_system/runtime.py
    WORKER_NAME=orders    python src/worker_system/runtime.py

The runtime:
  1. reads WORKER_NAME,
  2. imports worker_system.workers.<WORKER_NAME>,
  3. asks it for a WorkerSpec via get_spec(settings),
  4. wires the Pub/Sub consumer + BaseWorker and starts consuming.

Adding a new worker requires creating worker_system/workers/<name>/ with a
get_spec(settings) function. It does NOT require editing this file.
"""

import asyncio
import importlib

from worker_system.config.settings import Settings, get_settings
from worker_system.core.logger import get_logger
from worker_system.integrations.pubsub import PubSubConsumer
from worker_system.shared.base_worker import BaseWorker
from worker_system.shared.worker_spec import WorkerSpec

logger = get_logger()

WORKERS_PACKAGE = "worker_system.workers"


def load_worker_spec(name: str | None, settings: Settings) -> WorkerSpec:
    """Resolve WORKER_NAME to a validated WorkerSpec, or raise SystemExit."""
    if not name:
        raise SystemExit(
            "❌ No worker selected. Set WORKER_NAME "
            "(e.g. WORKER_NAME=example) in the environment."
        )

    target = f"{WORKERS_PACKAGE}.{name}"

    try:
        module = importlib.import_module(target)
    except ModuleNotFoundError as exc:
        # The worker package itself is missing (vs. a missing dependency
        # imported *by* an existing worker package).
        if exc.name in (target, WORKERS_PACKAGE, name):
            raise SystemExit(
                f"❌ Unknown worker '{name}'. "
                f"Expected a package at src/{target.replace('.', '/')}/ "
                f"exposing get_spec(settings)."
            ) from exc
        raise

    get_spec = getattr(module, "get_spec", None)
    if not callable(get_spec):
        raise SystemExit(
            f"❌ Worker '{name}' does not expose a callable "
            f"get_spec(settings) in {target}."
        )

    spec = get_spec(settings)

    if not isinstance(spec, WorkerSpec):
        raise SystemExit(
            f"❌ {target}.get_spec() must return a WorkerSpec, "
            f"got {type(spec).__name__}."
        )

    if spec.name != name:
        logger.warning(
            f"⚠️ WorkerSpec.name ({spec.name!r}) does not match "
            f"WORKER_NAME ({name!r}); using WORKER_NAME for logging."
        )

    if not spec.subscription_id:
        raise SystemExit(
            f"❌ Worker '{name}' has no Pub/Sub subscription configured. "
            f"Set its *_SUBSCRIPTION_ID environment variable."
        )

    return spec


async def run(worker_name: str | None = None) -> None:
    """
    Start the runtime.

    worker_name is normally None → taken from settings.WORKER_NAME. It is only
    passed explicitly by the backward-compatible per-worker shims
    (e.g. workers/example/main.py).
    """
    settings = get_settings()
    name = worker_name or settings.WORKER_NAME

    logger.info(f"🚀 Worker runtime starting → WORKER_NAME={name!r}")
    logger.info(f"Environment: {settings.ENVIRONMENT_NAME}")

    spec = load_worker_spec(name, settings)

    logger.info(
        f"🧩 Loaded worker '{spec.name}' "
        f"(subscription={spec.subscription_id}, "
        f"db={spec.use_db}, storage={spec.use_storage})"
    )

    consumer = PubSubConsumer(settings, subscription_id=spec.subscription_id)

    worker = BaseWorker(
        settings=settings,
        consumer=consumer,
        job_handler=spec.job_handler,
        use_db=spec.use_db,
        use_storage=spec.use_storage,
    )

    await worker.start()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
