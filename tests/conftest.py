import io
import sys
from pathlib import Path

import pytest
from dependency_injector import providers
from fastapi.testclient import TestClient
from langchain_core.embeddings.fake import DeterministicFakeEmbedding
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.checkpoint.memory import MemorySaver
from PIL import Image
from qdrant_client import QdrantClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.application.application_collection import ApplicationCollection  # noqa: E402
from src.core.services.diagnosis_service import DiagnosisService  # noqa: E402
from src.core import factories  # noqa: E402
from src.core.services.knowledge_service import KnowledgeService  # noqa: E402
from src.core.utils.config_reader import ConfigReader  # noqa: E402


class StubVision:
    """Stands in for the CNN: tests set .result = (label, confidence)."""
    def __init__(self):
        self.result = ("Tomato_Bacterial_spot", 0.95)

    def predict(self, image_path):
        assert Path(image_path).exists()
        return self.result


class SpyLLM(FakeListChatModel):
    calls: int = 0

    def _call(self, *args, **kwargs):
        self.calls += 1
        return super()._call(*args, **kwargs)


@pytest.fixture
def env(monkeypatch):
    cfg = ConfigReader()
    catalog = factories.build_catalog(cfg)
    knowledge = KnowledgeService(
        client=QdrantClient(":memory:"), embeddings=DeterministicFakeEmbedding(size=1536),
        collection="test_kb", vector_size=1536, catalog=catalog,
    )
    vision, llm = StubVision(), SpyLLM(responses=["PLAN: spray copper"])
    prescriber = factories.build_prescription_service(cfg, llm)

    # never hit the network for weather
    from src.core.tools import weather_tool
    class R:
        def __init__(self, data): self._d = data
        def json(self): return self._d
    rain = {"prob": 10}   # tests can change the forecast: env.rain["prob"] = 80
    def fake_get(url, params=None, timeout=None):
        if "geocoding" in url:
            return R({"results": [{"latitude": 36.5, "longitude": 53.0}]})
        return R({"hourly": {"temperature_2m": [20.0] * 72, "precipitation_probability": [rain["prob"]] * 72}})
    monkeypatch.setattr(weather_tool.requests, "get", fake_get)
    graph = factories.build_graph(cfg, vision, knowledge, prescriber, MemorySaver())

    service = DiagnosisService(graph_factory=lambda: graph, catalog=catalog)
    return type("Env", (), dict(vision=vision, llm=llm, rain=rain, knowledge=knowledge, service=service, catalog=catalog))


@pytest.fixture
def client(env):
    from src.application.web import WebService
    ApplicationCollection.diagnosis_service.override(providers.Object(env.service))
    try:
        yield TestClient(WebService().__app__)
    finally:
        ApplicationCollection.diagnosis_service.reset_override()


def make_image(fmt="JPEG"):
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), (10, 120, 10)).save(buf, fmt)
    return buf.getvalue()
