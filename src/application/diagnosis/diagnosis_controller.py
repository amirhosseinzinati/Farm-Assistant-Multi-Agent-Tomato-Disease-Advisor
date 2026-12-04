from dataclasses import asdict
from typing import List, Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from src.application.application_collection import ApplicationCollection
from src.core.domain.diagnosis_result import DiagnosisResult
from src.core.errors import (
    ConfigurationError, InvalidImageError, ModelNotAvailableError,
    ServiceUnavailableError, ThreadNotFoundError, ThreadNotWaitingError,
)
from .dtos.diagnosis_dto import DiagnosisResponse, DiseaseClass, ResumeRequest

_SUFFIX = {"image/jpeg": ".jpg", "image/png": ".png"}


def _http_error(exc: Exception) -> HTTPException:
    """Translate domain errors into HTTP responses."""
    if isinstance(exc, InvalidImageError):
        return HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    if isinstance(exc, ThreadNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    if isinstance(exc, ThreadNotWaitingError):
        return HTTPException(status.HTTP_409_CONFLICT, str(exc))
    # config / model / Qdrant / LLM problems
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))


def _to_dto(result: DiagnosisResult) -> DiagnosisResponse:
    """Map the core result object to the API response model."""
    return DiagnosisResponse(**asdict(result))


_HANDLED = (InvalidImageError, ThreadNotFoundError, ThreadNotWaitingError,
            ConfigurationError, ModelNotAvailableError, ServiceUnavailableError)


class DiagnosisController:
    def __init__(self):
        super(DiagnosisController, self).__init__()
        self._service = ApplicationCollection.diagnosis_service()
        self._config = ApplicationCollection.config()

    def api(self):
        router = APIRouter(
            prefix="",
            tags=["Diagnosis"],
            responses={404: {"description": "Not found"}},
        )
        allowed = self._config.get("upload.allowed_content_types", list(_SUFFIX))
        max_bytes = int(self._config.get("upload.max_size_mb", 8)) * 1024 * 1024

        # NOTE: endpoints are plain `def` on purpose: they block (CNN, HTTP, LLM), so FastAPI
        # runs them in its thread pool instead of freezing the event loop.

        @router.get("/classes", response_model=List[DiseaseClass])
        def list_classes():
            """Disease classes the model can predict (label + Persian name)."""
            return [DiseaseClass(**c) for c in self._service.classes()]

        @router.post("/start", response_model=DiagnosisResponse)
        def start_diagnosis(
            image: UploadFile = File(..., description="Tomato leaf photo (JPEG/PNG)"),
            location: str = Form(..., min_length=1, max_length=100,
                                 description="City/region used for the weather forecast"),
            language: Literal["fa", "en"] = Form("fa", description="Language of the generated treatment plan"),
        ):
            """Run the pipeline. Returns `completed`, or `needs_review` if confidence is low."""
            if image.content_type not in allowed:
                raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                                    f"Only {', '.join(allowed)} images are accepted.")
            data = image.file.read(max_bytes + 1)
            if not data:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Empty file.")
            if len(data) > max_bytes:
                raise HTTPException(413,
                                    f"Image larger than {max_bytes // (1024 * 1024)} MB.")
            try:
                result = self._service.start(data, _SUFFIX.get(image.content_type, ".jpg"),
                                             location.strip(), language)
                return _to_dto(result)
            except _HANDLED as exc:
                raise _http_error(exc)

        @router.post("/resume", response_model=DiagnosisResponse)
        def resume_diagnosis(body: ResumeRequest):
            """Continue a paused diagnosis with the plant doctor's verified disease."""
            try:
                return _to_dto(self._service.resume(body.thread_id, body.verified_disease))
            except _HANDLED as exc:
                raise _http_error(exc)

        return router
