from dependency_injector.containers import DeclarativeContainer
from dependency_injector.providers import Factory, Singleton
from langgraph.checkpoint.memory import MemorySaver

from src.core import factories
from src.core.utils.config_reader import ConfigReader
from src.core.services.diagnosis_service import DiagnosisService
from .web import WebService


class ApplicationCollection(DeclarativeContainer):

    config = Singleton(ConfigReader)

    # --- infrastructure (all lazy: created on first use) ---
    llm = Singleton(factories.build_llm, config)
    embeddings = Singleton(factories.build_embeddings, config)
    qdrant_client = Singleton(factories.build_qdrant_client, config)
    checkpointer = Singleton(MemorySaver)  # in-process; run a single worker (see README)

    # --- domain services ---
    catalog = Singleton(factories.build_catalog, config)
    knowledge_service = Singleton(factories.build_knowledge_service, config, qdrant_client, embeddings, catalog)
    vision_service = Singleton(factories.build_vision_service, config)
    prescription_service = Singleton(factories.build_prescription_service, config, llm)
    farm_graph = Singleton(
        factories.build_graph, config, vision_service, knowledge_service,
        prescription_service, checkpointer,
    )

    # --- application services ---
    # `.provider` injects the provider itself, so the graph is only built on the first request
    diagnosis_service = Singleton(
        DiagnosisService,
        graph_factory=farm_graph.provider,
        catalog=catalog,
    )

    web_service: Factory = Factory(
        WebService
    )
