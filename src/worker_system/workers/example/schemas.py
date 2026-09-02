"""
Message contract for the `example` worker.

⚠️ SHARED CROSS-REPO CONTRACT
This model mirrors the backend's
``app.modules.files.schemas.FilesUploadedMessage`` (repo: fast-api-template),
which the backend publishes to ``EXAMPLE_TOPIC_ID`` (``example-topic``).

The two models are maintained independently in each repository (no cross-repo
imports). They MUST stay in sync: same field names, types, and
required/optional semantics. The consumer side is deliberately lenient about
*extra* fields (``extra="ignore"``) so additive backend changes do not break
this worker; the backend side forbids extras so it cannot publish typos.

Wire format: UTF-8 JSON, no Pub/Sub attributes, e.g.
    {"folder_id": "1b9d...uuid...", "files": ["vehicles/<folder_id>/a_<uuid>.jpg"]}
"""

from pydantic import BaseModel, ConfigDict, Field


class ExampleMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    folder_id: str = Field(
        ...,
        description="UUIDv4-formatted folder id produced by the backend (kept as a string).",
    )
    files: list[str] = Field(
        ...,
        description=(
            "Object names (keys) inside STORAGE_BUCKET to download and process. "
            "Not URLs or local paths."
        ),
    )
