import os
import tempfile
from datetime import datetime
from typing import Any, Mapping

from pydantic import ValidationError
from sqlalchemy import update

from worker_system.core.logger import get_logger
from worker_system.core import database
from worker_system.integrations.storage import StorageService
from worker_system.workers.example.model import WorkerJob
from worker_system.workers.example.schemas import ExampleMessage

logger = get_logger()


async def run_example_job(payload: Mapping[str, Any], storage: StorageService) -> None:
    """
    Handle one `example` message.

    ``payload`` is the already-JSON-decoded message dict handed over by the
    generic PubSubConsumer. It is validated here into the worker-owned
    ``ExampleMessage`` contract before any work happens; an invalid message
    raises ``ValidationError`` (logged by the consumer, not ACKed, retried).
    """
    logger.info("👋 Hello from example worker!")
    logger.info(f"📦 Payload recibido: {payload}")

    # =========================================================
    # ✅ VALIDATE CONTRACT
    # =========================================================
    try:
        message = ExampleMessage.model_validate(payload)
    except ValidationError as e:
        logger.error(f"❌ Invalid example message, does not match contract: {e}")
        raise

    job_id = None

    # =========================================================
    # 🧠 CREATE JOB
    # =========================================================
    try:
        async with database.SessionLocal() as session:
            job = WorkerJob(
                job_type="process_images",
                folder_id=message.folder_id,
                status="processing",
                # store the original message verbatim for audit/trace
                payload=dict(payload),
            )

            session.add(job)
            await session.commit()
            await session.refresh(job)

            job_id = job.id

        logger.info(f"🧠 Job creado: {job_id}")

    except Exception as e:
        logger.error(f"❌ Error creando job: {e}")
        raise

    # =========================================================
    # 📂 PROCESS FILES
    # =========================================================
    results = []
    all_ok = True

    try:
        for file_path in message.files:
            try:
                tmp_file = tempfile.NamedTemporaryFile(delete=False)
                tmp_path = tmp_file.name
                tmp_file.close()

                await storage.download_file(file_path, tmp_path)

                exists = os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 0

                logger.info(f"📄 {file_path} → {'✅ existe' if exists else '❌ vacío'}")

                if not exists:
                    all_ok = False

                results.append(
                    {
                        "file": file_path,
                        "exists": exists,
                    }
                )

                os.remove(tmp_path)

            except Exception as e:
                logger.error(f"❌ Error con {file_path}: {e}")

                all_ok = False

                results.append(
                    {
                        "file": file_path,
                        "exists": False,
                        "error": str(e),
                    }
                )

        # =========================================================
        # ✅ UPDATE JOB
        # =========================================================
        async with database.SessionLocal() as session:
            await session.execute(
                update(WorkerJob)
                .where(WorkerJob.id == job_id)
                .values(
                    status="done" if all_ok else "failed",
                    result=results,
                    processed_at=datetime.utcnow(),
                )
            )
            await session.commit()

        logger.info("💾 Job actualizado en DB")

    except Exception as e:
        logger.error(f"💥 Job failed: {e}")

        if job_id:
            async with database.SessionLocal() as session:
                await session.execute(
                    update(WorkerJob)
                    .where(WorkerJob.id == job_id)
                    .values(
                        status="failed",
                        error=str(e),
                        processed_at=datetime.utcnow(),
                    )
                )
                await session.commit()
