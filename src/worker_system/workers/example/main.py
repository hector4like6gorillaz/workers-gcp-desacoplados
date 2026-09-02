"""
Backward-compatible entrypoint for the example worker.

The canonical entrypoint is now the generic runtime:

    WORKER_NAME=example  python src/worker_system/runtime.py

This shim keeps the historical invocation
`python src/worker_system/workers/example/main.py` working by pinning the
worker name explicitly. New workers do NOT need a file like this.
"""

import asyncio

from worker_system.runtime import run

if __name__ == "__main__":
    asyncio.run(run(worker_name="example"))
