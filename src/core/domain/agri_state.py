import operator
from typing import Annotated, List, TypedDict


class AgriState(TypedDict):
    """State object that flows through the LangGraph workflow."""
    image_path: str           # path of the uploaded image
    location: str             # city / region of the farm
    pest_identified: str      # detected disease / pest label
    confidence_score: float   # CNN confidence (0-1)
    weather_data: str         # 72h weather report (text, fed to the LLM)
    weather: dict             # same data, structured (for UIs)
    spray_recommendation: str # not_needed | spray_ok | spray_caution | spray_avoid | unknown
    language: str             # "fa" | "en" - language of the generated plan
    treatment_plan: str       # final recommendation
    knowledge: str            # RAG-retrieved disease info
    human_verified: bool      # confirmed by a plant doctor
    messages: Annotated[List[str], operator.add]  # execution log


def initial_state(image_path: str, location: str, language: str = "fa") -> AgriState:
    return AgriState(
        image_path=image_path, location=location, pest_identified="",
        confidence_score=0.0, weather_data="", weather={},
        spray_recommendation="", language=language, treatment_plan="",
        knowledge="", human_verified=False, messages=[],
    )
