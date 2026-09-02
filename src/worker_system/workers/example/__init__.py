"""
Example worker — registration for the generic runtime.

The runtime (worker_system.runtime) imports this package by name
(WORKER_NAME=example) and calls get_spec(settings) to obtain everything it
needs to run this worker. The domain logic itself lives in job.py / model.py.
"""

from worker_system.config.settings import Settings
from worker_system.shared.worker_spec import WorkerSpec
from worker_system.workers.example.job import run_example_job


def get_spec(settings: Settings) -> WorkerSpec:
    return WorkerSpec(
        name="example",
        job_handler=run_example_job,
        subscription_id=settings.EXAMPLE_SUBSCRIPTION_ID,
        use_db=True,
        use_storage=True,
    )
