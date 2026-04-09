import asyncio

from worker_system.core.logger import get_logger

logger = get_logger()


async def run_example_job(payload: dict):
    logger.info("👋 Hello from example worker!")
    logger.info(f"📦 Payload recibido: {payload}")
    
    

    # 🔥 contador tipo demo
    for i in range(5, 0, -1):
        logger.info(f"⏳ Continuando en {i}...")
        await asyncio.sleep(1)

    logger.info("🎉 Ejemplo de worker y job funcionando correctamente")
