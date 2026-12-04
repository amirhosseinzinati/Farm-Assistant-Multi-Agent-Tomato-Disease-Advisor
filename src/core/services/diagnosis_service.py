import io
import logging
import os
import tempfile
import uuid
from typing import Callable, List

from langgraph.types import Command
from PIL import Image, UnidentifiedImageError

from src.core.domain.agri_state import initial_state
from src.core.domain.diagnosis_result import DiagnosisResult, ReviewInfo
from src.core.errors import InvalidImageError, ThreadNotFoundError, ThreadNotWaitingError
from src.core.services.disease_catalog import DiseaseCatalog

logger = logging.getLogger(__name__)


class DiagnosisService:
    """Runs the LangGraph workflow: start a diagnosis, or resume one paused for human review."""

    def __init__(self, graph_factory: Callable, catalog: DiseaseCatalog):
        self._graph_factory = graph_factory  # lazy: the graph is built on first use
        self._catalog = catalog

    def classes(self) -> List[dict]:
        return self._catalog.classes()

    def start(self, image_bytes: bytes, suffix: str, location: str, language: str = "fa") -> DiagnosisResult:
        self._validate_image(image_bytes)
        graph = self._graph_factory()
        thread_id = uuid.uuid4().hex
        config = {"configurable": {"thread_id": thread_id}}

        fd, path = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(image_bytes)
            result = graph.invoke(initial_state(path, location, language), config=config)
        finally:  # the image is only needed by the diagnostic agent
            try:
                os.remove(path)
            except OSError:
                pass
        return self._to_response(thread_id, result)

    def resume(self, thread_id: str, verified_disease: str) -> DiagnosisResult:
        graph = self._graph_factory()
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = graph.get_state(config)
        if not snapshot.values:
            raise ThreadNotFoundError(f"Unknown thread_id: {thread_id}")
        if not snapshot.next:
            raise ThreadNotWaitingError("This diagnosis is not waiting for human review.")
        result = graph.invoke(Command(resume=verified_disease.strip()), config=config)
        return self._to_response(thread_id, result)

    # ---- helpers ----
    @staticmethod
    def _validate_image(data: bytes) -> None:
        try:
            Image.open(io.BytesIO(data)).verify()
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise InvalidImageError("The uploaded file is not a valid image.") from exc

    def _to_response(self, thread_id: str, result: dict) -> DiagnosisResult:
        pest = result.get("pest_identified", "")
        interrupts = result.get("__interrupt__")
        review = ReviewInfo(**interrupts[0].value) if interrupts else None  # dataclass, not a DTO
        return DiagnosisResult(
            thread_id=thread_id,
            status="needs_review" if review else "completed",
            pest_identified=pest,
            pest_name_fa=self._catalog.name_fa(pest) if pest else "",
            confidence_score=result.get("confidence_score", 0.0),
            human_verified=result.get("human_verified", False),
            knowledge=result.get("knowledge", ""),
            weather_data=result.get("weather_data", ""),
            weather=result.get("weather") or None,
            spray_recommendation=result.get("spray_recommendation", ""),
            language=result.get("language", "fa"),
            treatment_plan=result.get("treatment_plan", ""),
            messages=result.get("messages", []),
            review=review,
        )
