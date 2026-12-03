"""Builders used by the IoC container. Heavy objects are created lazily on first use."""
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from qdrant_client import QdrantClient

from src.core.graph.farm_graph import FarmAgents, build_farm_graph
from src.core.services.disease_catalog import DiseaseCatalog
from src.core.services.knowledge_service import KnowledgeService
from src.core.services.prescription_service import PrescriptionService
from src.core.services.vision_service import VisionService
from src.core.tools.weather_tool import build_weather_tool
from src.core.utils.config_reader import ConfigReader


def build_llm(config: ConfigReader) -> ChatOpenAI:
    return ChatOpenAI(
        base_url=config.get_llm_base_url(),
        api_key=config.get_openai_api_key(),
        model=config.get("llm.model", "gpt-4o-mini"),
        temperature=config.get("llm.temperature", 0.2),
        timeout=config.get("llm.timeout", 60),
    )


def build_embeddings(config: ConfigReader) -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        base_url=config.get_llm_base_url(),
        api_key=config.get_openai_api_key(),
        model=config.get("llm.embedding_model", "text-embedding-3-small"),
    )


def build_qdrant_client(config: ConfigReader) -> QdrantClient:
    return QdrantClient(host=config.get_qdrant_host(), port=config.get_qdrant_port())


def build_catalog(config: ConfigReader) -> DiseaseCatalog:
    return DiseaseCatalog(config.resolve_path(config.get("knowledge_base.path")))


def build_knowledge_service(config, client, embeddings, catalog) -> KnowledgeService:
    return KnowledgeService(
        client=client, embeddings=embeddings,
        collection=config.get("qdrant.collection"),
        vector_size=config.get("qdrant.vector_size", 1536),
        catalog=catalog,
    )


def build_vision_service(config: ConfigReader) -> VisionService:
    return VisionService(
        model_path=config.resolve_path(config.get("vision.model_path")),
        class_labels=config.get("vision.class_labels"),
        image_size=config.get("vision.image_size", 256),
    )


def build_prescription_service(config, llm) -> PrescriptionService:
    return PrescriptionService(
        llm=llm,
        pesticides=config.get("economics.pesticides", {}),
        units_per_hectare=config.get("economics.units_per_hectare", 3),
        healthy_label=config.get("vision.healthy_label", "Tomato_healthy"),
    )


def build_graph(config, vision, knowledge, prescriber, checkpointer):
    agents = FarmAgents(
        vision=vision, knowledge=knowledge,
        weather_tool=build_weather_tool(config.get("weather")),
        prescriber=prescriber,
        threshold=config.get("vision.confidence_threshold", 0.7),
    )
    return build_farm_graph(agents, checkpointer)
