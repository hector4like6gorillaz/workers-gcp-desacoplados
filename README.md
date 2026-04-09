# 🌐 Worker Monolítico - Template

Este repositorio contiene un **worker desacoplado** basado en eventos que consume mensajes desde Pub/Sub (emulado o GCP real), puede interactuar con storage (MinIO/GCS) y opcionalmente con base de datos.  
Está pensado como **template para construir nuevos workers** dentro de un workspace de desarrollo local o en producción.

> ⚠️ Este worker está diseñado para ejecutarse **dentro del workspace principal**, que provee Pub/Sub, MinIO y base de datos.  
> Para levantar todo el entorno, consulta el README del workspace.

---

## 📦 Estructura del proyecto


```
worker_system/
├── config/
│ └── settings.py # Variables de entorno y configuración
├── core/
│ ├── database.py # Inicialización de DB (local o Cloud SQL)
│ └── logger.py # Logger con colores
├── integrations/
│ ├── pubsub.py # Cliente Pub/Sub (emulador o real)
│ └── storage.py # Cliente de Storage (MinIO / GCS)
├── shared/
│ ├── base_worker.py # Clase base para workers
│ └── utils.py # Funciones auxiliares
└── workers/
└── example/
├── job.py # Job de ejemplo
└── main.py # Entry point del worker
````

---

## ⚙️ Configuración

Todas las variables se cargan desde un archivo `.env.localdev` (o `.env` en producción).  
Ejemplo de variables importantes:

```
PROJECT_NAME=event-worker-template
ENVIRONMENT_NAME=LOCALDEV
LOG_LEVEL=DEBUG
```

# Pub/Sub

```
GCP_PROJECT_ID=poc-realidad-alterada
PUBSUB_EMULATOR_HOST=http://pubsub-emulator:8085
EXAMPLE_SUBSCRIPTION_ID=example-subscription
```

# Storage

```
STORAGE_PROVIDER=minio
STORAGE_BUCKET=my-bucket
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=password123
MINIO_SECURE=False
```

# Database (opcional)

```
DATABASE_URL=postgresql+asyncpg://admin:password@db:5432/app_db
```

> ⚠️ Si no configuras DB o storage, el worker seguirá ejecutándose pero ciertas funcionalidades estarán deshabilitadas.

---

## 🚀 Cómo ejecutar

El worker se orquesta desde el **workspace** mediante Docker Compose.  
No es necesario levantar todo desde este repo, solo referencia al worker en el compose.

Ejemplo desde el workspace:

docker compose up worker-example

Esto levantará:

- Pub/Sub Emulator (o GCP real)
- MinIO
- PostgreSQL (si está configurado)
- El worker `example`

---

## 🧠 Cómo funciona un worker

1. Se instancia la configuración (`Settings`) desde `.env.localdev`.
2. Se crea un consumidor de Pub/Sub (`PubSubConsumer`) apuntando a la subscription deseada.
3. Se instancia el `BaseWorker` con:
   - `settings`
   - `consumer`
   - `job_handler` (función que procesa cada mensaje)
4. Se ejecuta `worker.start()`, que:
   - Inicializa DB, storage, cache y demás infra
   - Espera a que la subscription esté lista
   - Escucha eventos en loop y ejecuta `job_handler` para cada mensaje
   - Hace ack automático en Pub/Sub

---

## 📝 Ejemplo de job

Archivo: `workers/example/job.py`

import asyncio
from worker_system.core.logger import get_logger

logger = get_logger()

async def run_example_job(payload: dict):
logger.info("👋 Hello from example worker!")
logger.info(f"📦 Payload recibido: {payload}")

    for i in range(5, 0, -1):
        logger.info(f"⏳ Continuando en {i}...")
        await asyncio.sleep(1)

    logger.info("🎉 Ejemplo de worker y job funcionando correctamente")

---

## 🛠 Cómo crear un nuevo worker

1. Crear carpeta en `workers/`:

```
workers/nuevo_worker/
├── job.py
└── main.py
```

2. Implementar `job.py` con tu función `async def run_job(payload: dict)`.
3. Implementar `main.py` similar a:

```
import asyncio
from worker_system.config.settings import get_settings
from worker_system.integrations.pubsub import PubSubConsumer
from worker_system.shared.base_worker import BaseWorker
from worker_system.workers.nuevo_worker.job import run_job

async def main():
settings = get_settings()
consumer = PubSubConsumer(settings)
worker = BaseWorker(settings=settings, consumer=consumer, job_handler=run_job)
await worker.start()

if **name** == "**main**":
asyncio.run(main())

```

4. Registrar el worker en el **docker-compose** del workspace siguiendo el naming:

worker-<nombre-del-worker>

---

## 🔧 Logging

Se utiliza `colorlog` para logs en consola con colores por nivel:

- DEBUG: cyan
- INFO: green
- WARNING: yellow
- ERROR: red
- CRITICAL: bold_red

---

## 📂 Dependencias importantes

- asyncio
- sqlalchemy + asyncpg (opcional)
- google-cloud-pubsub
- minio
- pydantic-settings
- colorlog

---

## 💡 Tips

- Los workers son **event-driven**: todo se basa en los mensajes de Pub/Sub.
- Puedes agregar storage, cache, clientes externos dentro de `BaseWorker.setup()`.
- El worker puede correr sin DB o storage, pero ciertos jobs podrían fallar si dependen de ellos.
- Mantén la consistencia en los nombres de subscriptions y buckets según `.env.localdev`.

---

## 📦 Docker

El worker cuenta con un `Dockerfile` propio:
```

FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml .
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir .

ENV PYTHONPATH=/app

CMD ["python", "src/worker_system/workers/example/main.py"]

```

> No es necesario exponer puertos, el worker corre dentro del workspace y se conecta a los servicios internos.

---

## 🔮 Futuro

- Agregar soporte a múltiples workers en paralelo
- Manejo de retries y dead-letter
- Integración con más storage o colas
