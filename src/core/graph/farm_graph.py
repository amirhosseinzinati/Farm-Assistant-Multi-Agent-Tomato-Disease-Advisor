import logging

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from src.core.domain.agri_state import AgriState
from src.core.errors import InvalidImageError

logger = logging.getLogger(__name__)


class FarmAgents:
    """The four agents of the workflow (nodes of the LangGraph)."""

    def __init__(self, vision, knowledge, weather_tool, prescriber, threshold: float):
        self.vision = vision
        self.knowledge = knowledge
        self.weather_tool = weather_tool
        self.prescriber = prescriber
        self.threshold = threshold

    # Agent 1: CNN + RAG
    def diagnostic(self, state: AgriState) -> dict:
        logger.info("[Diagnostic] image=%s", state["image_path"])
        try:
            pest, confidence = self.vision.predict(state["image_path"])
        except InvalidImageError as exc:
            logger.warning("[Diagnostic] unreadable image: %s", exc)
            pest, confidence = "Unknown", 0.0  # forces human review
        logger.info("[Diagnostic] %s (%.2f%%)", pest, confidence * 100)
        return {
            "pest_identified": pest,
            "confidence_score": confidence,
            "knowledge": self.knowledge.lookup(pest),
            "messages": [f"Diagnosed: {pest}"],
        }

    # Agent 2: tool calling
    def environmental(self, state: AgriState) -> dict:
        location = state["location"]
        # invoking with a ToolCall returns a ToolMessage carrying both text and structured artifact
        msg = self.weather_tool.invoke({"type": "tool_call", "id": "weather", "args": {"location": location},
                                        "name": self.weather_tool.name})
        return {"weather_data": msg.content, "weather": msg.artifact or {},
                "messages": [f"Weather updated for {location}"]}

    # Agent 3: LLM planning
    def prescription(self, state: AgriState) -> dict:
        pest = state["pest_identified"]
        plan = self.prescriber.create_plan(
            pest, state["knowledge"], state["weather_data"], state.get("language", "fa")
        )
        return {"treatment_plan": plan,
                "spray_recommendation": self.prescriber.spray_decision(pest, state.get("weather", {})),
                "messages": ["Treatment plan created."]}

    # Agent 4: human-in-the-loop
    def plant_doctor(self, state: AgriState) -> dict:
        pest = state["pest_identified"]
        human_input = interrupt({
            "reason": "درصد اطمینان تشخیص مدل کمتر از آستانه است",
            "current_diagnosis": pest,
            "confidence_score": state["confidence_score"],
            "message": "لطفاً نام دقیق بیماری را وارد کنید:",
        })
        verified = human_input if human_input else pest
        return {
            "pest_identified": verified,
            "knowledge": self.knowledge.lookup(verified),
            "confidence_score": 1.0,
            "human_verified": True,
            "messages": [f"Doctor verified: {verified}"],
        }

    # Conditional edge
    def route_after_diagnosis(self, state: AgriState) -> str:
        return "environmental" if state["confidence_score"] >= self.threshold else "human_review"


def build_farm_graph(agents: FarmAgents, checkpointer):
    builder = StateGraph(AgriState)
    builder.add_node("diagnostic", agents.diagnostic)
    builder.add_node("environmental", agents.environmental)
    builder.add_node("prescription", agents.prescription)
    builder.add_node("human_review", agents.plant_doctor)

    builder.add_edge(START, "diagnostic")
    builder.add_conditional_edges("diagnostic", agents.route_after_diagnosis, {
        "environmental": "environmental",
        "human_review": "human_review",
    })
    builder.add_edge("human_review", "environmental")
    builder.add_edge("environmental", "prescription")
    builder.add_edge("prescription", END)
    return builder.compile(checkpointer=checkpointer)
