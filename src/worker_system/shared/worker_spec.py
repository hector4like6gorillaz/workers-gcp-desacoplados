from dataclasses import dataclass
from typing import Awaitable, Callable, Optional


@dataclass(frozen=True)
class WorkerSpec:
    """
    Describes a single worker/domain implementation for the generic runtime.

    This is the contract between a worker package (its implementation) and
    `worker_system.runtime` (the generic process that runs it):

    - name            : logical worker name (must match WORKER_NAME / package name)
    - job_handler     : async callable invoked per message.
                        Signature is (payload) or (payload, storage) when
                        use_storage=True (BaseWorker injects the storage client).
    - subscription_id : Pub/Sub subscription this worker consumes from.
                        Resolved by the worker from settings (e.g.
                        settings.EXAMPLE_SUBSCRIPTION_ID), NOT hardcoded in the
                        runtime.
    - use_db          : initialize the database layer before consuming.
    - use_storage     : initialize the storage client and inject it into the
                        job handler.
    """

    name: str
    job_handler: Callable[..., Awaitable[None]]
    subscription_id: Optional[str]
    use_db: bool = True
    use_storage: bool = False
