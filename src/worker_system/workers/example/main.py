import asyncio

from worker_system.config.settings import get_settings
from worker_system.integrations.pubsub import PubSubConsumer
from worker_system.shared.base_worker import BaseWorker

from worker_system.workers.example.job import run_example_job


async def main():
    settings = get_settings()

    consumer = PubSubConsumer(settings)

    worker = BaseWorker(
        settings=settings,
        consumer=consumer,
        job_handler=run_example_job,
    )

    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())
